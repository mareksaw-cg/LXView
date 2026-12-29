"""LXRECV 0.2 file-send protocol, independent of Tk and pySerial."""
import binascii
import os
import re
import struct
from dataclasses import dataclass

REQUEST_MAGIC = b"\x1bLXSEND!"
ANSWER_MAGIC = b"\x1bLXFILE!"
BLOCK = 256
MAX_SIZE = 8 * 1024 * 1024
HEADER, DATA, FINISH, CLOSE, CANCEL = range(1, 6)
READY, ACK, RETRY, ERROR, DONE, END = range(1, 7)
ERRORS = {
    1: "Invalid filename, size or request.",
    2: "Destination file already exists; nothing overwritten.",
    3: "Cannot create LXRECV.$$$ (existing temporary file, disk or permission error).",
    4: "DOS disk write, close, rename or access error.",
    5: "Final file CRC mismatch.",
    6: "Transfer cancelled on HP or viewer.",
    7: "HP timed out waiting for the viewer.",
}
REPLY_FIELDS = struct.Struct("<HBHB")
REQUEST_FIELDS = struct.Struct("<HBHH")
# v0.2 RETRY detail codes; 0 from v0.1 still works.
RETRY_REASONS = {1:"UART", 2:"CRC", 3:"burst timeout", 4:"format", 5:"sequence"}
RETRY_KEYS = ("UART","CRC","burst timeout","format","sequence","no reply","write","legacy")
TIMEOUT = 3.0
MAX_TRIES = 8


def crc(data, initial=0xFFFF):
    return binascii.crc_hqx(data, initial)


def request(token, kind, seq, payload=b""):
    if not 0 <= len(payload) <= BLOCK:
        raise ValueError("Invalid transfer payload length")
    body = REQUEST_FIELDS.pack(token, kind, seq, len(payload)) + payload
    return REQUEST_MAGIC + body + struct.pack("<H", crc(body))


def answer(token, code, seq=0, detail=0):
    body = REPLY_FIELDS.pack(token, code, seq, detail)
    return ANSWER_MAGIC + body + struct.pack("<H", crc(body))


@dataclass(frozen=True)
class Reply:
    token: int
    code: int
    seq: int
    detail: int


class ReplyScanner:
    """Split valid LXRECV replies from the existing screen stream.
    Preserve ordinary bytes exactly, except partial marker prefixes
    which are held until the next chunk. CRC-invalid replies are data.
    """
    def __init__(self):
        self.buf = bytearray()

    def feed(self, chunk):
        self.buf.extend(chunk)
        events = []
        while self.buf:
            pos = self.buf.find(ANSWER_MAGIC)
            if pos < 0:
                keep = 0
                for n in range(1, min(len(self.buf), len(ANSWER_MAGIC)-1)+1):
                    if self.buf[-n:] == ANSWER_MAGIC[:n]:
                        keep = n
                n = len(self.buf)-keep
                if n:
                    events.append(bytes(self.buf[:n]))
                    del self.buf[:n]
                break
            if pos:
                events.append(bytes(self.buf[:pos]))
                del self.buf[:pos]
            if len(self.buf) < 16:
                break
            body = bytes(self.buf[8:14])
            token, code, seq, detail = REPLY_FIELDS.unpack(body)
            if (crc(body) == int.from_bytes(self.buf[14:16], "little")
                    and token and code in range(READY, END+1)
                    and (code != READY or (seq == 0 and detail == 0))):
                events.append(Reply(token, code, seq, detail))
                del self.buf[:16]
            else:
                events.append(bytes(self.buf[:1]))
                del self.buf[:1]
        return events


def validate_filename(name):
    name = name.upper()
    if not re.fullmatch(r"[A-Z0-9_-]{1,8}(?:\.[A-Z0-9_-]{1,3})?", name):
        raise ValueError("Use a DOS 8.3 name: A-Z, 0-9, _ or -, optional 1–3 character extension.")
    if re.fullmatch(r"CON|PRN|AUX|NUL|COM[0-9]|LPT[0-9]", name.split(".")[0]):
        raise ValueError("Reserved DOS device name.")
    return name


def suggest_filename(path):
    basename = os.path.basename(path).upper()
    stem, dot, ext = basename.rpartition(".")
    if not dot or not stem:
        stem, ext = basename, ""
    stem = re.sub(r"[^A-Z0-9_-]", "_", stem)[:8] or "FILE"
    ext = re.sub(r"[^A-Z0-9_-]", "_", ext)[:3]
    name = stem + ("." + ext if ext else "")
    try:
        return validate_filename(name)
    except ValueError:
        return "FILE" + ("." + ext if ext else "")


