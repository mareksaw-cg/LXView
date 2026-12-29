#!/usr/bin/env python3
"""LX COM1 screen capture viewer; Python 3 + Tkinter + pyserial."""
import argparse
import struct
import time
from contextlib import contextmanager
from lxtransfer import Sender, Reply, ReplyScanner, suggest_filename, validate_filename
from lxfonts import FONT_GLYPHS, FONT_LABELS
from functools import lru_cache
from dataclasses import dataclass

VERSION = "0.5.8"

MAGIC = b"LX01"
GRAPHICS_MAGIC = b"LXG1"
HEADER = struct.Struct("<4sBBBBHH")
DELTA_MAGIC = b"LXD1"
COPY_MAGIC = b"LXR1"
COMPRESSED_MAGIC = b"LXZ1"
MAX_COMPRESSED_PAYLOAD = 432
MAX_COMPRESSED_SPAN = 2048
DELTA_HEADER = struct.Struct("<4sBBBBHHH")
SIZES = {2: 4000, 3: 4000, 4: 16384, 5: 16384, 6: 16384}
BAUD_RATES = (9600, 19200, 38400, 57600, 115200)
# Approximate LCD shades; actual HP color mapping depends on display settings.
COLORS = ("#d5dcc1", "#a9b39a", "#6a7766", "#242e25")
CGA = ("#000000", "#0000aa", "#00aa00", "#00aaaa",
       "#aa0000", "#aa00aa", "#aa5500", "#aaaaaa",
       "#555555", "#5555ff", "#55ff55", "#55ffff",
       "#ff5555", "#ff55ff", "#ffff55", "#ffffff")

@lru_cache(maxsize=1024)
def attribute_colors(attr, color=False, bright_bg=False):
    """Standard CGA RGBI palette or the earlier approximate LCD palette."""
    if color:
        return CGA[attr & 15], CGA[(attr >> 4) & (15 if bright_bg else 7)]
    return COLORS[round((attr & 7)*3/7)], COLORS[round(((attr >> 4) & 7)*3/7)]

CONTROL_GLYPHS = " ☺☻♥♦♣♠•◘○◙♂♀♪♫☼►◄↕‼¶§▬↨↑↓→←∟↔▲▼"

@dataclass(frozen=True)
class Frame:
    mode: int
    row: int
    col: int
    data: bytes

