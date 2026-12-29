# LXView Beta 1

First public beta. Independent component versions are retained:

| Component | Version |
| --- | --- |
| LXTSR | 0.5.4 |
| LXRECV | 0.2.3 |
| LXBENCH | 0.1 |
| Desktop Python / Windows | 0.5.8 |
| Android | 0.3.6 |

- DOS text and CGA graphics capture with delta updates, optimized scrolling, compression and automatic baseline recovery.
- Bidirectional serial connection for resync and viewer-to-HP file transfer; no HP-to-viewer file transfer or remote keyboard.
- Contextual file-transfer controls, color/LCD modes, fullscreen, graphics scaling and diagnostics.
- Desktop persistent dirty-region graphics renderer and optional exact CP437 bitmap text fonts.
- Android cached text strips and three font choices.
- Identical original Classic DOS and Classic DOS Bold bitmap glyph tables in desktop and Android.
- Portable Windows x64 GUI and console EXEs with application icon and version metadata.
- Android release APK signed with the author's release certificate; debug mode disabled.
- Raspberry Pi Zero 2 W: author reports significantly faster bitmap text and no observed Wayland artifacts using the DOS fonts.

No experimental interrupt or high-budget setting is required for basic use. Keep the default timer mode and see the known issues for guidance. DOS tools are identical to the tested full v0.5.8 package.
