# Troubleshooting and known issues

## No image or serial port unavailable

- Confirm the HP cable is appropriate for RS-232 and the adapter is detected.
- Close serial terminals and ensure another LXView instance is not using the same port.
- On Linux, list ports with `python3 lxview.py --list`; on Windows use `LXView-console.exe --list` or Device Manager.
- On Android, reconnect USB OTG, grant USB-device permission and tap Connect.
- Confirm 115200 baud, 8N1 and no hardware/software flow control on the receiver.
- Verify `LXTSR /STATUS` on the HP: active, correct version. Click Sync or use `LXTSR /SYNC`. Ordinary static displays may otherwise produce little traffic.

## Mirroring freezes in a game or non-DOS screen

The beta supports 80×25 text modes 2/3 and ordinary CGA graphics modes 4/5/6. Native HP System Manager and arbitrary display modes are not guaranteed. Some DOS software changes timer vectors. Return to the DOS prompt; try Sync. The default INT 1Ch hook is safest. Optional INT 08h mode is experimental: see [DOS commands](USAGE.md).

## HP becomes sluggish or clock timing is disturbed

Save work, lower TX budget (e.g. `LXTSR /TX224` or `/TX112`) or turn mirroring off (`LXTSR /OFF`). Higher transmit budgets can spend more time in interrupt service. Avoid untested settings in AUTOEXEC.BAT. Use a normal DOS reboot when appropriate; do not use a memory-clearing reset.

## Raspberry Pi text artifacts / Wayland

With older v0.5.6 and v0.5.7 viewers, occasional dots/remnants appeared on one Raspberry Pi Zero 2 W under Wayland with Tk 8.6.13, especially maximized or after CLS. Fullscreen toggling cleared the artifacts when serial resynchronization did not.

In v0.5.8 the author tested Classic DOS and Classic DOS Bold bitmap fonts and reported no observed artifacts plus considerably improved performance. Use one of these bitmap fonts first. Smooth is retained and may show the original symptoms.

If the problem persists, try a normal windowed view and compare the other fonts. An X11 desktop session is a possible compatibility test on Raspberry Pi OS, not a confirmed universal fix. Save work before changing desktop settings/rebooting. See the [Raspberry Pi configuration guide](https://www.raspberrypi.com/documentation/computers/configuration.html).

## Signed Android APK does not replace an older version

A debug APK uses a different signing certificate from the official release. Uninstall the debug app first if needed (its saved preferences will be lost), then install the release. Android's outside-store installation and developer verification policies may differ by device, OS and region. Never share a private signing key.

## Collecting a useful bug report

Include platform and model, OS/Tk/Android versions, USB adapter, LXTSR/LXView version, baud, TX/timer settings, DOS application/mode, steps to reproduce, and Diag output. Remove personal/sensitive screen content before sharing.

Packet counters distinguish full/graphics baselines, delta/scroll packets, CRC/checksum/header errors, sequence issues and auto-sync requests. An out-of-sequence update may lead to subsequent rejected deltas while waiting for a replacement baseline; rejected counts aren't direct counts of lost serial bytes.

For performance comparisons, enable `--profile` on desktop or Start profile in Android Diag. Reset/start after selecting a stable viewport and font. Use identical workload, window size and settings; close Diag for measurement, then open and copy/stop the report. Compare normal and fullscreen separately. Timings are synchronous calls, not full compositor/presentation times, and nested stage durations should not be added.

Beta results are hardware-specific. Please test with noncritical data and save work. The project is not a remote-control or backup solution.