class Decoder:
    def __init__(self):
        self.buffer = bytearray()
        self.bad_headers = 0
        self.bad_checksums = 0
        self.bad_sequences = 0
        self.full_frames = 0
        self.graphics_bases = 0
        self.graphics_deltas = 0
        self.compressed_frames = 0
        self.compressed_span = 0
        self.compressed_wire_bytes = 0
        self.graphics_started = None
        self.graphics_last_patch_ms = None
        self.graphics_base_bytes = 0
        self.graphics_base_rle = 0
        self.delta_frames = 0
        self.scroll_frames = 0
        self.last_packet_size = 0
        self.base = None
        self.next_seq = 1
        self.last_full_ms = None
        self.last_full_size = 0
        self._full_started = None

    def feed(self, chunk, now=None):
        """Decode a serial-read chunk; timestamp complete full-frame reception.
        Timing starts on the read where LX01 is first recognized and ends on
        the read that completes the verified packet. Deltas never overwrite it.
        """
        if now is None:
            now = time.monotonic()
        self.buffer.extend(chunk)
        frames = []
        while True:
            positions = [p for p in (self.buffer.find(MAGIC),
                         self.buffer.find(DELTA_MAGIC), self.buffer.find(COPY_MAGIC),
                         self.buffer.find(GRAPHICS_MAGIC),
                         self.buffer.find(COMPRESSED_MAGIC)) if p >= 0]
            if not positions:
                self._full_started = None
                del self.buffer[:-3]
                break
            start = min(positions)
            if start:
                self._full_started = None
                del self.buffer[:start]
            if self.buffer[:4] == GRAPHICS_MAGIC:
                self._full_started = None
                if len(self.buffer) < HEADER.size:
                    break
                _, mode, row, col, reserved, length, checksum = HEADER.unpack_from(self.buffer)
                if (mode not in (4,5,6) or row != 255 or col > 63 or
                        reserved != 0 or length != 0):
                    self.bad_headers += 1
                    self.base = None
                    del self.buffer[0]
                    continue
                if (sum(self.buffer[4:10]) & 0xFFFF) != checksum:
                    self.bad_checksums += 1
                    self.base = None
                    del self.buffer[0]
                    continue
                end = HEADER.size
                del self.buffer[:end]
                frame = Frame(mode, row, col, bytes(SIZES[mode]))
                self.base = frame
                self.next_seq = 1
                self.graphics_bases += 1
                self.graphics_started = now
                self.graphics_last_patch_ms = 0
                self.graphics_base_bytes = end
                self.graphics_base_rle = 0
            elif self.buffer[:4] == MAGIC:
                if self._full_started is None:
                    self._full_started = now
                if len(self.buffer) < HEADER.size:
                    break
                _, mode, row, col, reserved, length, checksum = HEADER.unpack_from(self.buffer)
                if reserved != 0 or SIZES.get(mode) != length:
                    self._full_started = None
                    self.bad_headers += 1
                    self.base = None
                    del self.buffer[0]
                    continue
                end = HEADER.size + length
                if len(self.buffer) < end:
                    break
                data = bytes(self.buffer[HEADER.size:end])
                if sum(data) & 0xFFFF != checksum:
                    self._full_started = None
                    self.bad_checksums += 1
                    self.base = None
                    del self.buffer[0]
                    continue
                del self.buffer[:end]
                frame = Frame(mode, row, col, data)
                self.base = frame
                self.next_seq = 1
                self.full_frames += 1
                self.graphics_started = None
                self.last_full_ms = max(0, round((now - self._full_started) * 1000))
                self.last_full_size = end
                self._full_started = None
            else:
                self._full_started = None
                if len(self.buffer) < DELTA_HEADER.size:
                    break
                magic, mode, row, col, seq, offset, length, checksum = DELTA_HEADER.unpack_from(self.buffer)
                is_copy = magic == COPY_MAGIC
                is_compressed = magic == COMPRESSED_MAGIC
                size = SIZES.get(mode, 0)
                is_graphics = mode in (4,5,6)
                if (not size or offset % 2 or not 1 <= seq <= 255 or
                        (is_copy and (is_graphics or length != 4 or offset >= 4000)) or
                        (is_compressed and (not is_graphics or offset >= size or
                                            not 1 <= length <= MAX_COMPRESSED_PAYLOAD)) or
                        (not is_copy and not is_compressed and (length % 2 or offset + length > size)) or
                        (is_graphics and (row != 255 or col > 63))):
                    self.bad_headers += 1
                    self.base = None
                    del self.buffer[0]
                    continue
                end = DELTA_HEADER.size + length
                if len(self.buffer) < end:
                    break
                patch = bytes(self.buffer[DELTA_HEADER.size:end])
                if ((sum(self.buffer[4:12]) + sum(patch)) & 0xffff) != checksum:
                    self.bad_checksums += 1
                    self.base = None
                    del self.buffer[0]
                    continue
                del self.buffer[:end]
                if (self.base is None or self.base.mode != mode or
                        self.next_seq != seq):
                    self.bad_sequences += 1
                    self.base = None
                    continue
                data = bytearray(self.base.data)
                if is_copy:
                    rows,width,shift,reserved = struct.unpack("<BBbB",patch)
                    drow,dcol = divmod(offset//2,80)
                    srow = drow + shift
                    if (reserved != 0 or shift == 0 or not 1 <= rows <= 25
                            or not 1 <= width <= 80 or dcol+width > 80
                            or drow+rows > 25 or srow < 0 or srow+rows > 25):
                        self.bad_headers += 1
                        self.base = None
                        continue
                    # Read only from immutable old screen, so overlapping copies work.
                    old = self.base.data
                    for y in range(rows):
                        dest = ((drow+y)*80+dcol)*2
                        src = ((srow+y)*80+dcol)*2
                        data[dest:dest+2*width] = old[src:src+2*width]
                    self.scroll_frames += 1
                elif is_compressed:
                    try:
                        span = apply_compressed(data, offset, patch)
                    except ValueError:
                        self.bad_headers += 1
                        self.base = None
                        continue
                    self.graphics_deltas += 1
                    self.delta_frames += 1
                    self.compressed_frames += 1
                    self.compressed_span += span
                    self.compressed_wire_bytes += end
                else:
                    data[offset:offset+length] = patch
                    self.delta_frames += 1
                    if is_graphics:
                        self.graphics_deltas += 1
                frame = Frame(mode, row, col, bytes(data))
                self.base = frame
                self.next_seq = 1 if seq == 255 else seq + 1
                if is_graphics and self.graphics_started is not None:
                    self.graphics_last_patch_ms = max(0, round((now-self.graphics_started)*1000))
                    self.graphics_base_bytes += end
                    self.graphics_base_rle += int(is_compressed)
            self.last_packet_size = end
            frames.append(frame)
        return frames

def apply_compressed(data, offset, patch):
    """Apply validated LXZ1 word tokens to a temporary graphics image.

    Skip unchanged words, repeat one little-endian word, or copy literals.
    Reject truncation and expansion outside the 2 KiB candidate or image.
    The caller discards the temporary image on any error.
    """
    p, dest = 0, offset
    limit = min(len(data), offset + MAX_COMPRESSED_SPAN)
    while p < len(patch):
        token = patch[p]
        p += 1
        if token < 0x80:
            count = 2 * (token + 1)
        else:
            count = 2 * ((token & 0x3f) + 1)
        if dest + count > limit:
            raise ValueError("LXZ1 expansion exceeds image or span")
        if token >= 0xc0:
            if p + count > len(patch):
                raise ValueError("truncated LXZ1 literal")
            data[dest:dest+count] = patch[p:p+count]
            p += count
        elif token >= 0x80:
            if p + 2 > len(patch):
                raise ValueError("truncated LXZ1 repeat")
            data[dest:dest+count] = patch[p:p+2] * (count//2)
            p += 2
        dest += count
    return dest - offset

def encode_compressed(frame, sequence, offset, patch):
    """Reference LXZ1 packet wrapper for wire protocol tests."""
    header = DELTA_HEADER.pack(COMPRESSED_MAGIC, frame.mode, frame.row, frame.col,
                               sequence, offset, len(patch), 0)
    checksum = (sum(header[4:12]) + sum(patch)) & 0xffff
    return header[:12] + struct.pack("<H", checksum) + patch

def encode(frame):
    return HEADER.pack(MAGIC, frame.mode, frame.row, frame.col, 0,
                       len(frame.data), sum(frame.data) & 0xFFFF) + frame.data

def encode_graphics_base(mode, palette):
    """Reference encoder for the 12-byte progressive zero-screen marker."""
    header = HEADER.pack(GRAPHICS_MAGIC, mode, 255, palette, 0, 0, 0)
    return header[:10] + struct.pack("<H", sum(header[4:10]) & 0xffff)

def encode_delta(frame, sequence, offset, patch):
    """Reference encoder for tests; actual HP encoder is in LXSEND.s."""
    header = DELTA_HEADER.pack(DELTA_MAGIC, frame.mode, frame.row, frame.col,
                               sequence, offset, len(patch), 0)
    checksum = (sum(header[4:12]) + sum(patch)) & 0xffff
    return header[:12] + struct.pack("<H", checksum) + patch

def encode_scroll(frame,sequence,offset,rows,width,shift,reserved=0):
    """Reference LXR1 copy encoder for tests."""
    patch=struct.pack("<BBbB",rows,width,shift,reserved)
    header=DELTA_HEADER.pack(COPY_MAGIC,frame.mode,frame.row,frame.col,sequence,offset,4,0)
    checksum=(sum(header[4:12])+sum(patch))&0xffff
    return header[:12]+struct.pack("<H",checksum)+patch

@lru_cache(maxsize=256)
def character(value):
    if value < 32:
        return CONTROL_GLYPHS[value]
    if value == 127:
        return "⌂"
    return bytes([value]).decode("cp437")

def graphics_palette(frame, color=False):
    """CGA logical colors; LCD shades intentionally approximate the HP mapping.
    The graphics marker/patch col byte is the BIOS color-select shadow,
    not a text cursor. Legacy LX01 graphics frames may have col=255.
    Direct 3D9 writes not reflected in the BIOS data area are not captured.
    """
    if not color:
        return (COLORS[0], COLORS[3]) if frame.mode == 6 else COLORS
    reg = frame.col if frame.row == 255 and frame.col <= 63 else (0x3f if frame.mode == 6 else 0x30)
    if frame.mode == 6:
        return (CGA[0], CGA[reg & 15])
    intensity = 8 if reg & 16 else 0
    if frame.mode == 5:
        indices = (3, 4, 7)  # IBM CGA mode 5 RGB palette
    elif reg & 32:
        indices = (3, 5, 7)
    else:
        indices = (2, 4, 6)
    return (CGA[reg & 15],) + tuple(CGA[i+intensity] for i in indices)

@lru_cache(maxsize=64)
def _graphics_lut(mode, colors):
    palette = [bytes.fromhex(color[1:]) for color in colors]
    if mode == 6:
        return tuple(b"".join(palette[(b >> shift) & 1] for shift in range(7,-1,-1))
                     for b in range(256))
    return tuple(b"".join(palette[(b >> shift) & 3]*2 for shift in (6,4,2,0))
                 for b in range(256))

def graphics(frame, color=False):
    """Return row-major RGB pixels at 640x200; both CGA banks are interleaved."""
    lut = _graphics_lut(frame.mode, graphics_palette(frame, color))
    output = bytearray()
    for y in range(200):
        offset = (y % 2) * 8192 + (y // 2) * 80
        output.extend(b"".join(lut[b] for b in frame.data[offset:offset+80]))
    return bytes(output)

@lru_cache(maxsize=32)
def _vertical_row_map(height):
    # Nearest source row by pixel center, preserving sharp edges.
    return tuple(((2*y+1)*200)//(2*height) for y in range(height))

def stretch_graphics_rows(raw, height):
    """Resize a 640x200 RGB image to 640xheight without horizontal changes."""
    if height < 1:
        raise ValueError("graphics height must be positive")
    if len(raw) != 640*200*3:
        raise ValueError("expected a 640x200 RGB bitmap")
    if height == 200:
        return raw
    stride = 640*3
    return b"".join(raw[y*stride:(y+1)*stride] for y in _vertical_row_map(height))

def graphics_scale(width, height):
    """Return original integer/half-step zoom and subsample factors."""
    import math
    ratio = min(max(1, width)/640, max(1, height)/200)
    if ratio >= 1:
        if 1.5 <= ratio < 2:
            return 3, 2
        return max(1, int(ratio)), 1
    return 1, max(1, math.ceil(1/ratio))

# Each update is bounded to limit time spent in a single Tcl/Tk upload.
MAX_UPLOAD_PIXELS = 96_000
MAX_DIRTY_REGIONS = 32
CGA_ROW_OFFSETS = tuple((y % 2)*8192 + (y//2)*80 for y in range(200))


@dataclass(frozen=True)
class RasterRect:
    """Horizontal CGA byte/text cell range and vertical OUTPUT pixel range, exclusive ends."""
    left: int
    right: int
    top: int
    bottom: int


@lru_cache(maxsize=128)
def _scaled_byte_lut(mode, colors, positions):
    """Expand a CGA byte directly into its final horizontally sampled RGB pixels."""
    lut = _graphics_lut(mode, colors)
    if positions == tuple(range(8)):
        return lut
    return tuple(b"".join(rgb[3*p:3*p+3] for p in positions) for rgb in lut)


class ScaledRaster:
    """Pure renderer: exactly the previous zoom/subsample geometry and pixel mapping.

    Dirty bounds are derived from complete decoded CGA snapshots, not packet
    boundaries, so skipped intermediate frames, palette updates and scrolls
    cannot corrupt the image. Only the final visible pixels are generated.
    """
    def __init__(self, mode, colors, canvas_width, canvas_height, stretch):
        from bisect import bisect_left
        zoom, div = graphics_scale(canvas_width, canvas_height)
        self.width = (640*zoom + div-1)//div
        self.height = canvas_height if stretch else (200*zoom + div-1)//div
        self.ysource = (_vertical_row_map(self.height) if stretch else
                        tuple(y*div//zoom for y in range(self.height)))
        self.yedges = tuple(bisect_left(self.ysource,y) for y in range(201))
        self.xedges = tuple((b*8*zoom + div-1)//div for b in range(81))
        self.tables = tuple(_scaled_byte_lut(mode, colors,
                    tuple(x*div//zoom - b*8 for x in range(self.xedges[b],self.xedges[b+1])))
                    for b in range(80))
        self.uniform = self.tables[0] if all(t is self.tables[0] for t in self.tables) else None

    def bounds(self, rect):
        return self.xedges[rect.left], rect.top, self.xedges[rect.right], rect.bottom

    def area(self, rect):
        return (self.xedges[rect.right]-self.xedges[rect.left])*(rect.bottom-rect.top)

    def dirty_regions(self, previous, current, max_pixels=MAX_UPLOAD_PIXELS):
        """Return bounded, non-overlapping patch bands; merging may redraw clean pixels."""
        if max_pixels < self.width:
            raise ValueError("upload budget must accommodate one image row")
        if previous is None:
            regions = [RasterRect(0,80,0,self.height)]
        elif previous == current:
            return []
        else:
            regions = []
            for y,off in enumerate(CGA_ROW_OFFSETS):
                top,bottom = self.yedges[y:y+2]
                if top == bottom:
                    continue
                old,new = previous[off:off+80], current[off:off+80]
                if old == new:
                    continue
                left = next(i for i in range(80) if old[i] != new[i])
                right = next(i+1 for i in range(79,-1,-1) if old[i] != new[i])
                if self.xedges[left] == self.xedges[right]:
                    continue  # all changed pixels were subsampled away
                rect = RasterRect(left,right,top,bottom)
                if regions:
                    last = regions[-1]
                    merged = RasterRect(min(last.left,left),max(last.right,right),last.top,bottom)
                    # Favor fewer Tk calls when adjacent rows share a dirty band.
                    if top-last.bottom <= 2 and self.area(merged) <= 1.4*(self.area(last)+self.area(rect))+1024:
                        regions[-1] = merged
                        continue
                regions.append(rect)
            if len(regions) > MAX_DIRTY_REGIONS:
                # Many scattered changes: one bounding rectangle avoids hundreds of Tk calls.
                regions = [RasterRect(min(r.left for r in regions),max(r.right for r in regions),
                                      regions[0].top,regions[-1].bottom)]
        result = []
        for r in regions:
            width = self.xedges[r.right]-self.xedges[r.left]
            rows_per_upload = max(1,max_pixels//width)
            result.extend(RasterRect(r.left,r.right,y,min(y+rows_per_upload,r.bottom))
                          for y in range(r.top,r.bottom,rows_per_upload))
        return result

    def rgb(self, data, rect):
        """Generate just one dirty rectangle, reusing repeated source rows."""
        tables = self.tables[rect.left:rect.right]
        last_source = -1
        row = b""
        rows = []
        for y in range(rect.top,rect.bottom):
            source = self.ysource[y]
            if source != last_source:
                off = CGA_ROW_OFFSETS[source]
                values = data[off+rect.left:off+rect.right]
                if self.uniform is not None:
                    lut = self.uniform
                    row = b"".join(lut[b] for b in values)
                else:
                    row = b"".join(lut[b] for lut,b in zip(tables,values))
                last_source = source
            rows.append(row)
        return b"".join(rows)

    def ppm(self, data, rect):
        x,y,x1,y1 = self.bounds(rect)
        return f"P6\n{x1-x} {y1-y}\n255\n".encode("ascii") + self.rgb(data,rect)


@lru_cache(maxsize=16384)
def _text_rgb_row(mask, samples, foreground, background):
    """Expand one bitmap-glyph row into final-size RGB, no Tk per-cell calls."""
    if mask == 0 or foreground == background:
        return background*len(samples)
    if mask == 255:
        return foreground*len(samples)
    return b"".join(foreground if mask & (128 >> x) else background for x in samples)


class BitmapTextRaster:
    """Nearest-neighbor 640x200 text glyphs scaled to the existing text canvas.

    Like the graphics path, this plans bounded patches against a complete,
    actually uploaded immutable snapshot. The text cursor is a separate
    canvas item, never part of these background/glyph pixels.
    """
    def __init__(self, style, color, bright_bg, width, height):
        from bisect import bisect_left
        if width < 1 or height < 1:
            raise ValueError("text canvas dimensions must be positive")
        self.width, self.height = width, height
        self.glyphs = FONT_GLYPHS[style]
        self.palette = tuple(tuple(bytes.fromhex(c[1:]) for c in attribute_colors(a,color,bright_bg))
                             for a in range(256))
        xs = tuple(((2*x+1)*640)//(2*width) for x in range(width))
        self.ysource = _vertical_row_map(height)
        self.xedges = tuple(bisect_left(xs,c*8) for c in range(81))
        self.yedges = tuple(bisect_left(self.ysource,r*8) for r in range(26))
        self.native_yedges = tuple(bisect_left(self.ysource,y) for y in range(201))
        self.samples = tuple(tuple(xs[x]-c*8 for x in range(self.xedges[c],self.xedges[c+1]))
                             for c in range(80))

    def bounds(self, rect):
        return self.xedges[rect.left], rect.top, self.xedges[rect.right], rect.bottom

    def area(self, rect):
        x,y,x1,y1 = self.bounds(rect)
        return (x1-x)*(y1-y)

    def cursor_bounds(self,row,col):
        """One native bitmap row of underline; hide if the cell is invisible."""
        if not (0 <= row < 25 and 0 <= col < 80):
            return None
        x,x1=self.xedges[col:col+2]
        y,y1=self.yedges[row:row+2]
        if x==x1 or y==y1:
            return None
        return (x,min(y1-1,self.native_yedges[row*8+7]),x1,y1)

    def dirty_regions(self, previous, current, max_pixels=MAX_UPLOAD_PIXELS):
        """Return patch rectangles plus the number of changed text cells."""
        if len(current)!=4000 or (previous is not None and len(previous)!=4000):
            raise ValueError("expected an 80x25 text snapshot")
        if max_pixels < self.width:
            raise ValueError("upload budget must accommodate one image row")
        if previous is None:
            regions=[RasterRect(0,80,0,self.height)]
            changed=2000
        elif previous==current:
            return [],0
        else:
            regions=[]
            changed=0
            for row in range(25):
                off=row*160
                old,new=previous[off:off+160],current[off:off+160]
                if old==new:
                    continue
                cols=[c for c in range(80) if old[2*c:2*c+2]!=new[2*c:2*c+2]]
                changed+=len(cols)
                top,bottom=self.yedges[row:row+2]
                if top==bottom:
                    continue
                # One span per logical row keeps the number of Tk calls bounded.
                left,right=cols[0],cols[-1]+1
                if self.xedges[left]==self.xedges[right]:
                    continue
                rect=RasterRect(left,right,top,bottom)
                if regions:
                    last=regions[-1]
                    merged=RasterRect(min(last.left,left),max(last.right,right),last.top,bottom)
                    if top-last.bottom<=2 and self.area(merged)<=1.4*(self.area(last)+self.area(rect))+1024:
                        regions[-1]=merged
                        continue
                regions.append(rect)
        result=[]
        for rect in regions:
            width=self.xedges[rect.right]-self.xedges[rect.left]
            rows_per_upload=max(1,max_pixels//width)
            result.extend(RasterRect(rect.left,rect.right,y,min(y+rows_per_upload,rect.bottom))
                          for y in range(rect.top,rect.bottom,rows_per_upload))
        return result,changed

    def rgb(self,data,rect):
        glyphs,palette=self.glyphs,self.palette
        samples=self.samples[rect.left:rect.right]
        last_source=-1
        pixels=b""
        rows=[]
        for y in range(rect.top,rect.bottom):
            sy=self.ysource[y]
            if sy!=last_source:
                off=(sy//8)*160+rect.left*2
                values=data[off:off+(rect.right-rect.left)*2]
                gy=sy%8
                pixels=b"".join(_text_rgb_row(glyphs[c][gy],positions,*palette[a])
                                 for c,a,positions in zip(values[::2],values[1::2],samples))
                last_source=sy
            rows.append(pixels)
        return b"".join(rows)

    def ppm(self,data,rect):
        x,y,x1,y1=self.bounds(rect)
        return f"P6\n{x1-x} {y1-y}\n255\n".encode("ascii")+self.rgb(data,rect)


def put_photo_patch(photo, ppm, x, y):
    """Tk's binary PPM put supports destination coordinates without new images.
    Tkinter.PhotoImage.put does not expose its -format option directly.
    """
    photo.tk.call(str(photo),"put",ppm,"-format","PPM","-to",x,y)


@dataclass
class RasterBatch:
    key: tuple
    frame: Frame
    plan: object  # ScaledRaster or BitmapTextRaster
    regions: list
    started: float
    profile_epoch: int
    next_region: int = 0
    work_seconds: float = 0.0


def demo_frame(index):
    buffer = bytearray(b" \x07" * 2000)
    lines = [
        "LX COM1 Viewer - synthetic test screen",
        "This image is generated on the receiving computer.",
        "Start the serial receiver, then run LXSEND on the HP.",
        "Press F11 to toggle fullscreen.",
        "",
        f"Demo update: {index}",
        "ABCDEFGHIJKLMNOPQRSTUVWXYZ 0123456789",
        "Text attributes: ",
    ]
    for y, line in enumerate(lines):
        for x, ch in enumerate(line):
            p = (y * 80 + x) * 2
            buffer[p] = ord(ch)
    for x in range(16):
        p = (9 * 80 + x * 3) * 2
        buffer[p:p+2] = bytes([ord("A")+x, x])
    for y, line in ((11, " White on blue (attribute 1F) "),
                    (12, " Black on cyan (attribute 30) ")):
        attr = 0x1f if y==11 else 0x30
        for x,ch in enumerate(line):
            p = (y*80+x)*2
            buffer[p:p+2] = bytes([ord(ch),attr])
    return Frame(3, 5, 15, bytes(buffer))

def font_demo_frame():
    """Offline CP437 chart with all 256 bytes and sample borders."""
    buffer=bytearray(b" \x07"*2000)
    def write(row,col,line,attr=7):
        for x,c in enumerate(line):
            p=2*(row*80+col+x)
            buffer[p:p+2]=bytes([c,attr])
    write(0,2,b"CP437 font chart. Choose Text font in More options.",15)
    for col in range(16):
        write(2,6+3*col,bytes([ord("0123456789ABCDEF"[col])]),14)
    for row in range(16):
        write(3+row,2,(f"{row:X}x").encode("ascii"),14)
        for col in range(16):
            write(3+row,6+3*col,bytes([16*row+col]),0x1f)
    write(20,2,b"Single:",15)
    write(20,12,bytes([218,196,196,196,191,32,192,196,193,196,217]),15)
    write(22,2,b"Double:",15)
    write(22,12,bytes([201,205,205,205,187,32,200,205,202,205,188]),15)
    return Frame(3,255,255,bytes(buffer))


class PerformanceProfile:
    """Optional wall-clock stage timings; no forced Tk flush or printing per frame."""
    def __init__(self, enabled=False, clock=time.perf_counter):
        self.enabled = enabled
        self.clock = clock
        self.reset()

    def reset(self):
        self.started = self.clock()
        self.samples = {}
        self.counters = {}
        self.epoch = getattr(self,"epoch",0)+1

    def record(self, name, seconds):
        if self.enabled:
            count, total, peak, _ = self.samples.get(name, (0, 0., 0., 0.))
            self.samples[name] = (count + 1, total + seconds, max(peak, seconds), seconds)

    def increment(self, name, amount=1):
        if self.enabled:
            self.counters[name] = self.counters.get(name,0)+amount

    @contextmanager
    def measure(self, name):
        if not self.enabled:
            yield
            return
        start = self.clock()
        try:
            yield
        finally:
            self.record(name, self.clock() - start)

    def report(self):
        if not self.enabled:
            return "Profiling disabled. Start LXView with --profile to enable."
        lines = [f"Performance profile • {self.clock()-self.started:.1f} s (wall clock)",
                 f"{'Stage':26} {'Count':>7} {'Avg ms':>9} {'Max ms':>9} {'Last ms':>9}"]
        for name, (count, total, peak, last) in self.samples.items():
            lines.append(f"{name:26} {count:7,d} {total*1000/count:9.2f} {peak*1000:9.2f} {last*1000:9.2f}")
        if self.counters:
            lines.append("")
            lines.extend(f"{name}: {count:,}" for name,count in self.counters.items())
        lines.append("Paint total includes its rendering sub-stages; do not sum overlapping stages.")
        lines.append("Raster batch elapsed includes yields between uploads; Paint total sums active work.")
        lines.append("Tk timings measure synchronous calls, not deferred display/compositor work.")
        return "\n".join(lines)


def graphics_demo_frame(mode, index=0):
    """Small animated CGA test pattern, generated locally without the HP."""
    if mode not in (4, 6):
        raise ValueError("demo mode must be 4 or 6")
    data = bytearray(16384)
    for y in range(200):
        offset = (y % 2)*8192 + (y//2)*80
        for x in range(80):
            if mode == 6:
                val = (0xff if (x//10 + y//25) % 2 else 0x00)
            else:
                val = (0x00, 0x55, 0xaa, 0xff)[(x//10 + y//25) % 4]
            if (x - index) % 80 < 2:
                val ^= 0xff
            data[offset+x] = val
    return Frame(mode, 255, 0x3f if mode == 6 else 0x30, bytes(data))


def transfer_panel_state(sender, now, dismissed=False):
    """UI state only; no effect on the existing transfer protocol."""
    if sender is None:
        return False, False, False
    visible = sender.paused or (bool(sender.message) and not dismissed)
    can_send = sender.ready(now)
    can_cancel = sender.phase in ("ready", "arming", "sending")
    return visible, can_send, can_cancel


def make_parser():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", help="e.g. COM5, /dev/ttyUSB0 or /dev/cu.usbserial-...")
    parser.add_argument("--baud", type=int, choices=BAUD_RATES, default=19200,
                        help="must match LXSEND /B:rate (default: 19200)")
    parser.add_argument("--color", "--colour", action="store_true",
                        help="show original DOS RGBI text colors (F2 toggles)")
    parser.add_argument("--stretch", action="store_true",
                        help="stretch graphics vertically to fill the viewer (F3 toggles)")
    parser.add_argument("--font", choices=tuple(FONT_LABELS), default="smooth",
                        help="text font: smooth, classic (8x8 Regular), or bold (8x8 Bold)")
    parser.add_argument("--bright-bg", action="store_true",
                        help="interpret attribute bit 7 as bright background in color mode")
    parser.add_argument("--no-autosync", action="store_true", help="disable automatic full-screen requests")
    parser.add_argument("--list", action="store_true", help="list available serial ports")
    parser.add_argument("--demo", action="store_true", help="preview a synthetic screen without an HP")
    parser.add_argument("--profile", action="store_true", help="measure decoding/rendering performance; print a report every five seconds")
    parser.add_argument("--legacy-graphics", action="store_true", help="compare using the v0.5.6 full-image graphics renderer")
    parser.add_argument("--file-block", type=int, choices=(64,128,256), default=256,
                        help="file payload bytes per packet (default 256; try 128 or 64 if retries occur)")
    return parser

def main():
    parser = make_parser()
    args = parser.parse_args()
    if args.list:
        try:
            from serial.tools import list_ports
        except ImportError:
            parser.error("install pyserial: python -m pip install pyserial")
        for p in list_ports.comports():
            print(p.device, "-", p.description)
        return

    def open_serial(port, baud):
        import serial
        return serial.Serial(port, baud, bytesize=8, parity="N", stopbits=1,
                             timeout=0, write_timeout=0.1, xonxoff=False,
                             rtscts=False, dsrdtr=False)

    serial_port = None
    if args.port and not args.demo:
        try:
            serial_port = open_serial(args.port, args.baud)
        except Exception as exc:
            parser.error(str(exc))

    import tkinter as tk
    from tkinter import font, filedialog, simpledialog, messagebox, ttk
    import sys
    import webbrowser
    BG, PANEL, TEXT, MUTED, ACCENT = "#101416", "#1a2323", "#e7eee8", "#a2b3aa", "#b5c9ad"
    root = tk.Tk()
    root.title(f"LXView {VERSION}")
    root.geometry("1000x420")
    root.configure(bg=BG)
    root.columnconfigure(0, weight=1)
    root.rowconfigure(1, weight=1)
    style = ttk.Style(root)
    if "clam" in style.theme_names():
        style.theme_use("clam")
    style.configure("LX.TButton", background="#25302e", foreground=TEXT, padding=(8, 5), borderwidth=0)
    style.map("LX.TButton", background=[("active", "#314539")], foreground=[("disabled", "#71817a")])
    style.configure("LX.Horizontal.TProgressbar", background=ACCENT, troughcolor=BG)
    profile = PerformanceProfile(args.profile)
    state = {"frame": None, "image": None, "index": 0, "bytes": 0,
             "frame_started": None, "last_ms": None, "color": args.color,
             "stretch": args.stretch, "auto_sync": not args.no_autosync,
             "last_sync": time.monotonic(), "sync_count": 0, "sync_error": "",
             "last_data": time.monotonic(), "demo": 3 if args.demo else None, "demo_next": 0,
             "connection_error": "", "fullscreen": False, "dismissed": False,
             "picking": False, "last_poll": None, "paint_dirty": False, "paint_job": None,
             "render_kind": None, "raster_batch": None, "raster_drawn": None, "raster_key": None,
             "graphics_error": "", "text_error": "", "font_choice": args.font}
    decoder = Decoder()
    # The serial event loop remains the sole owner of screen and file I/O.
    sender = Sender(serial_port.write, args.file_block) if serial_port is not None and args.baud == 115200 else None
    scanner = ReplyScanner()

    toolbar = tk.Frame(root, bg=PANEL)
    toolbar.grid(row=0, column=0, sticky="ew")
    tk.Label(toolbar, text="LXView", font=("TkDefaultFont", 15, "bold"), fg=ACCENT,
             bg=PANEL).pack(side="left", padx=(10, 8), pady=6)
    canvas = tk.Canvas(root, bg=COLORS[0], highlightthickness=0)
    canvas.grid(row=1, column=0, sticky="nsew", padx=6, pady=6)
    status = tk.StringVar(value="")
    font_choice = tk.StringVar(value=args.font)
    footer = tk.Label(root, textvariable=status, anchor="w", bg=PANEL, fg=MUTED, width=1, padx=10, pady=5)
    footer.grid(row=2, column=0, sticky="ew")

    transfer_panel = tk.Frame(root, bg=PANEL, padx=10, pady=6)
    transfer_panel.grid(row=3, column=0, sticky="ew")
    transfer_panel.grid_remove()
    transfer_info = tk.StringVar(value="")
    tk.Label(transfer_panel, textvariable=transfer_info, anchor="w", bg=PANEL, fg=TEXT, width=1).pack(fill="x")
    transfer_row = tk.Frame(transfer_panel, bg=PANEL)
    transfer_row.pack(fill="x", pady=(4, 0))
    progress = ttk.Progressbar(transfer_row, mode="determinate", maximum=100, style="LX.Horizontal.TProgressbar")
    progress.pack(side="right", fill="x", expand=True, padx=(10, 0))
    transfer_stats = tk.StringVar(value="")
    stats_label = tk.Label(transfer_panel, textvariable=transfer_stats, anchor="w", bg=PANEL,
                           fg=MUTED, justify="left", wraplength=950, width=1)

    def set_value(var, value):
        if var.get() != value:
            var.set(value)

    def button(parent, text, action):
        btn = ttk.Button(parent, text=text, command=action, style="LX.TButton", width=max(5, len(text)))
        btn.pack(side="left", padx=(0, 4), pady=4 if parent is toolbar else 0)
        return btn

    def choose_file():
        owner = sender
        if owner is None or not owner.ready(time.monotonic()) or state["picking"]:
            return
        token = owner.token
        state["picking"] = True
        refresh_transfer()
        try:
            path = filedialog.askopenfilename(parent=root, title="Select a file to send to HP 200LX")
            if not path or sender is not owner or owner.token != token or owner.phase != "ready":
                return
            name = simpledialog.askstring("DOS destination name", "Save in the HP's current directory as (DOS 8.3):",
                                          initialvalue=suggest_filename(path), parent=root)
            if name is None:
                return
            if sender is not owner or owner.token != token or owner.phase != "ready":
                messagebox.showinfo("Send file", "HP is no longer waiting. Run LXRECV again.", parent=root)
                return
            owner.start(path, validate_filename(name), time.monotonic(), wait_for_ready=True)
        except (ValueError, OSError) as exc:
            messagebox.showerror("Send file", str(exc), parent=root)
        finally:
            state["picking"] = False
            refresh_transfer()

    def cancel_or_dismiss():
        if sender is not None and sender.paused:
            sender.cancel(time.monotonic())
        else:
            state["dismissed"] = True
        refresh_transfer()
        update_status()

    send_btn = button(transfer_row, "Send file…", choose_file)
    cancel_btn = button(transfer_row, "Cancel", cancel_or_dismiss)
    send_btn.pack_forget()
    transfer_ui = [None]

    def refresh_transfer():
        now = time.monotonic()
        paused = bool(sender and sender.paused)
        if paused:
            state["dismissed"] = False
            if state["fullscreen"]:
                set_fullscreen(False)
        visible, ready, cancellable = transfer_panel_state(sender, now, state["dismissed"])
        visible = visible and not state["fullscreen"]
        enabled = ready and not state["picking"]
        msg = sender.message if sender else ""
        stats = sender.diagnostic_summary(now) if visible and sender else ""
        percent = (100*sender.sent/sender.size if sender.size else (100 if sender.outcome=="success" else 0)) if sender else 0
        values = (visible, ready, enabled, cancellable, paused, msg, stats, percent, serial_port is not None)
        if values == transfer_ui[0]:
            return
        transfer_ui[0] = values
        sync_btn.configure(state="normal" if serial_port is not None and not paused else "disabled")
        full_btn.configure(state="disabled" if paused else "normal")
        if not visible:
            transfer_panel.grid_remove()
            return
        transfer_panel.grid()
        set_value(transfer_info, "Choose a file for the HP…" if state["picking"] else msg)
        if ready:
            if not send_btn.winfo_manager():
                send_btn.pack(side="left", padx=(0, 4), before=cancel_btn)
            send_btn.configure(state="normal" if enabled else "disabled")
        else:
            send_btn.pack_forget()
        cancel_btn.configure(text="Cancel" if paused else "Dismiss",
                             state="normal" if not paused or cancellable else "disabled")
        set_value(transfer_stats, stats)
        if stats:
            if not stats_label.winfo_manager():
                stats_label.pack(fill="x", pady=(4,0))
        else:
            stats_label.pack_forget()
        progress.configure(value=percent)

    def set_fullscreen(enabled):
        if enabled and sender is not None and sender.paused:
            return
        state["fullscreen"] = bool(enabled)
        root.attributes("-fullscreen", state["fullscreen"])
        if enabled:
            toolbar.grid_remove()
            footer.grid_remove()
            transfer_panel.grid_remove()
        else:
            toolbar.grid()
            footer.grid()
        transfer_ui[0] = None
        refresh_transfer()

    def connect_or_disconnect():
        nonlocal serial_port, sender, scanner, decoder
        if serial_port is not None:
            if sender and sender.paused:
                if not messagebox.askyesno("Disconnect", "Cancel the active transfer and disconnect? The HP may need ESC.", parent=root):
                    return
                sender.cancel(time.monotonic())
                sender.mirror_resumed(time.monotonic())
            serial_port.close()
            serial_port = None
            state["last_poll"] = None
            update_controls()
            update_status()
            return
        try:
            from serial.tools import list_ports
            devices = list(list_ports.comports())
        except ImportError:
            messagebox.showerror("Connect", "Install pyserial first (python -m pip install pyserial).", parent=root)
            return
        dialog = tk.Toplevel(root)
        dialog.title("Connect to HP 200LX")
        dialog.transient(root)
        dialog.resizable(False, False)
        body = ttk.Frame(dialog, padding=12)
        body.pack(fill="both", expand=True)
        ttk.Label(body, text="Serial port (USB–RS232)").grid(row=0, column=0, sticky="w")
        selections = [p.device for p in devices]
        port_var = tk.StringVar(value=args.port or (selections[0] if selections else ""))
        port_box = ttk.Combobox(body, textvariable=port_var, values=selections, width=32)
        port_box.grid(row=1, column=0, sticky="ew", pady=(4,8))
        ttk.Label(body, text="Baud rate (8N1)").grid(row=2, column=0, sticky="w")
        baud_var = tk.StringVar(value=str(args.baud))
        ttk.Combobox(body, textvariable=baud_var, values=BAUD_RATES, state="readonly").grid(row=3,column=0,sticky="ew",pady=(4,8))
        if devices:
            ttk.Label(body, text="\n".join(f"{p.device}: {p.description}" for p in devices), wraplength=360).grid(row=4,column=0,sticky="w")
        choices = ttk.Frame(body)
        choices.grid(row=5,column=0,sticky="e",pady=(8,0))

        def connect_selected():
            nonlocal serial_port, sender, scanner, decoder
            port = port_var.get().strip()
            if not port:
                messagebox.showerror("Connect", "Enter or select a serial port.", parent=dialog)
                return
            try:
                baud = int(baud_var.get())
                opened = open_serial(port, baud)
            except Exception as exc:
                messagebox.showerror("Connect", str(exc), parent=dialog)
                return
            args.port, args.baud = port, baud
            serial_port = opened
            decoder, scanner = Decoder(), ReplyScanner()
            sender = Sender(serial_port.write, args.file_block) if baud == 115200 else None
            now = time.monotonic()
            state.update(frame=None, index=0, bytes=0, frame_started=None, last_ms=None,
                         last_sync=now, sync_count=0, sync_error="", last_data=now, last_serial_rx=now,
                         demo=None, connection_error="", dismissed=False, last_poll=None, paint_key=None,
                         render_kind=None, raster_batch=None, raster_drawn=None, raster_key=None, paint_dirty=False)
            canvas.delete("all")
            state["image"] = None
            state["raster_bg"] = None
            profile.reset()
            dialog.destroy()
            update_controls()
            update_status()

        ttk.Button(choices,text="Cancel",command=dialog.destroy).pack(side="left",padx=4)
        ttk.Button(choices,text="Connect",command=connect_selected).pack(side="left")
        dialog.bind("<Return>",lambda _:connect_selected())
        dialog.bind("<Escape>",lambda _:dialog.destroy())
        dialog.grab_set()
        port_box.focus_set()
        root.wait_window(dialog)

    def start_demo(mode):
        if serial_port is not None:
            messagebox.showinfo("Display test", "Disconnect the serial port first.", parent=root)
            return
        state.update(demo=mode, index=0, connection_error="", dismissed=True, last_poll=None, demo_next=0)
        profile.reset()
        update_controls()
        update_status()

    diag = {"window": None, "text": None, "report": None}
    def diagnostics_report():
        f = state["frame"]
        full = "Waiting for a complete full text frame"
        if decoder.last_full_ms is not None:
            ms = decoder.last_full_ms
            rate = f" • approx. {decoder.last_full_size*1000/ms:,.0f} B/s" if ms else " • one read (below polling resolution)"
            full = f"Last full text #{decoder.full_frames}: {decoder.last_full_size:,} B in ~{ms:,} ms"+rate
        gfx = "Waiting for graphics base"
        if decoder.graphics_started is not None:
            gfx = (f"Base #{decoder.graphics_bases} → last patch ~{decoder.graphics_last_patch_ms or 0:,} ms • "
                   f"{decoder.graphics_base_bytes:,} B • RLE {decoder.graphics_base_rle}")
        pending = "Awaiting baseline" if decoder.base is None else "Baseline available"
        if decoder.buffer[:4] == MAGIC and len(decoder.buffer) >= HEADER.size:
            length = HEADER.unpack_from(decoder.buffer)[5] + HEADER.size
            pending = f"Full RX {len(decoder.buffer):,}/{length:,} B"
        lines = [f"LXView Python {VERSION}", status.get(),
                 f"Canvas: {canvas.winfo_width()} × {canvas.winfo_height()} px • {'Stretch' if state['stretch'] else 'Fit'} • {'Color' if state['color'] else 'LCD'}",
                 f"Graphics renderer: {'legacy full image' if args.legacy_graphics else 'persistent dirty regions'}",
                 state["graphics_error"],
                 f"Text font: {FONT_LABELS[state['font_choice']]} • {'persistent dirty regions (8×8 bitmap)' if state['font_choice'] != 'smooth' else 'persistent smooth canvas cells'}",
                 state["text_error"],
                 f"Port: {args.port or 'none'} • {args.baud:,} baud 8N1 • {'connected' if serial_port is not None else 'disconnected'}",
                 f"Screen: CGA {f.mode if f else '—'} • {pending}", "", "Screen reception",
                 f"RX {state['bytes']:,} B • decoder buffer {len(decoder.buffer):,} B • last packet {decoder.last_packet_size:,} B",
                 f"Full {decoder.full_frames} • graphics bases {decoder.graphics_bases} • deltas {decoder.delta_frames} • scroll {decoder.scroll_frames}",
                 f"Graphics deltas {decoder.graphics_deltas} • RLE {decoder.compressed_frames} • compressed span {decoder.compressed_span:,} B • wire {decoder.compressed_wire_bytes:,} B",
                 full, gfx, f"Last packet RX ~{state['last_ms']} ms" if state['last_ms'] is not None else "Last packet RX: waiting", "", "Errors and recovery",
                 f"Bad headers {decoder.bad_headers} • checksums {decoder.bad_checksums} • sequences {decoder.bad_sequences}",
                 f"Auto-sync {'on' if state['auto_sync'] else 'off'} • requests {state['sync_count']}{state['sync_error']}",
                 state["connection_error"], "", "File transfer",
                 (sender.message or "Run LXRECV on HP to enable file transfer") if sender else "Requires a 115200-baud serial connection",
                 sender.diagnostic_summary(time.monotonic()) if sender else "", "", profile.report()]
        return "\n".join(lines)

    def show_diagnostics():
        if diag["window"] is not None:
            diag["window"].lift()
            return
        window = tk.Toplevel(root)
        window.title("LXView — Diagnostics")
        window.geometry("760x480")
        window.configure(bg=PANEL)
        window.rowconfigure(0,weight=1)
        window.columnconfigure(0,weight=1)
        text = tk.Text(window, wrap="word", bg=BG, fg=TEXT, padx=10,pady=8, font="TkFixedFont", state="disabled")
        text.grid(row=0,column=0,sticky="nsew",padx=(8,0),pady=(8,0))
        scroll = ttk.Scrollbar(window,command=text.yview)
        scroll.grid(row=0,column=1,sticky="ns",pady=(8,0))
        text.configure(yscrollcommand=scroll.set)
        actions = tk.Frame(window,bg=PANEL)
        actions.grid(row=1,column=0,columnspan=2,sticky="ew",padx=8,pady=6)
        diag.update(window=window,text=text,report=None)

        def close_diag():
            diag.update(window=None,text=None,report=None)
            window.destroy()

        def refresh_diag():
            if diag["window"] is not window:
                return
            report = diagnostics_report()
            if report != diag["report"]:
                start = text.yview()[0]
                text.configure(state="normal")
                text.delete("1.0","end")
                text.insert("1.0",report)
                text.configure(state="disabled")
                text.yview_moveto(start)
                diag["report"] = report
            window.after(750,refresh_diag)

        def copy_diag():
            root.clipboard_clear()
            root.clipboard_append(diagnostics_report())

        button(actions,"Copy",copy_diag)
        if args.profile:
            button(actions,"Reset profile",profile.reset)
        button(actions,"Close",close_diag)
        window.protocol("WM_DELETE_WINDOW",close_diag)
        refresh_diag()

    def show_about():
        window = tk.Toplevel(root)
        window.title(f"About LXView {VERSION}")
        window.configure(bg=PANEL)
        window.transient(root)
        frame = tk.Frame(window,bg=PANEL,padx=22,pady=18)
        frame.pack(fill="both",expand=True)
        tk.Label(frame,text=f"LXView {VERSION}",fg=ACCENT,bg=PANEL,font=("TkDefaultFont",18,"bold")).pack(anchor="w")
        message = ("LXView mirrors the HP 200LX screen on your computer via a USB–RS232 adapter. "
                   "Start LXTSR on the HP and connect LXView. For file transfers, run LXRECV on the HP.\n\n"
                   "This app is free to use, but if you find it useful, consider a donation.")
        tk.Label(frame,text=message,fg=TEXT,bg=PANEL,justify="left",wraplength=430).pack(anchor="w",pady=12)
        for label,url in (("Contact: msawistowski@outlook.com","mailto:msawistowski@outlook.com"),
                          ("https://ko-fi.com/mareksaw","https://ko-fi.com/mareksaw")):
            def open_link(uri=url):
                try:
                    if webbrowser.open(uri):
                        return
                except Exception:
                    pass
                messagebox.showinfo("LXView", "No application opened the link. Copy it manually:\n"+uri,parent=window)
            ttk.Button(frame,text=label,command=open_link,style="LX.TButton").pack(anchor="w",pady=(0,6))
        ttk.Button(frame,text="OK",command=window.destroy,style="LX.TButton").pack(anchor="e",pady=(10,0))
        window.bind("<Escape>",lambda _:window.destroy())

    def update_status():
        f = state["frame"]
        if state["connection_error"]:
            text = state["connection_error"]
        elif state["demo"] is not None:
            text = {3:"Text",4:"320×200 graphics",6:"640×200 graphics",7:"CP437 font chart"}[state["demo"]]+" display test • no serial connection"
        elif serial_port is None:
            text = "Disconnected • Connect the USB–RS232 adapter"
        elif sender and sender.paused:
            text = "File transfer • screen mirroring paused"
        else:
            text = f"{args.baud:,} 8N1 • " + (f"CGA {f.mode} • " if f else "") + f"{args.port} • buffer {len(decoder.buffer):,} B"
            if decoder.base is None:
                text += " • awaiting screen"
            text += state["sync_error"]
        set_value(status,text)

    def update_controls():
        connect_btn.configure(text="Disconnect" if serial_port is not None else "Connect")
        color_btn.configure(text="Color" if state["color"] else "LCD")
        fit_btn.configure(text="Stretch" if state["stretch"] else "Fit")
        transfer_ui[0] = None
        refresh_transfer()

    def request_sync(_=None):
        if serial_port is None or (sender is not None and sender.paused):
            return
        state["last_sync"] = time.monotonic()
        try:
            if serial_port.write(b"\xf5") == 1:
                state["sync_count"] += 1
                state["sync_error"] = ""
            else:
                state["sync_error"] = " • sync write incomplete"
        except Exception:
            state["sync_error"] = " • sync write failed; use LXTSR /SYNC"
        update_status()

    def toggle_palette(_=None):
        state["color"] = not state["color"]
        state["paint_key"] = None
        update_controls()
        paint()

    def toggle_stretch(_=None):
        state["stretch"] = not state["stretch"]
        update_controls()
        if state["frame"] is not None and state["frame"].mode in (4,5,6):
            paint()

    def select_font(style):
        if style != state["font_choice"]:
            state["font_choice"]=style
            state["text_error"]=""
            font_choice.set(style)
            if state["frame"] is not None and state["frame"].mode in (2,3):
                paint()

    def show_options():
        menu = tk.Menu(root,tearoff=False)
        def toggle_sync():
            state["auto_sync"] = not state["auto_sync"]
        menu.add_command(label=("Disable" if state["auto_sync"] else "Enable")+" automatic sync",command=toggle_sync)
        fonts=tk.Menu(menu,tearoff=False)
        for key,label in FONT_LABELS.items():
            fonts.add_radiobutton(label=label,variable=font_choice,value=key,command=lambda k=key:select_font(k))
        menu.add_cascade(label="Text font",menu=fonts)
        menu.add_separator()
        for label,mode in (("Text display test",3),("640×200 graphics test",6),("320×200 graphics test",4),("CP437 font chart",7)):
            menu.add_command(label=label,command=lambda m=mode:start_demo(m))
        try:
            menu.tk_popup(more_btn.winfo_rootx(),more_btn.winfo_rooty()+more_btn.winfo_height())
        finally:
            menu.grab_release()

    connect_btn = button(toolbar,"Disconnect",connect_or_disconnect)
    sync_btn = button(toolbar,"Sync",request_sync)
    color_btn = button(toolbar,"Color",toggle_palette)
    fit_btn = button(toolbar,"Stretch",toggle_stretch)
    diag_btn = button(toolbar,"Diag",show_diagnostics)
    full_btn = button(toolbar,"Fullscreen",lambda:set_fullscreen(True))
    about_btn = button(toolbar,"About",show_about)
    more_btn = button(toolbar,"⋮",show_options)
    root.bind("<F2>",toggle_palette)
    root.bind("<F3>",toggle_stretch)
    root.bind("<F5>",request_sync)
    root.bind("<F11>",lambda _:set_fullscreen(not state["fullscreen"]))
    root.bind("<Escape>",lambda _:set_fullscreen(False) if state["fullscreen"] else None)
    canvas.bind("<Double-Button-1>",lambda _:set_fullscreen(False) if state["fullscreen"] else None)
    root.bind("<Configure>",lambda e: stats_label.configure(wraplength=max(200,e.width-20)) if e.widget is root else None)

    def paint_text(frame, width, height):
        """Keep the 4000 text items even across resize; update only changed cells."""
        color = state["color"]
        cw,ch = width/80,height/25
        size = -max(4,int(min(ch*.85,cw*1.65)))
        old_size = state.get("text_size")
        old_color = state.get("text_color")
        bg = CGA[0] if color else COLORS[0]
        if state.get("render_kind") != "text":
            with profile.measure("Text canvas create"):
                canvas.delete("all")
                state["image"] = None
                state["raster_drawn"] = None
                state["raster_key"] = None
                canvas.configure(bg=bg)
                f = font.Font(family="Courier",size=size)
                state["font"] = f
                cells = []
                # Create with final attributes immediately, rather than issuing
                # another two thousand pairs of itemconfigure commands.
                for y in range(25):
                    for x in range(80):
                        i=(y*80+x)*2
                        c,a=frame.data[i:i+2]
                        fg,background=attribute_colors(a,color,args.bright_bg)
                        rect=canvas.create_rectangle(x*cw,y*ch,(x+1)*cw,(y+1)*ch,outline="",fill=background)
                        glyph=canvas.create_text((x+.5)*cw,(y+.5)*ch,text=character(c) if c not in (0,32) else "",font=f,fill=fg)
                        cells.append((rect,glyph))
                state["cells"]=cells
                state["cursor"]=canvas.create_rectangle(0,0,0,0,fill=COLORS[3],outline="")
                state["render_kind"]="text"
                state["drawn"]=frame.data
                state["cursor_signature"]=None
        else:
            if old_size != (width,height):
                with profile.measure("Text canvas resize"):
                    canvas.scale("all",0,0,width/old_size[0],height/old_size[1])
                    state["font"].configure(size=size)
                    state["cursor_signature"]=None
            if old_color != color:
                canvas.configure(bg=bg)
                state["drawn"]=b""
                state["cursor_signature"]=None
        state["text_size"]=(width,height)
        state["text_color"]=color
        old=state["drawn"]
        if old != frame.data:
            with profile.measure("Text cell updates"):
                for y in range(25):
                    off=y*160
                    row=frame.data[off:off+160]
                    old_row=old[off:off+160]
                    if row == old_row:
                        continue
                    for x in range(80):
                        i=x*2
                        pair=row[i:i+2]
                        old_pair=old_row[i:i+2]
                        if pair==old_pair:
                            continue
                        rect,glyph=state["cells"][y*80+x]
                        c,a=pair
                        text=character(c) if c not in (0,32) else ""
                        if len(old_pair)!=2 or old_pair[1]!=a:
                            fg,background=attribute_colors(a,color,args.bright_bg)
                            canvas.itemconfigure(rect,fill=background)
                            canvas.itemconfigure(glyph,text=text,fill=fg)
                        else:
                            canvas.itemconfigure(glyph,text=text)
            state["drawn"]=frame.data
        cursor=state["cursor"]
        if frame.row<25 and frame.col<80:
            attr=frame.data[(frame.row*80+frame.col)*2+1]
            foreground,background=attribute_colors(attr,color,args.bright_bg)
            fill=foreground if foreground!=background else (CGA[15] if color else COLORS[3])
            signature=(frame.row,frame.col,fill)
            if signature!=state.get("cursor_signature"):
                x,y=frame.col*cw,frame.row*ch
                canvas.coords(cursor,x,y+ch*.89,x+cw,y+ch)
                canvas.itemconfigure(cursor,state="normal",fill=fill)
                state["cursor_signature"]=signature
        elif state.get("cursor_signature") != ("hidden",):
            canvas.itemconfigure(cursor,state="hidden")
            state["cursor_signature"]=("hidden",)

    def paint_legacy(frame,width,height):
        key = ("graphics", width, height, state["color"], state["stretch"])
        if state.get("paint_key") != key or state.get("render_kind")!="legacy":
            canvas.delete("all")
            canvas.configure(bg="#111916" if state["color"] else COLORS[0])
            state["graphics_item"] = canvas.create_image(width//2,height//2)
            state["paint_key"] = key
            state["render_kind"]="legacy"
        with profile.measure("CGA RGB conversion"):
            raw=graphics(frame, state["color"])
        stretch = state["stretch"]
        # Keep the original horizontal size. In stretched mode, expand
        # only the vertical dimension to the available canvas height.
        # Build the resized rows directly, avoiding a huge intermediate
        # Tk zoom image; no interpolation and no extra dependencies.
        image_height = height if stretch else 200
        if stretch:
            with profile.measure("Vertical stretch"):
                raw = stretch_graphics_rows(raw, image_height)
        with profile.measure("Tk PhotoImage creation"):
            ppm = f"P6\n640 {image_height}\n255\n".encode("ascii") + raw
            photo = tk.PhotoImage(data=ppm, format="PPM")
        with profile.measure("Tk zoom/subsample"):
            zoom, div = graphics_scale(width, height)
            if zoom > 1:
                photo = photo.zoom(zoom, 1 if stretch else zoom)
            if div > 1:
                photo = photo.subsample(div, 1 if stretch else div)
        state["image"]=photo
        with profile.measure("Tk canvas image update"):
            canvas.itemconfigure(state["graphics_item"],image=photo)

    def raster_key(frame,width,height):
        return (frame.mode,graphics_palette(frame,state["color"]),width,height,state["stretch"])

    def prepare_graphics(frame,width,height,key):
        started=time.perf_counter()
        changed_key=state.get("raster_key")!=key
        if changed_key:
            with profile.measure("Raster layout"):
                plan=ScaledRaster(*key)
            state["raster_plan"]=plan
            state["raster_drawn"]=None
            state["raster_key"]=key
        else:
            plan=state["raster_plan"]
        geometry=(plan.width,plan.height)
        center=(width//2,height//2)
        if state.get("render_kind")!="raster" or state.get("raster_geometry")!=geometry:
            with profile.measure("Tk photo allocate/attach"):
                canvas.delete("all")
                state["image"]=None
                photo=tk.PhotoImage(width=plan.width,height=plan.height)
                state["image"]=photo
                state["graphics_item"]=canvas.create_image(*center,image=photo)
                state["raster_geometry"]=geometry
                state["raster_center"]=center
                state["raster_drawn"]=None
                state["render_kind"]="raster"
            profile.increment("PhotoImages allocated")
        elif state.get("raster_center")!=center:
            with profile.measure("Tk image reposition"):
                canvas.coords(state["graphics_item"],*center)
            state["raster_center"]=center
        bg="#111916" if state["color"] else COLORS[0]
        if state.get("raster_bg")!=bg or changed_key:
            canvas.configure(bg=bg)
            state["raster_bg"]=bg
        with profile.measure("Dirty region planning"):
            regions=plan.dirty_regions(state["raster_drawn"],frame.data)
        if not regions:
            state["raster_drawn"]=frame.data
            profile.increment("Unchanged graphics frames")
            profile.record("Graphics no-op",time.perf_counter()-started)
            return None
        profile.increment("Graphics batches started")
        batch=RasterBatch(key,frame,plan,regions,started,profile.epoch)
        batch.work_seconds=time.perf_counter()-started
        return batch

    def text_raster_key(frame,width,height):
        return ("bitmap text",frame.mode,state["font_choice"],state["color"],args.bright_bg,width,height)

    def update_bitmap_cursor(frame,plan):
        with profile.measure("Bitmap text cursor"):
            bounds=plan.cursor_bounds(frame.row,frame.col)
            if bounds is None:
                signature=("hidden",)
                if state.get("bitmap_cursor_signature")!=signature:
                    canvas.itemconfigure(state["bitmap_cursor"],state="hidden")
            else:
                attr=frame.data[(frame.row*80+frame.col)*2+1]
                foreground,background=attribute_colors(attr,state["color"],args.bright_bg)
                fill=foreground if foreground!=background else (CGA[15] if state["color"] else COLORS[3])
                signature=(*bounds,fill)
                if state.get("bitmap_cursor_signature")!=signature:
                    canvas.coords(state["bitmap_cursor"],*bounds)
                    canvas.itemconfigure(state["bitmap_cursor"],state="normal",fill=fill)
            state["bitmap_cursor_signature"]=signature

    def prepare_bitmap_text(frame,width,height,key):
        started=time.perf_counter()
        changed_key=state.get("raster_key")!=key
        if changed_key:
            with profile.measure("Bitmap text layout"):
                plan=BitmapTextRaster(state["font_choice"],state["color"],args.bright_bg,width,height)
            state["raster_plan"]=plan
            state["raster_drawn"]=None
            state["raster_key"]=key
        else:
            plan=state["raster_plan"]
        geometry=(width,height)
        if state.get("render_kind")!="bitmap text" or state.get("raster_geometry")!=geometry:
            with profile.measure("Bitmap text image allocate"):
                canvas.delete("all")
                state["image"]=None
                photo=tk.PhotoImage(width=width,height=height)
                state["image"]=photo
                state["graphics_item"]=canvas.create_image(0,0,anchor="nw",image=photo)
                state["bitmap_cursor"]=canvas.create_rectangle(0,0,0,0,fill=COLORS[3],outline="",state="hidden")
                state["bitmap_cursor_signature"]=None
                state["raster_geometry"]=geometry
                state["raster_drawn"]=None
                state["render_kind"]="bitmap text"
            profile.increment("PhotoImages allocated")
            profile.increment("Bitmap text images allocated")
        if changed_key:
            canvas.configure(bg=CGA[0] if state["color"] else COLORS[0])
        full=state["raster_drawn"] is None
        with profile.measure("Bitmap text dirty planning"):
            regions,changed=plan.dirty_regions(state["raster_drawn"],frame.data)
        profile.increment("Bitmap text dirty cells",changed)
        if full:
            profile.increment("Bitmap text full refreshes")
        if not regions:
            state["raster_drawn"]=frame.data
            update_bitmap_cursor(frame,plan)
            elapsed=time.perf_counter()-started
            profile.record("Paint total",elapsed)
            profile.record("Bitmap text paint total",elapsed)
            profile.increment("Bitmap text cursor/unchanged draws")
            profile.increment("Paints completed")
            return None
        profile.increment("Bitmap text batches started")
        batch=RasterBatch(key,frame,plan,regions,started,profile.epoch)
        batch.work_seconds=time.perf_counter()-started
        return batch

    def cancel_raster_batch():
        batch=state.get("raster_batch")
        if batch is not None:
            state["raster_batch"]=None
            # The persistent image may contain a partially uploaded frame.
            # Never compare future changes against an inaccurate baseline.
            state["raster_drawn"]=None
            profile.increment("Bitmap text batches interrupted" if batch.frame.mode in (2,3) else "Graphics batches interrupted")

    def bitmap_text_fallback(exc):
        state["text_error"]=f"Bitmap text PPM upload failed; using Smooth: {exc}"
        state["font_choice"]="smooth"
        font_choice.set("smooth")
        cancel_raster_batch()
        # If Tk failed during allocation, its previous items may be gone.
        state["render_kind"]=None
        state["raster_drawn"]=None
        state["raster_key"]=None
        state["paint_dirty"]=True
        schedule_paint()

    def schedule_paint(delay=1):
        if state.get("paint_job") is None:
            state["paint_job"]=root.after(delay,run_paint)

    def paint():
        if state["frame"] is not None:
            profile.increment("Paint requests")
            if state.get("paint_dirty"):
                profile.increment("Paint requests coalesced")
            state["paint_dirty"]=True
            schedule_paint()

    def run_paint():
        state["paint_job"]=None
        frame=state["frame"]
        if frame is None or (sender is not None and sender.paused):
            cancel_raster_batch()
            state["paint_dirty"]=False
            return
        if state.get("resize_job") is not None:
            schedule_paint(15)
            return
        width,height=max(1,canvas.winfo_width()),max(1,canvas.winfo_height())
        text_mode=frame.mode in (2,3)
        bitmap_text=text_mode and state["font_choice"]!="smooth"
        if (text_mode and not bitmap_text) or (not text_mode and args.legacy_graphics):
            cancel_raster_batch()
            if not state["paint_dirty"]:
                return
            state["paint_dirty"]=False
            if text_mode:
                with profile.measure("Paint total"),profile.measure("Text canvas"):
                    paint_text(frame,width,height)
            else:
                with profile.measure("Paint total"),profile.measure("Graphics paint total"):
                    paint_legacy(frame,width,height)
            profile.increment("Paints completed")
            return

        key=text_raster_key(frame,width,height) if bitmap_text else raster_key(frame,width,height)
        batch=state.get("raster_batch")
        if batch is not None and batch.key!=key:
            cancel_raster_batch()
            batch=None
            state["paint_dirty"]=True
        if batch is None:
            if not state["paint_dirty"]:
                return
            state["paint_dirty"]=False
            if bitmap_text:
                try:
                    batch=prepare_bitmap_text(frame,width,height,key)
                except tk.TclError as exc:
                    bitmap_text_fallback(exc)
                    return
            else:
                batch=prepare_graphics(frame,width,height,key)
            state["raster_batch"]=batch
            if batch is None:
                return

        # One bounded upload per callback: allow serial reads and other
        # events between patches. Keep the immutable batch snapshot until
        # complete; newer updates are coalesced into the next batch.
        start=time.perf_counter()
        rect=batch.regions[batch.next_region]
        with profile.measure("Bitmap text patch RGB" if bitmap_text else "CGA scaled patch RGB"):
            ppm=batch.plan.ppm(batch.frame.data,rect)
        x,y,_,_=batch.plan.bounds(rect)
        try:
            with profile.measure("Bitmap text patch upload" if bitmap_text else "Tk photo patch upload"):
                put_photo_patch(state["image"],ppm,x,y)
        except tk.TclError as exc:
            if bitmap_text:
                bitmap_text_fallback(exc)
            else:
                # The graphics fallback is unchanged from v0.5.7.
                state["graphics_error"]=f"Optimized PPM upload failed; using legacy renderer: {exc}"
                args.legacy_graphics=True
                cancel_raster_batch()
                state["paint_dirty"]=True
                schedule_paint()
            return
        batch.next_region+=1
        profile.increment("Bitmap text patch uploads" if bitmap_text else "Graphics patch uploads")
        profile.increment("Bitmap text pixels uploaded" if bitmap_text else "Graphics pixels uploaded",batch.plan.area(rect))
        complete=batch.next_region==len(batch.regions)
        if complete and bitmap_text:
            update_bitmap_cursor(batch.frame,batch.plan)
        batch.work_seconds+=time.perf_counter()-start
        if complete:
            state["raster_drawn"]=batch.frame.data
            state["raster_batch"]=None
            if batch.profile_epoch==profile.epoch:
                profile.record("Paint total",batch.work_seconds)
                profile.record("Bitmap text paint total" if bitmap_text else "Graphics paint total",batch.work_seconds)
                profile.record("Bitmap text batch elapsed" if bitmap_text else "Graphics batch elapsed",time.perf_counter()-batch.started)
                profile.increment("Paints completed")
        if state["raster_batch"] is not None or state["paint_dirty"]:
            schedule_paint()

    # Resize events are coalesced, so a window manager drag cannot force a redraw per pixel.
    def resize(_=None):
        pending = state.get("resize_job")
        if pending is not None:
            root.after_cancel(pending)
        def redraw():
            state["resize_job"] = None
            paint()
        state["resize_job"] = root.after(60,redraw)
    canvas.bind("<Configure>",resize)

    def receive():
        nonlocal serial_port
        if state["demo"] is not None:
            mode = state["demo"]
            now = time.monotonic()
            if now >= state.get("demo_next",0):
                state["index"] += 1
                state["frame"] = (demo_frame(state["index"]) if mode == 3 else font_demo_frame() if mode == 7
                                  else graphics_demo_frame(mode,state["index"]))
                paint()
                update_status()
                state["demo_next"] = now+(1 if mode in (3,7) else .1)
            root.after(100,receive)
            return
        if serial_port is None:
            root.after(100,receive)
            return
        poll = time.perf_counter()
        if state["last_poll"] is not None:
            profile.record("Receive polling gap",poll-state["last_poll"])
        state["last_poll"] = poll
        try:
            with profile.measure("Serial read"):
                data = serial_port.read(max(1, min(serial_port.in_waiting, 32768)))
        except Exception as exc:
            state["connection_error"] = f"Serial connection failed: {exc}"
            if sender and sender.paused:
                sender.mirror_resumed(time.monotonic())
                sender.message = "Serial link lost. Press ESC on HP and check destination."
            try:
                serial_port.close()
            except Exception:
                pass
            serial_port = None
            update_controls()
            update_status()
            root.after(100,receive)
            return
        now = time.monotonic()
        if data:
            state["last_serial_rx"] = now
        with profile.measure("Reply scanner"):
            if sender:
                events = scanner.feed(data)
                if (not data and not sender.paused and scanner.buf
                        and now-state.get("last_serial_rx",now) > 0.2):
                    events.append(bytes(scanner.buf))
                    scanner.buf.clear()
            else:
                events = [data] if data else []
        for event in events:
            if isinstance(event,Reply):
                was_paused = sender.paused
                sender.on_reply(event,now)
                if sender.paused and not was_paused:
                    decoder.buffer.clear()
                    decoder.base = None
                    decoder._full_started = None
                    state["frame_started"] = None
                    cancel_raster_batch()
                    state["paint_dirty"] = False
                continue
            if not event:
                continue
            state["bytes"] += len(event)
            state["last_data"] = now
            if state["frame_started"] is None:
                state["frame_started"] = now
            with profile.measure("Screen packet decode"):
                frames = decoder.feed(event,now=now)
            if frames:
                if sender and sender.paused and decoder.base is not None:
                    sender.mirror_resumed(time.monotonic())
                state["frame"] = frames[-1]
                state["index"] += len(frames)
                state["last_ms"] = round((now-state["frame_started"])*1000)
                state["frame_started"] = now if len(decoder.buffer)>3 else None
                paint()
            elif len(decoder.buffer)<=3:
                state["frame_started"] = None
        if sender:
            sender.tick(now)
            refresh_transfer()
            if sender.paused:
                update_status()
                root.after(15,receive)
                return
        full_in_progress = (decoder.buffer[:4] == MAGIC and now-state["last_data"] < 2)
        if (state["auto_sync"] and (decoder.base is None or decoder.buffer[:4] == MAGIC)
                and not full_in_progress and now-state["last_sync"] >= 5):
            request_sync()
        update_status()
        root.after(30,receive)

    def print_profile():
        if sys.stdout is not None:
            try:
                print(f"\nLXView {VERSION} • canvas {canvas.winfo_width()}×{canvas.winfo_height()} • "
                      f"{'stretch' if state['stretch'] else 'fit'} • {'legacy' if args.legacy_graphics else 'dirty regions'} • font {FONT_LABELS[state['font_choice']]}\n{profile.report()}",flush=True)
            except OSError:
                pass

    def periodic_profile():
        print_profile()
        root.after(5000,periodic_profile)

    def close():
        if sender and sender.paused:
            if not messagebox.askyesno("Close LXView","Cancel the active transfer and close? The HP may need ESC.",parent=root):
                return
            sender.cancel(time.monotonic())
            sender.mirror_resumed(time.monotonic())
        if serial_port is not None:
            serial_port.close()
        if args.profile:
            print_profile()
        root.destroy()

    update_controls()
    update_status()
    root.protocol("WM_DELETE_WINDOW",close)
    root.after(100,receive)
    if args.profile:
        root.after(5000,periodic_profile)
    root.mainloop()


if __name__ == "__main__":
    main()
