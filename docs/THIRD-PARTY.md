# Third-party components and notices

The LXView freeware terms apply to the author's own work only. Third-party components retain the licenses supplied by their copyright holders and those terms take precedence for the corresponding components. Names and links below are provided for attribution and identification, not endorsement.

## Android

The exact release runtime dependency versions were confirmed by the author’s
Gradle `releaseRuntimeClasspath` report for LXView Android 0.3.6. See the
[resolved dependency inventory](../third-party/android/DEPENDENCIES.txt).

- **[usb-serial-for-android 3.9.0](https://github.com/mik3y/usb-serial-for-android)** — MIT; copyright Google Inc., Mike Wakerly and additional contributors. [MIT license](../third-party/android/usb-serial-for-android-MIT.txt), [source copyright notices](../third-party/android/usb-serial-for-android-NOTICE.txt). The included Android Open Source Project HexDump class is separately licensed under [Apache 2.0](../third-party/android/Apache-2.0.txt).
- **[AndroidX Annotation 1.9.1](https://developer.android.com/jetpack/androidx/releases/annotation)**, including **annotation-jvm 1.9.1** — Apache 2.0; Android Open Source Project. [Original license](../third-party/android/AndroidX-annotation-LICENSE.txt), [attribution](../third-party/android/AndroidX-annotation-NOTICE.txt). The license is identical in the dependency JAR and the signed APK.
- **[Kotlin standard library 1.9.24](https://kotlinlang.org/)** — Apache 2.0; JetBrains and Kotlin contributors. [Attribution](../third-party/android/Kotlin-NOTICE.txt), [Apache license](../third-party/android/Apache-2.0.txt). The APK contains Kotlin library metadata/resources.
- **[JetBrains Java Annotations 13.0](https://github.com/JetBrains/java-annotations)** — Apache 2.0; JetBrains and contributors. [Attribution](../third-party/android/JetBrains-annotations-NOTICE.txt), [Apache license](../third-party/android/Apache-2.0.txt).

The versions and license identifiers have been checked using the actual release
dependency report, binary archives and POMs. The USB serial source archive
was also inspected for additional copyright notices. The collected licenses
and attributions are included in the updated Android release ZIP. This
review is based on the supplied artifacts, not an exhaustive audit of every
upstream source file.

## Windows

The standalone LXView 0.5.8 executables target Windows 10 and Windows 11 (x64). They bundle CPython 3.11.9, Tcl/Tk 8.6.12 (CPython dependency build 8.6.12.1), pySerial 3.5, the PyInstaller 6.22.3 bootloader and the associated runtime libraries. See the [version and binary-check inventory](../third-party/windows/DEPENDENCIES.txt) and the [complete Windows notice directory](../third-party/windows/).

- [CPython Windows distribution license](../third-party/windows/Python-LICENSE.txt), including Microsoft Distributable Code conditions, plus [CPython 3.11.9 incorporated-software notices](../third-party/windows/CPython-3.11.9-incorporated-software-notices.rst). The retained CPython native components were compared byte for byte with the official Windows x64 embed ZIP.
- Tcl 8.6.12 — [exact source license](../third-party/windows/Tcl-8.6.12-license.terms). Tk 8.6.12 — [bundled Tk notice](../third-party/windows/tk8.6-license.terms), [exact source license](../third-party/windows/Tk-8.6.12-source-license.terms). The Tcl/Tk binary PE sections match the version-tagged CPython binary dependencies.
- [pySerial 3.5 BSD 3-Clause](../third-party/windows/pyserial-BSD-3-Clause.txt) — original version-tagged license.
- OpenSSL 3.0.13 (`libcrypto-3.dll`) — [Apache 2.0 license](../third-party/windows/OpenSSL-Apache-2.0.txt), [notice](../third-party/windows/OpenSSL-NOTICE.txt), [upstream authors](../third-party/windows/OpenSSL-3.0.13-AUTHORS.md).
- Additional libraries linked to CPython: [bzip2 1.0.8](../third-party/windows/bzip2-1.0.8-LICENSE.txt), [libffi 3.4.4](../third-party/windows/libffi-3.4.4-LICENSE.txt), [XZ Utils liblzma 5.2.5](../third-party/windows/XZ-5.2.5-COPYING.txt), [libmpdec 2.5.1](../third-party/windows/mpdecimal-2.5.1-LICENSE.txt), [zlib 1.3.1](../third-party/windows/zlib-1.3.1-LICENSE.txt), and [Unicode 14.0.0 data attribution](../third-party/windows/Unicode-14.0.0-ucd-ReadMe.txt) ([current Unicode license](../third-party/windows/Unicode-current-license.txt), supplemental).
- [Microsoft runtime notice](../third-party/windows/Microsoft-runtime-NOTICE.txt). `VCRUNTIME140.dll` 14.38.33126.1 is identical to the version distributed with the official CPython 3.11.9 x64 embed ZIP. The revised package relies on the Universal CRT and API-set libraries provided by Windows 10/11; application-local copies have been removed from both executables. The remaining executable payloads are unchanged. Microsoft's applicable distribution conditions continue to apply.
- [PyInstaller license and bundling exception](https://pyinstaller.org/en/stable/license.html). The original build-tool notices are retained for completeness in the notice directory, including PyInstaller's `COPYING.txt`.

The Windows archive includes the matching notice files. This is a release-level check of the actual bundled native files, version-tagged licenses and published distribution conditions, not an exhaustive audit of every upstream source file, a security audit or a legal certification.

## Linux / Raspberry Pi

Python, Tkinter and pySerial are installed separately using the operating system package manager. Their own distribution licenses are not replaced by the LXView license. [pySerial license](../third-party/python/pyserial-BSD-3-Clause.txt). The Python ZIP does not vendor these dependencies.

The release ZIPs include project terms and collected third-party notices alongside the binaries/runtime files. LXView does not distribute LXPro or the other DOS applications shown in its screenshots. The optional LXPro utility is separately available from its own distribution.
