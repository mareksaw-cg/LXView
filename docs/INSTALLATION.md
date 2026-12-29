# Installation and connection

## Requirements

- HP 200LX with working DOS and serial port (COM1).
- HP 200LX serial cable with the appropriate connector and wiring.
- A suitable USB-to-RS232 adapter (FTDI FT232 tested), or actual compatible PC RS-232 port.
- Windows 10/11 x64 PC, Linux computer/Raspberry Pi with Python 3/Tkinter/PySerial, or Android 8.0+ USB-host device (Samsung Galaxy Tab A9 tested).
- For Android, a USB-C OTG/USB-host adapter appropriate for your device.

Use RS-232 signal levels; **do not use a 3.3V or 5V TTL UART, or wire directly to Raspberry Pi GPIO.** This project does not define a new cable pinout. Use your known-working HP serial cable and compatible adapter. Depending on the serial cable/adapter, the connection may require the appropriate connector or null-modem wiring; do not assume every DB9 cable is wired identically.

```text
[HP 200LX COM1] === [HP serial cable] === [USB/RS232] === [PC or Pi]

[HP 200LX COM1] === [HP serial cable] === [USB/RS232]
                                                   |
                                              [USB OTG]
                                                   |
                                            [Android tablet]
```

Only one receiver may use the serial port at once. Close other terminal and file-transfer programs first.

## Verify the downloaded archives

