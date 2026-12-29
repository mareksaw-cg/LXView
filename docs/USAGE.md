# Controls and DOS utilities

## Getting started with the viewer

The controls are similar in the Windows, Python and Android versions.
For installation, serial cables and port setup, see [Installation and connection](INSTALLATION.md).

1. On the HP 200LX, enable the wired serial port and start LXTSR at an ordinary DOS prompt.
2. Connect the HP serial cable and compatible RS-232 adapter to your modern computer or Android USB-host device.
3. Open LXView and choose **Connect**. On Windows or Linux/Raspberry Pi, select your serial port and explicitly select **115200** baud in the connection dialog (the legacy desktop default can be 19200). Android uses 115200 baud automatically and may ask you to grant USB-device permission.
4. The DOS screen should appear. Click or tap **Sync** if it does not refresh correctly.
5. Use **Color/LCD**, **Fit/Stretch**, **Fullscreen** and the font selector described below to suit your display.

You can also try the viewers without a connected HP by using the offline display tests.

## Viewer controls

| Control | Function |
| --- | --- |
| Connect / Disconnect | Acquire or release the serial port or USB adapter |
| Sync | Request a fresh screen baseline if the display is stale or incomplete |
| Color / LCD | Toggle logical DOS/CGA colors or approximate HP LCD shades |
| Fit / Stretch | Preserve the fitted display proportions or stretch vertically to use more of the window; Android also offers this choice in text mode |
| Diag | Show connection details, packet counters, recovery and performance diagnostics |
| Fullscreen | Hide the toolbar and status/footer to maximize the display area |
| About | Version, author, contact and project support; on Android, select About LXView in the ⋮ menu |
| ⋮ (More options) | Text font, automatic sync and offline display tests |
| Send file / Cancel / Dismiss | Contextual file-transfer controls shown when LXRECV is ready on the HP; normally hidden |

On desktop, text fills the viewer canvas; Fit/Stretch affects CGA graphics. On Android, Fit/Stretch also changes the layout of the text screen. The Color/LCD and Fit/Stretch buttons indicate the current setting; click or tap to toggle it.

### Fullscreen and shortcuts

| Desktop keyboard shortcut | Action |
| --- | --- |
| F2 | Toggle Color / LCD |
| F3 | Toggle graphics Fit / Stretch |
| F5 | Request Sync |
| F11 | Toggle fullscreen |
| Esc or double-click the mirrored screen | Exit fullscreen |

On Android, use the system Back button/gesture or double-tap the mirrored screen to leave fullscreen. You can then access the toolbar again.

## Changing the text font

LXView provides three different text fonts in **Windows 0.5.8, Python 0.5.8 and Android 0.3.6**. You can switch fonts at any time during ordinary text-mode mirroring, or compare them in an offline display test. No change to the HP, DOS application, or serial connection is required.

| Font name | Appearance | Desktop startup option |
| --- | --- | --- |
| Smooth | Scalable, smooth platform monospace font; default | `--font smooth` |
| Classic DOS | Original LXView regular-weight 8×8 CP437 bitmap, thinner pixel strokes | `--font classic` |
| Classic DOS Bold | Original LXView bold 8×8 CP437 bitmap, heavier pixel strokes | `--font bold` |

![Classic DOS regular and bold bitmap font comparison](../images/font-comparison.png)

*The Classic DOS and Classic DOS Bold bitmap designs are identical in the Python/Windows and Android viewers. This comparison is an illustrative font sample.*

### Windows and Linux / Raspberry Pi (Python)

1. If fullscreen is active, press **Esc** or **F11**, or double-click the screen.
2. Click the **⋮** (three vertical dots) button at the right end of the LXView toolbar, next to **About**.
3. Open the **Text font** submenu.
4. Click **Smooth**, **Classic DOS**, or **Classic DOS Bold**.

The selection takes effect immediately on the displayed DOS text screen. The desktop selection is kept for the current LXView session. To start with your preferred font each time, supply the corresponding command-line option or use a saved shortcut or startup command.

For example, from Command Prompt on Windows (replace COM5 with your own port):

```bat
LXView.exe --port COM5 --baud 115200 --color --stretch --font classic
```

If you are running the Windows viewer from the Python files, use:

```bat
py lxview.py --port COM5 --baud 115200 --color --stretch --font classic
```

On Linux or Raspberry Pi (replace the device name if needed):

```bash
python3 lxview.py --port /dev/ttyUSB0 --baud 115200 --color --stretch --font classic
```

Replace `classic` with `bold` or `smooth` for the other fonts. The command-line option also works with the Windows console executable. **Classic DOS or Classic DOS Bold is recommended on Raspberry Pi**, particularly a Pi Zero 2 W: in the author's testing, the bitmap renderer was faster and eliminated the observed text artifacts under Wayland.

### Android

1. If fullscreen is active, double-tap the screen or use the system Back button/gesture.
2. Tap the **⋮** (three vertical dots) button to the right of **Fullscreen**.
3. Tap **Text font: [current font]** in the More options list.
4. Select **Smooth (Android monospace)**, **Classic DOS (8×8 bitmap, regular)**, or **Classic DOS Bold (8×8 bitmap)**.