class Sender:
    """Stop-and-wait sender. Call on_reply and tick from the GUI event loop.
    Sole caller owns serial I/O; no concurrent receive or Tk worker thread.
    """
    def __init__(self, write, block_size=BLOCK):
        if block_size not in (64,128,256):
            raise ValueError("File block size must be 64, 128 or 256")
        self.block_size = block_size
        self.write = write
        self.token = None
        self.last_ready = -1e9
        self.phase = "mirror"
        self.file = None
        self.filename = ""
        self.size = self.sent = self.retries = 0
        self.seq = 0
        self.kind = 0
        self.file_crc = 0xffff
        self.pending = b""
        self.header_payload = b""
        self.pending_len = 0
        self.tries = 0
        self.deadline = 0
        self.started = None
        self.finished = None
        self.retry_counts = dict.fromkeys(RETRY_KEYS,0)
        self.write_failed = False
        self.message = ""
        self.outcome = ""
        self.retired = None
        self.retired_until = 0

    @property
    def busy(self):
        return self.phase in ("arming", "sending", "cancelling", "closing")

    @property
    def paused(self):
        return self.phase != "mirror"

    def ready(self, now):
        return self.phase == "ready" and now-self.last_ready < 3

    def _write(self, raw):
        n = self.write(raw)
        if n != len(raw):
            raise OSError("Short serial write")

    def _send_pending(self, now):
        self.tries += 1
        self.deadline = now+TIMEOUT
        self.write_failed = False
        try:
            self._write(self.pending)
        except Exception as exc:
            self.write_failed = True
            self.message = f"Serial write failed; retrying: {exc}"

    def _queue(self, kind, payload, now):
        self.kind = kind
        self.pending = request(self.token, kind, self.seq, payload)
        self.pending_len = len(payload) if kind == DATA else 0
        self.tries = 0
        self._send_pending(now)

    def start(self, path, name, now, wait_for_ready=False):
        if not self.ready(now) and not (wait_for_ready and self.phase=="ready"):
            raise ValueError("Run LXRECV on the HP and wait for Ready first.")
        name = validate_filename(name)
        f = open(path, "rb")
        try:
            size = os.fstat(f.fileno()).st_size
            if not 0 <= size <= MAX_SIZE:
                raise ValueError("This test version supports files up to 8 MiB.")
        except Exception:
            f.close()
            raise
        self.file = f
        self.filename = name
        self.size, self.sent, self.retries = size, 0, 0
        self.seq = 0
        self.file_crc = 0xffff
        self.started = now
        self.finished = None
        self.retry_counts = dict.fromkeys(RETRY_KEYS,0)
        self.outcome = ""
        self.header_payload = name.encode("ascii").ljust(13, b"\0")+struct.pack("<I",size)
        self.kind = HEADER
        if wait_for_ready:
            self.phase = "arming"
            self.deadline = now+4
            self.message = "Waiting for next HP readiness beacon…"
        else:
            self._begin_header(now)

    def _begin_header(self, now):
        self.phase = "sending"
        self.message = "Opening destination on HP…"
        self._queue(HEADER,self.header_payload,now)

    def _close_file(self):
        if self.file is not None:
            self.file.close()
            self.file = None

    def _next(self, now):
        self.seq = (self.seq+1)&0xffff
        if self.sent == self.size:
            self.message = "Verifying and closing file on HP…"
            self._queue(FINISH, struct.pack("<H", self.file_crc), now)
            return
        try:
            n = min(self.block_size, self.size-self.sent)
            block = self.file.read(n)
            if len(block) != n:
                raise OSError("Source file changed or could not be read.")
        except Exception as exc:
            self.cancel(now, f"Source error: {exc}")
            return
        self.file_crc = crc(block, self.file_crc)
        self.message = f"Sending {self.filename}…"
        self._queue(DATA, block, now)

    def _retry(self, now, reason='no reply'):
        if self.tries >= MAX_TRIES:
            # A missing final acknowledgement is ambiguous: HP may
            # already have committed. Never claim failure or overwrite.
            if self.kind == FINISH:
                self.cancel(now, "Final acknowledgement missing; check destination on HP.")
            else:
                self.cancel(now, "Too many retries; cancelling transfer.")
            return
        self.retries += 1
        self.retry_counts[reason] += 1
        self.message = f"Retrying block {self.seq} ({reason})…"
        self._send_pending(now)

    def diagnostic_summary(self, now):
        if self.started is None:
            return ""
        end = self.finished if self.finished is not None else now
        elapsed = max(end-self.started,0.001)
        rate = self.sent / elapsed / 1024
        details = " • ".join(f"{key} {self.retry_counts[key]}" for key in RETRY_KEYS)
        return f"{self.sent:,}/{self.size:,} B • {rate:.2f} KiB/s • {elapsed:.1f} s • retries {self.retries} | {details}"

    def _terminal(self, now, ok, message):
        self._close_file()
        self.finished = now
        self.outcome = "success" if ok else "error"
        self.message = message
        self.phase = "closing"
        self.deadline = now+8

    def cancel(self, now, message="Transfer cancelled; waiting for HP…"):
        if self.phase not in ("ready", "arming", "sending", "cancelling"):
            return
        if self.phase == "cancelling":
            return
        self._close_file()
        self.phase = "cancelling"
        self.message = message
        self.outcome = "error"
        self.pending = request(self.token, CANCEL, self.seq)
        self.tries = 0
        self._send_pending(now)

    def on_reply(self, reply, now):
        if reply.code == READY:
            # Ignore a READY queued immediately before terminal replies.
            if self.phase == "mirror" and (reply.token != self.retired or now >= self.retired_until):
                self.token = reply.token
                self.phase = "ready"
                self.seq = 0
                self.last_ready = now
                self.outcome = ""
                self.started = self.finished = None
                self.size = self.sent = self.retries = 0
                self.retry_counts = dict.fromkeys(RETRY_KEYS,0)
                self.message = "HP ready — current DOS directory"
            elif self.phase in ("ready","arming") and reply.token == self.token:
                self.last_ready = now
                if self.phase=="arming":
                    self._begin_header(now)
            return
        if reply.token != self.token or self.phase == "mirror":
            return
        if reply.code == ERROR:
            message = ERRORS.get(reply.detail, f"HP error {reply.detail}")
            if reply.detail == 6 and self.phase == "cancelling":
                message = self.message + " (HP confirmed cancellation)"
            self._terminal(now, False, message)
            return
        if self.phase == "cancelling":
            # A CANCEL arriving after commit cannot undo a verified file.
            if reply.code == DONE and self.kind == FINISH and reply.seq == self.seq:
                self._confirm_done(now)
            elif reply.code == END:
                self._terminal(now, False, "Transfer ended; check destination on HP.")
            return
        if self.phase == "closing":
            if reply.code == END:
                self.deadline = min(self.deadline, now+1)
            elif reply.code == DONE and self.outcome == "success":
                self._send_close()
            return
        if self.phase != "sending" or reply.seq != self.seq:
            return
        if reply.code == RETRY:
            # Retry is advisory; don't advance from an unexpected reply.
            self._retry(now, RETRY_REASONS.get(reply.detail,"legacy"))
        elif reply.code == ACK and self.kind in (HEADER,DATA):
            self.sent += self.pending_len
            self._next(now)
        elif reply.code == DONE and self.kind == FINISH:
            self._confirm_done(now)

    def _send_close(self):
        try:
            self._write(request(self.token,CLOSE,self.seq))
        except Exception:
            pass  # HP will time out and restore mirroring anyway.

    def _confirm_done(self, now):
        self._send_close()
        self._terminal(now, True, f"Received and verified: {self.filename} ({self.size:,} bytes)")

    def mirror_resumed(self, now):
        prior = self.phase
        self._close_file()
        if prior in ("arming","sending","cancelling"):
            self.finished = now
            self.outcome = "error"
            self.message = "HP resumed mirroring before confirmed completion; check destination."
        elif prior == "ready":
            self.message = "HP returned to DOS."
        self.retired = self.token
        self.retired_until = now+4
        self.phase = "mirror"
        self.token = None

    def tick(self, now):
        if self.phase == "arming" and now >= self.deadline:
            self.cancel(now,"No fresh readiness beacon; cancelling. Check HP.")
        elif self.phase == "sending" and now >= self.deadline:
            self._retry(now, "write" if self.write_failed else "no reply")
        elif self.phase == "cancelling" and now >= self.deadline:
            if self.tries < 3:
                self._send_pending(now)
            else:
                self._terminal(now,False,"No cancellation acknowledgement; press ESC on HP and check destination.")
        elif self.phase == "closing" and now >= self.deadline:
            self.mirror_resumed(now)
        elif self.phase == "ready" and now-self.last_ready >= 4:
            self.mirror_resumed(now)
            self.message = "LXRECV no longer responding. Check HP."