The [Beta 1 release](https://github.com/mareksaw-cg/LXView/releases/tag/beta-1) includes `SHA256SUMS.txt` with SHA-256 hashes of the four **downloadable ZIP archives**, not of the individual files extracted from them. Verify the archive before extracting it. Download the checksum list from the same official release.

For example, in PowerShell, from the download directory:

```powershell
Get-FileHash .\LXView-Android-v0.3.6-Beta1.zip -Algorithm SHA256
```

On Linux or Raspberry Pi OS:

```bash
sha256sum LXView-Android-v0.3.6-Beta1.zip
```

Compare the result with the matching filename in `SHA256SUMS.txt` (letter case in the hex digest does not matter). Substitute the filename of the Windows, Python or DOS ZIP when verifying that archive. If all four archives and the checksum list are in the same directory, Linux users can instead run:

```bash
sha256sum -c SHA256SUMS.txt
```

If a digest does not match, do not install or run the downloaded file; obtain a fresh copy from the official release. A checksum checks the bytes against the published value; it is not an independent digital signature or a guarantee of safety.

## HP 200LX

1. Download and extract the DOS ZIP on your modern computer.
2. Transfer `LXTSR.COM`, `LXRECV.COM`, `LXBENCH.COM` and optionally `CGADEMO.COM` to the HP using your existing working file-transfer method. Choose a directory such as `C:\LX`. The two LXTEST files are small test inputs; leave them on your sending computer for the first transfer test.
3. If an earlier LXTSR is resident, save work, run its `LXTSR /OFF`, and do a normal DOS reboot before installing the new binary. /OFF alone does not remove its timer hook.
4. Save any open files and exit to a normal DOS prompt, outside System Manager. Run:

   ```dos
   SERCTL /W
   C:
   CD \LX
   LXTSR
   LXTSR /STATUS
   ```

   Use the actual drive/directory chosen above. On this release status should report v0.5.4, TX392, compressed graphics and INT 1Ch (default).
5. Start your viewer at 115200 baud. If no picture appears, click Sync or run `LXTSR /SYNC`.

If native System Manager disables COM1, see [restoring COM1 with LXPro](TROUBLESHOOTING.md#system-manager-disables-com1-and-mirroring-freezes).

Do not add LXTSR to AUTOEXEC.BAT until you've verified operation manually. If mirroring interferes with another program, `LXTSR /OFF` disables screen service and restores the former UART settings. Use `LXTSR /ON` to resume.

## Windows 10/11 x64

The standalone executables use the Windows 10/11 system Universal CRT. Earlier Windows versions are not supported by this package; no separate Python installation is required.

1. Verify the Windows Beta 1 ZIP against the release checksum list, then extract it. Keep its license and dependency notices.
2. Connect the adapter. Ensure Windows recognizes it; use the adapter manufacturer's appropriate driver if needed. Device Manager > Ports (COM & LPT) normally identifies the assigned COM number.
3. Double-click `LXView.exe`. No Python installation is required.
4. Click **Connect**, select the port and explicitly choose **115200** baud (do not assume the desktop default is 115200). Turn on Color and Stretch if preferred.
5. Choose your preferred DOS text font using **⋮ (More options) → Text font**. Select Smooth, Classic DOS, or Classic DOS Bold. See [changing the text font](USAGE.md#changing-the-text-font).

Example from Command Prompt (replace COM5 with your own port):

```bat
LXView.exe --port COM5 --baud 115200 --color --stretch --font classic
```

The normal executable is windowed. To list ports or see the complete command-line help in a terminal:

```bat
LXView-console.exe --list
LXView-console.exe --help
LXView-console.exe --self-test
```

The console executable also supports continuous performance output with `--profile`. The two versions use the same viewer; do not connect both to the same COM port.

The build is not Windows Authenticode-signed. Windows may present an unknown-publisher/reputation warning. Verify the Windows ZIP against the release checksum list before extraction; do not disable system security features. If in doubt, contact the author.

## Linux / Raspberry Pi OS

Extract the Python ZIP, keeping `lxview.py`, `lxtransfer.py` and `lxfonts.py` together.

On Raspberry Pi OS and Debian-based Linux:

```bash
sudo apt update
sudo apt install python3-tk python3-serial
```

Use your distribution's equivalent packages elsewhere. No new runtime dependency was introduced for the bitmap fonts.

Insert the USB–RS232 adapter. List serial ports:

```bash
python3 lxview.py --list
ls -l /dev/serial/by-id/
```

FTDI commonly appears as `/dev/ttyUSB0`; other adapters may use different device names. A suitable stable identifier from /dev/serial/by-id can also be used. If access is denied, check the device's group before making permission changes. On Raspberry Pi OS/Debian the group is usually dialout:

```bash
ls -l /dev/ttyUSB0
groups
sudo usermod -aG dialout "$USER"
```

Log out and back in after adding your user to the correct group. Do not run LXView itself as root just to bypass port permissions.

Start LXView from the extracted directory:

```bash
python3 lxview.py --port /dev/ttyUSB0 --baud 115200 --color --stretch --font classic
```

Or run `python3 lxview.py` and select the serial port and **115200** baud with the Connect dialog. Click **⋮ (More options) → Text font** to change the font while the viewer is running. Classic DOS or Classic DOS Bold is recommended for the Pi based on the author's successful Wayland test. See [all font choices and offline tests](USAGE.md#changing-the-text-font).

## Android

1. Download the Android Beta 1 ZIP, verify its SHA-256 as described above, and extract `LXView-Android-v0.3.6-release.apk`.
2. Verify that it is the official APK from this project. The Android installer might ask to permit installation from the file manager used. Grant only the necessary permission and disable it again if you prefer.
3. If the debug version of LXView is already installed, its different signing certificate may prevent an update. Save any settings you need, uninstall that debug app, and install the release APK. This resets its stored settings.
4. Open LXView on the tablet. You can try the offline display tests in More options before connecting anything.
5. Connect USB OTG and the USB–RS232 adapter; grant Android permission to communicate with that adapter. Select the correct device if more than one is present and tap Connect if necessary.
6. Start LXTSR on the HP and use Sync if needed. The Android viewer automatically uses 115200 8N1.
7. To select a text font, tap **⋮ (More options) → Text font: [current font]** and choose Smooth, Classic DOS, or Classic DOS Bold. The Android app remembers your choice. See [changing the text font](USAGE.md#android).

Minimum Android 8.0 (API 26), with USB host support. This APK is not a Play Store download. Android developer verification is rolling out separately from APK signing; availability of installation for unregistered developers may change by device and region. See the [official developer verification information](https://developer.android.com/developer-verification/). The beta APK has a valid release signature; registration of the package is a separate matter.

Keep the APK if you want to reinstall it later. The published `SHA256SUMS.txt` covers the ZIP archive, not the extracted APK. For a separate verification of the **extracted, signed Beta 1 APK**, its SHA-256 is:

```text
aa8173244b5b1d6ee43fb1975ee23be008125cc350225d3ab77189b72ba65e44
```

Future official Android versions will use the same signing certificate.

## Display options and offline tests

All three viewers provide a font selector and offline text, CP437 character chart and graphics tests under **⋮ (More options)**. Disconnect before starting an offline test. If fullscreen hides the toolbar, escape it first (Esc or double-click on desktop; Back or double-tap on Android). See the [complete viewer controls and font guide](USAGE.md).

## Stop mirroring

Disconnect in the viewer or close it. On the HP run `LXTSR /OFF` if you no longer need mirroring. Save your work before a normal reboot to remove the resident software.