The font changes immediately on the text screen and is automatically remembered when you reopen the Android application. If a performance profile is running, first tap **Diag → Stop profile** and close the diagnostic dialog; the Android viewer prevents font changes during an active profile.

Font selection affects the viewer's rendering of 80-column DOS **text modes** only. It does not change CGA graphics or lettering drawn by a DOS program or System Manager directly into graphics memory. Color/LCD and Fit/Stretch are separate display settings.

## Try the viewer without an HP

On any platform, disconnect from the serial port (if connected), open **⋮** and select one of:

- **Text display test** — synthetic DOS text and colors.
- **CP437 font chart** — compare the character repertoire and box-drawing characters using all three fonts.
- **320×200 graphics test** or **640×200 graphics test** — test graphics rendering, Color/LCD and Fit/Stretch.

Android labels these tests “no HP required”. Once a text test or font chart is displayed, open **⋮ → Text font** and switch between the three choices. Use **Connect** to return to live mirroring. The desktop viewer can also start in the offline test with `--demo`, for example `python3 lxview.py --demo --font classic` or `LXView.exe --demo --font classic`.

![Offline CP437 chart rendered with the Classic DOS bitmap](../images/cp437-chart.png)

*Offline CP437 chart generated by the published Python viewer's bitmap rasterizer; not a photograph or a screenshot of a connected HP.*

## Sending a file and reporting problems

**Send file** is intentionally not displayed during ordinary screen mirroring. Run `LXRECV` on the HP at the destination directory; when LXView detects the receiver, use the file-transfer controls. Follow the [file-transfer instructions](FILE-TRANSFER.md).

Use **Diag** to confirm the connection baud rate, display mode, current font and error counters. For problems, see [Troubleshooting](TROUBLESHOOTING.md). Use the diagnostic performance tools only when needed; keep the display mode, viewport and font constant when comparing profiles.

## LXTSR commands

All supported transmitter profiles use 115200 baud, 8N1 and COM1.

| Command | Effect |
| --- | --- |
| `LXTSR` | Install the screen resident; checks whether it is already installed |
| `LXTSR /STATUS` | Report resident version and current settings |
| `LXTSR /OFF` | Suspend mirroring and restore original UART settings; does not unload |
| `LXTSR /ON` | Resume mirroring |
| `LXTSR /SYNC` | Request fresh baseline |
| `LXTSR /SMART`, `/PLAIN` | Optimized scroll copies (default) or ordinary text patches |
| `LXTSR /RLE`, `/RAW` | Compressed graphics where beneficial (default) or raw graphics patches |
| `LXTSR /TX56`, `/TX112`, `/TX168`, `/TX224` | Smaller output budgets |
| `LXTSR /TX392` | Restore the default budget |
| `LXTSR /HELP` | Usage information |

### Advanced, experimental options

`LXTSR /TX280`, `/TX336` and `/TX448` are available. Larger budgets can delay interrupts, keyboard response and BIOS ticks: the default TX392 is already substantial. Use TX224 or lower when troubleshooting. Do not start with TX448. Save work before experiments, monitor responsiveness and clock accuracy, and revert with `LXTSR /TX224` or `/OFF` if there is trouble.

The normal hook is INT 1Ch. `LXTSR /IRQ0` optionally switches to INT 08h for programs that do not chain INT 1Ch. This is experimental and not required for normal DOS operation. Test only at the DOS prompt, initially using a reduced TX budget such as TX224. Switch back with `LXTSR /INT1C`. The live switch refuses to alter an interrupt chain when LXTSR is no longer the head; exit other programs or reboot normally rather than forcing it.

Settings persist over /OFF and /ON, not over a reboot. To use newly supplied binaries, reboot normally to remove an old resident copy first.

## Desktop command-line options

```text
--port PORT             COM5, /dev/ttyUSB0, etc.
--baud 115200           use 115200 for LXTSR (legacy default is 19200)
--list                  list serial ports and exit
--color                 logical DOS/CGA palette
--stretch               stretch graphics vertically
--font smooth           Smooth (default); classic = Classic DOS; bold = Classic DOS Bold
--bright-bg             interpret bit 7 as bright text background
--demo                  offline test without HP
--profile               performance profile (terminal and Diag)
--no-autosync           disable automatic sync; manual Sync still works
--file-block 256         transfer payload size (64, 128 or 256 bytes)
--legacy-graphics       older full-image renderer for comparison
--help                  show all options
```

The Windows console EXE also has `--self-test` for packaged Tk/serial checks. Use Connect or explicit port/baud options for mirrors. Auto-sync is recommended.

## Test utilities

- `CGADEMO`: synthetic CGA pattern. 4, 5, and 6 switch modes; Space changes pattern, Esc/Q returns to DOS.
- `LXBENCH`: optional fixed CPU benchmark (static screen). `LXBENCH /T` also repeatedly writes the DOS text page, restores its original contents before reporting, and is useful to compare mirroring overhead. See [benchmark guide](LXBENCH.txt). Do not use the computer during the benchmark.
- `LXRECV`: transfer one file from the viewer to the HP. See [file transfer](FILE-TRANSFER.md).

