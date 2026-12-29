# LXView Python 0.5.8 runtime

Keep the three .py files together. See [installation](../docs/INSTALLATION.md), [controls](../docs/USAGE.md) and [the LXView license](../LICENSE.txt).

For Raspberry Pi OS:

```bash
sudo apt install python3-tk python3-serial
python3 lxview.py --list
python3 lxview.py --port /dev/ttyUSB0 --baud 115200 --color --stretch --font classic
```

Python source is supplied for inspection and running the viewer; this is source-visible freeware under the LXView license, not a grant of open-source modification or redistribution rights.
