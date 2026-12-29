# Third-party components and notices

The LXView freeware terms apply to the author's own work only. Third-party components retain the licenses supplied by their copyright holders and those terms take precedence for the corresponding components. Names and links below are provided for attribution and identification, not endorsement.

## Android

- **[usb-serial-for-android 3.9.0](https://github.com/mik3y/usb-serial-for-android)** — MIT; copyright Google Inc. and Mike Wakerly. [MIT license](../third-party/android/usb-serial-for-android-MIT.txt).
- **AndroidX annotation** — [Apache 2.0 license extracted from the signed APK](../third-party/android/AndroidX-annotation-LICENSE.txt); Android Open Source Project.
- **Kotlin standard library resources/runtime** — Apache 2.0; JetBrains and Kotlin contributors. [Notice](../third-party/android/Kotlin-NOTICE.txt), [Apache license](../third-party/android/Apache-2.0.txt). The APK contains Kotlin library metadata/resources.

## Windows

The standalone executables bundle CPython 3.11.9, Tk/Tcl (reported Tk 8.6.12), pySerial 3.5, Python's associated runtime libraries, and the PyInstaller 6.22.3 bootloader. The native Windows build reports a valid x64 GUI and console build. The supplied license documents are in [third-party/windows](../third-party/windows/).

- [Python license and Windows binary distribution conditions](../third-party/windows/Python-LICENSE.txt) (including applicable Microsoft distributable-code terms and bundled Python dependencies).
- [Tk license](../third-party/windows/tk8.6-license.terms) and [Tcl 8.6 reference copyright/license](../third-party/windows/Tcl8.6-reference-copyright.txt).
- [pySerial 3.5 BSD 3-Clause](../third-party/windows/pyserial-BSD-3-Clause.txt).
- OpenSSL 3.0.13 libcrypto — [Apache 2.0 license](../third-party/windows/OpenSSL-Apache-2.0.txt), [notice](../third-party/windows/OpenSSL-NOTICE.txt).
- [PyInstaller license and bundling exception](https://pyinstaller.org/en/stable/license.html). The original local build package supplied additional build-tool dependency notices; these are retained in the notice directory for completeness.

## Linux / Raspberry Pi

Python, Tkinter and pySerial are installed separately using the operating system package manager. Their own distribution licenses are not replaced by the LXView license. [pySerial license](../third-party/python/pyserial-BSD-3-Clause.txt). The Python ZIP does not vendor these dependencies.

The release ZIPs include project terms and applicable third-party notices alongside the binaries/runtime files.
