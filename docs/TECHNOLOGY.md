# How LXView works

```text
HP 200LX / DOS                        Viewer (PC, Pi, or Android)
+-------------------+                 +----------------------------+
| Text / CGA memory |                 | Serial decoder + baseline  |
| LXTSR             | -- screen ----> | Text / graphics renderer   |
| LXRECV            | <---- file ---- | File sender                |
|                   | <---- sync ---- | Sync / diagnostics         |
+-------------------+                 +----------------------------+
                COM1: 115200 baud, 8N1, wired RS-232
```

The resident transmitter watches supported DOS text and CGA graphics memory and sends initial baselines and subsequent changed data via COM1. Text scrolling may be represented as copy operations; graphics spans can use run-length encoding. Checksums and packet sequencing help detect corruption or loss and request a replacement baseline. The viewer can coalesce intermediate display frames while continuing to decode received changes.

The desktop graphics renderer keeps a persistent Tk image and uploads only changed regions, split into bounded patches so serial reception can continue between uploads. The bitmap text styles use the same technique. The Smooth font uses Tk canvas cells. The Android renderer caches changed ten-cell text strips; graphics use an Android bitmap with hardware scaling where supported.

When LXRECV operates, mirroring pauses and the same serial connection carries the file-transfer handshake, data and acknowledgements. At completion, the receiver verifies the transferred data and resumes mirroring. It is a local wired protocol, not a network or cloud service.

The practical limits include the speed of the 200LX, the timer interrupt service budget, the serial wire, host rendering, and compatibility with other DOS applications. 115200 baud with one start and one stop bit corresponds to a theoretical wire ceiling of 11,520 data bytes per second before framing, scanning, acknowledgement and scheduling overhead. The default transmitter budget is below that ceiling. Actual effective update speed depends on screen contents and compression.

This is a user-facing description. The DOS assembly and Android implementation source, internal tests and signing material are not included with Beta 1.
