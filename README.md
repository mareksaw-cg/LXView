# LXView for the HP 200LX

**Mirror your HP 200LX DOS screen on a modern computer or Android tablet, and send files back to the palmtop over its serial port.**

LXView combines a small DOS resident screen transmitter with desktop and Android viewers. It is designed to work with the real HP 200LX, not an emulator, using a standard wired RS-232 connection.

[Download Beta 1](https://github.com/mareksaw-cg/LXView/releases/tag/beta-1) · [Getting started](docs/INSTALLATION.md) · [Troubleshooting](docs/TROUBLESHOOTING.md) · [What's new](CHANGELOG.md)

> [!WARNING]
> **LXView is experimental beta software. No serious problems were encountered during testing, but use it at your own risk.** The DOS utilities access hardware directly and run code in a timer interrupt handler. As a precaution, save your work and back up important data on your HP 200LX before using LXView. Read the [disclaimer](#disclaimer) before proceeding.

<p align="center">
  <img src="images/lxview-hardware-setup.jpeg" alt="Real HP 200LX and Android tablet displaying the same DOS screen" width="520">
</p>

<p align="center"><em>LXView in action: the real HP 200LX (2 MB RAM) and a Samsung Galaxy Tab A9, mirroring the DOS screen at 115,200 baud via a wired serial connection.</em></p>

## Features

- Live 80×25 DOS text and supported CGA graphics mirroring (320×200 and 640×200).
- Incremental screen updates, optimized scrolling, compressed graphics patches and automatic resynchronization.
- USB–RS-232 connection at 115,200 baud, 8N1.
- Fullscreen, logical CGA colors or LCD-like shades, Fit/Stretch and three text font choices.
- Send one file at a time from the viewer to the HP 200LX, with progress and integrity checks.
- Offline display tests, diagnostics and optional performance profiling.
- Standalone Windows 10/11 x64 applications, native Android application, and Python viewer for Linux/Raspberry Pi. The standalone Windows package targets Windows 10/11 (x64) and uses
  the Universal CRT supplied by Windows itself. No separate Python
  installation is needed.

![Classic DOS regular and bold bitmap font comparison](images/font-comparison.png)

*Original LXView bitmap font comparison, rendered from sample characters. Illustrative preview, not a live directory listing.*

## Downloads — Beta 1

Download the ZIP for the HP **and** the viewer for your computer or tablet from the [release page](https://github.com/mareksaw-cg/LXView/releases/tag/beta-1).

| Platform | Version | Download |
| --- | --- | --- |
| HP 200LX / DOS | LXTSR 0.5.4, LXRECV 0.2.3, LXBENCH 0.1 | [LXView-DOS-Beta1.zip](https://github.com/mareksaw-cg/LXView/releases/download/beta-1/LXView-DOS-Beta1.zip) |
| Windows 10/11 x64 | LXView 0.5.8 | [LXView-Windows-v0.5.8-x64-Beta1.zip](https://github.com/mareksaw-cg/LXView/releases/download/beta-1/LXView-Windows-v0.5.8-x64-Beta1.zip) |
| Android 8.0+ (USB host) | LXView 0.3.6 | [LXView-Android-v0.3.6-Beta1.zip](https://github.com/mareksaw-cg/LXView/releases/download/beta-1/LXView-Android-v0.3.6-Beta1.zip) |
| Linux / Raspberry Pi | LXView Python 0.5.8 | [LXView-Python-v0.5.8-Beta1.zip](https://github.com/mareksaw-cg/LXView/releases/download/beta-1/LXView-Python-v0.5.8-Beta1.zip) |

The Windows ZIP includes a normal portable GUI executable and a console executable. Python is embedded; no separate installation is needed. The Android ZIP contains a signed release APK. The Python ZIP contains the three runtime Python files and instructions.

## Quick start

**1. Requirements**

You will need:

- An HP 200LX DOS palmtop with a working COM1 serial port. LXView may also work on other IBM PC-compatible DOS devices, but compatibility with those devices has not yet been verified.
- A Windows PC, a Linux computer (including a Raspberry Pi), or an Android device with USB host/OTG support.
- An HP 200LX serial cable (or equivalent cable with the correct wiring).
- A USB-to-RS-232 adapter compatible with the host device and capable of 115,200 baud. An FTDI FT232-based adapter has been successfully tested.
- For Android, a suitable USB OTG adapter or cable, if required.

```text
HP 200LX (COM1) -- HP serial cable -- USB-to-RS232 adapter -- PC/Pi
                                                   \-- USB-C OTG -- Android
```

Installing [LXPro](https://www.ledudu.com/HPLX/lxpro.zip) is also recommended, as it provides a convenient way to re-enable COM1, particularly when using the HP System Manager. LXPro is a separate, third-party utility.

Connect **one viewer at a time**. Use a genuine RS-232 adapter with the appropriate cable/handshake wiring, not a TTL/GPIO serial adapter. Keep COM1 enabled and available for LXView; close other serial communication programs before starting mirroring.

**2. On the HP**

Copy the DOS utilities to a directory such as `C:\LX`. At an ordinary DOS prompt, outside System Manager:

```dos
SERCTL /W
C:
CD \LX
LXTSR
LXTSR /STATUS
```

If upgrading an older resident LXTSR, first save work, run `LXTSR /OFF`, perform a normal DOS reboot, and then install the new version. **/OFF disables mirroring but does not unload the TSR.** If you want to use screen mirroring permanently, add lxtsr to autoexec.bat. Applications (like Psion Chess) that use INT 1Ch will force the screen mirroring to stop. In such a case switch to IRQ0 mode by issuing LXTSR /IRQ0. The safest way is to write a short batch file that will enable IRQ0 mode (LXTSR /IRQ0), run the application and then switch back to INT1C (LXTSR /INT1C). 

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

**5. Changing the text font**

The Windows, Python and Android viewers all offer three text fonts: Smooth, Classic DOS and Classic DOS Bold. To change the font, leave fullscreen if necessary, open **⋮ (More options) → Text font**, and select your preferred style. Android remembers the choice; on Windows and Linux/Raspberry Pi you can use `--font smooth`, `--font classic` or `--font bold` to select the initial font.

To compare fonts without connecting the HP, disconnect the serial port and select **⋮ → CP437 font chart**. Classic DOS or Classic DOS Bold is recommended for Raspberry Pi based on the author's performance and Wayland tests.

See [changing the text font](docs/USAGE.md#changing-the-text-font) for detailed instructions on each platform.

## Mirroring HP System Manager and built-in applications

LXView was primarily developed for DOS applications, but mirroring the HP 200LX's native System Manager and some built-in System Manager applications is also possible. Several such applications have been successfully mirrored during testing. Compatibility with every System Manager application, display mode or operating state has not been established.

**Important:** System Manager may disable the COM1 serial port, for example when it takes control of the palmtop. When this happens, screen mirroring stops and the viewer may continue to show the last received image even though the serial cable is still connected.

Re-enabling COM1 with a utility such as LXPro has been observed to restore mirroring while LXTSR remains resident. If the displayed image does not update correctly after COM1 has been re-enabled, use the viewer's **Sync** button to request a fresh screen snapshot.

Install LXTSR from a normal DOS prompt first, as described above. Make sure that no System Manager application is actively using COM1 for another purpose. If mirroring remains unreliable, return to DOS and check the connection there. The recommended operating environment for LXView remains ordinary DOS.

## Screenshots

Actual screen captures from the HP 200LX mirrored with LXView on Android. Click any image to view it at full resolution.

| DOS text mode — colors | Android viewer |
| --- | --- |
| [![VDE editing AUTOEXEC.BAT in color](images/vde-autoexec.webp)](images/vde-autoexec.webp) | [![Volkov Commander in the Android viewer](images/android-volkov-commander.webp)](images/android-volkov-commander.webp) |
| VDE editor — editing AUTOEXEC.BAT with logical DOS colors enabled. | Volkov Commander — DOS text mode, with viewer controls visible. |
| **Fullscreen mirroring** | **CGA graphics** |
| [![Volkov Commander in fullscreen mode](images/fullscreen-volkov-commander.webp)](images/fullscreen-volkov-commander.webp) | [![Psion Chess](images/psion-chess.webp)](images/psion-chess.webp) |
| Volkov Commander — fullscreen DOS text mode. | Psion Chess — monochrome CGA graphics. |
| **Native HP System Manager** | **Lotus 1-2-3** |
| [![HP System Manager More Applications screen](images/system-manager-applications.webp)](images/system-manager-applications.webp) | [![Lotus 1-2-3 spreadsheet](images/lotus-123.webp)](images/lotus-123.webp) |
| HP System Manager — More Applications screen. | Lotus 1-2-3 — spreadsheet on the HP 200LX. |
| **LXPro** | **DOS startup** |
| [![LXPro serial port and system status display](images/lxpro-system-status.webp)](images/lxpro-system-status.webp) | [![DOS startup screen in the Android viewer](images/android-dos-startup.webp)](images/android-dos-startup.webp) |
| LXPro — COM1 and system status panel. | DOS startup screen and LXTSR initialization. |

The System Manager screens demonstrate that mirroring can also work with native HP applications; see the compatibility notes above for the COM1 limitation. The applications shown are demonstrations and are not distributed as part of LXView.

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

The project focuses on ordinary DOS text and supported CGA graphics. Native HP System Manager and some of its applications may also be mirrored, subject to the limitations described in [Mirroring HP System Manager and built-in applications](#mirroring-hp-system-manager-and-built-in-applications). Other display modes are not guaranteed. LXView does not provide remote keyboard input or wireless screen sharing. Save your work before testing unusual applications or experimental DOS timing options.

LXTSR and LXRECV use largely standard IBM PC-compatible hardware interfaces, so LXView may work on other DOS-based computers with compatible video hardware, a suitable serial port and normal BIOS timer behavior. These combinations have not been verified. Feedback and test results from users of other DOS systems are welcome.

Please report reproducible bugs with the operating system, device, adapter, LXTSR/LXView versions, baud rate and a diagnostic report. Do not post private file contents or sensitive data from a mirrored screen.

## Disclaimer

**LXView is experimental beta software and is provided for use entirely at the user's own risk.**

The software, documentation and associated utilities are provided **"AS IS" and "AS AVAILABLE", without warranty of any kind**, whether express, implied or statutory, including but not limited to warranties of merchantability, fitness for a particular purpose, satisfactory quality, accuracy, reliability, compatibility and non-infringement. The author does not warrant that the software will be error-free, uninterrupted, secure, or suitable for any particular device, operating system, application or purpose.

LXView's DOS components are resident or low-level software that directly access display memory, serial hardware and interrupt mechanisms. Their operation may interfere with other applications, device drivers or system functions. Incompatible hardware, software, configurations or defects may cause incorrect display output, communication failures, data corruption or loss, application or system instability, hangs, unexpected resets, or other unintended consequences.

**Always back up important files and save all open work before using LXView.** Do not rely on the software for safety-critical, mission-critical or other applications in which a failure could have serious consequences. Users are responsible for ensuring that their hardware connections and software configuration are appropriate, and for verifying the integrity of transferred files.

To the maximum extent permitted by applicable law, in no event shall the author, contributors or distributors be liable for any direct, indirect, incidental, special, consequential or other damages or losses arising out of or in connection with the installation, use, inability to use, malfunction or distribution of LXView, whether based on contract, tort (including negligence) or otherwise, even if advised of the possibility of such damages. This includes, without limitation, loss or corruption of data, loss of revenue or profits, business interruption, and damage to hardware or software.

Nothing in this disclaimer excludes or limits any mandatory legal rights or liabilities that cannot lawfully be excluded or limited. See also the [LXView Freeware License](LICENSE.txt). Third-party utilities and components remain subject to their own terms and licenses.

## Author and support

LXView is free to use under the [LXView Freeware License](LICENSE.txt). The Python runtime source is available for inspection; the DOS and Android components are distributed as binaries. This is source-visible freeware, not an open-source license for the LXView code. Third-party components retain their own licenses.

If you find LXView useful, voluntary support is welcome: [Ko-fi](https://ko-fi.com/mareksaw).

Contact: [msawistowski@outlook.com](mailto:msawistowski@outlook.com)

HP and 200LX names identify the compatible hardware. LXView is an independent project, not affiliated with or endorsed by HP.
