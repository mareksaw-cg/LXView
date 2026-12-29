# LXView for the HP 200LX

**Mirror your HP 200LX DOS screen on a modern computer or Android tablet, and send files back to the palmtop over its serial port.**

LXView combines a small DOS resident screen transmitter with desktop and Android viewers. It is designed to work with the real HP 200LX, not an emulator, using a standard wired RS-232 connection.

[Download Beta 1](https://github.com/mareksaw-cg/LXView/releases/tag/beta-1) · [Getting started](docs/INSTALLATION.md) · [Troubleshooting](docs/TROUBLESHOOTING.md) · [What's new](CHANGELOG.md)

## Features

- Live 80×25 DOS text and supported CGA graphics mirroring (320×200 and 640×200).
- Incremental screen updates, optimized scrolling, compressed graphics patches and automatic resynchronization.
- USB–RS-232 connection at 115,200 baud, 8N1.
- Fullscreen, logical CGA colors or LCD-like shades, Fit/Stretch and three text font choices.
- Send one file at a time from the viewer to the HP 200LX, with progress and integrity checks.
- Offline display tests, diagnostics and optional performance profiling.
- Standalone Windows x64 applications, native Android application, and Python viewer for Linux/Raspberry Pi.

![Classic DOS regular and bold bitmap font comparison](images/font-comparison.png)

*Original LXView bitmap font comparison, rendered from sample characters. Illustrative preview, not a live directory listing.*

## Downloads — Beta 1

Download the ZIP for the HP **and** the viewer for your computer or tablet from the [release page](https://github.com/mareksaw-cg/LXView/releases/tag/beta-1).

| Platform | Version | Download |
| --- | --- | --- |
| HP 200LX / DOS | LXTSR 0.5.4, LXRECV 0.2.3, LXBENCH 0.1 | [LXView-DOS-Beta1.zip](https://github.com/mareksaw-cg/LXView/releases/download/beta-1/LXView-DOS-Beta1.zip) |
| Windows x64 | LXView 0.5.8 | [LXView-Windows-v0.5.8-x64-Beta1.zip](https://github.com/mareksaw-cg/LXView/releases/download/beta-1/LXView-Windows-v0.5.8-x64-Beta1.zip) |
| Android 8.0+ (USB host) | LXView 0.3.6 | [LXView-Android-v0.3.6-Beta1.zip](https://github.com/mareksaw-cg/LXView/releases/download/beta-1/LXView-Android-v0.3.6-Beta1.zip) |
| Linux / Raspberry Pi | LXView Python 0.5.8 | [LXView-Python-v0.5.8-Beta1.zip](https://github.com/mareksaw-cg/LXView/releases/download/beta-1/LXView-Python-v0.5.8-Beta1.zip) |

The Windows ZIP includes a normal portable GUI executable and a console executable. Python is embedded; no separate installation is needed. The Android ZIP contains a signed release APK. The Python ZIP contains the three runtime Python files and instructions.

## Quick start

**1. Requirements**

You will need at least:
a. HP 200LX DOS palmtop (however it may work on other DOS-based devices as well)
b. A device like PC with either Windows or Linux or an Android device
3. USB-to-RS232 adapter (FTDI adapter was tested).

```text
HP 200LX (COM1) -- HP serial cable -- USB-to-RS232 adapter -- PC/Pi
                                                   \-- USB-C OTG -- Android
```

It is recommended to additionally install LXPro (https://www.ledudu.com/HPLX/lxpro.zip) as it enables easy activation of COM1 port.

Connect **one viewer at a time**. Use a genuine RS-232 adapter with the appropriate cable/handshake wiring, not a TTL/GPIO serial adapter. A USB–RS-232 adapter based on FTDI FT232 has been tested.

**2. On the HP**

Copy the DOS utilities to a directory such as `C:\LX`. At an ordinary DOS prompt, outside System Manager:

```dos
SERCTL /W
C:
CD \LX
LXTSR
LXTSR /STATUS
```

If upgrading an older resident LXTSR, first save work, run `LXTSR /OFF`, perform a normal DOS reboot, and then install the new version. **/OFF disables mirroring but does not unload the TSR.**

**3. Start the viewer**

- **Windows:** run `LXView.exe`, click **Connect**, choose the adapter's COM port and **115200** baud.
- **Android:** extract and install the signed APK, connect the adapter through USB OTG, grant USB access and tap **Connect** if needed.
- **Raspberry Pi / Linux:** install Python 3, Tkinter and pySerial, then launch the viewer. For Raspberry Pi OS:

```bash
sudo apt install python3-tk python3-serial
python3 lxview.py --list
python3 lxview.py --port /dev/ttyUSB0 --baud 115200 --color --stretch --font classic
```

Use the correct serial port. The viewer's explicit baud option should be 115200 for LXTSR; no hardware/software flow control.

**4. Send a file**

At the HP's DOS prompt change to the destination directory and run `LXRECV`. When the viewer displays **Send file**, choose the file and confirm its DOS filename. Existing destination files are not intentionally overwritten. See [file transfer](docs/FILE-TRANSFER.md) before sending valuable files.

## Documentation

- [Installation on all platforms](docs/INSTALLATION.md)
- [Viewer features and DOS commands](docs/USAGE.md)
- [Sending files to the HP](docs/FILE-TRANSFER.md)
- [Known issues and troubleshooting](docs/TROUBLESHOOTING.md)
- [How it works](docs/TECHNOLOGY.md)
- [Release notes](CHANGELOG.md)
- [License](LICENSE.txt) · [Third-party notices](docs/THIRD-PARTY.md)

## Beta status

The author has tested the viewers on Windows, Raspberry Pi Zero 2 W and Samsung Galaxy Tab A9 using the HP 200LX. Testing has included the new bitmap fonts, which improved responsiveness and eliminated observed text artifacts in the Raspberry Pi Wayland test. These are observations on those devices, not guarantees for every hardware/software combination.

The project focuses on ordinary DOS text and supported CGA graphics, not native HP System Manager or arbitrary display modes. It does not provide remote keyboard input or wireless screen sharing. Use a normal DOS prompt and save your work before testing unusual applications or experimental DOS timing options.

Please report reproducible bugs with the operating system, device, adapter, LXTSR/LXView versions, baud rate and a diagnostic report. Do not post private file contents or sensitive data from a mirrored screen.

## Author and support

Marek Sawistowski

LXView is free to use under the [LXView Freeware License](LICENSE.txt). The Python runtime source is available for inspection; the DOS and Android components are distributed as binaries. This is source-visible freeware, not an open-source license for the LXView code. Third-party components retain their own licenses.

If you find LXView useful, voluntary support is welcome: [Ko-fi](https://ko-fi.com/mareksaw).

Contact: [msawistowski@outlook.com](mailto:msawistowski@outlook.com)

HP and 200LX names identify the compatible hardware. LXView is an independent project, not affiliated with or endorsed by HP.
