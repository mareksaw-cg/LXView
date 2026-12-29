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

The standalone executables bundle CPython 3.11.9, Tcl 8.6.12 and Tk 8.6.12, pySerial 3.5, Python's associated runtime libraries, and the PyInstaller 6.22.3 bootloader. The native Windows build reports a valid x64 GUI and console build. The Tcl version was confirmed from the bundled Tcl initialization script, and the Tk version from the native executable self-test. The supplied license documents are in [third-party/windows](../third-party/windows/).

- [Python license and Windows binary distribution conditions](../third-party/windows/Python-LICENSE.txt) (including applicable Microsoft distributable-code terms and bundled Python dependency notices for bzip2 and libffi). The executables also contain the Microsoft runtime, Python extension modules including `_lzma` and `_decimal`, and the corresponding runtime code; their exact component-level notice coverage is being checked.
- [Tk license](../third-party/windows/tk8.6-license.terms) and [Tcl 8.6 reference copyright/license](../third-party/windows/Tcl8.6-reference-copyright.txt). The Tcl reference file is not a verified copy of the exact 8.6.12 source distribution notice; the version-specific notice is being checked.
- [pySerial 3.5 BSD 3-Clause](../third-party/windows/pyserial-BSD-3-Clause.txt).
- OpenSSL 3.0.13 libcrypto — [Apache 2.0 license](../third-party/windows/OpenSSL-Apache-2.0.txt), [notice](../third-party/windows/OpenSSL-NOTICE.txt).
- [PyInstaller license and bundling exception](https://pyinstaller.org/en/stable/license.html). The original local build package supplied additional build-tool dependency notices; these are retained in the notice directory for completeness.

## Linux / Raspberry Pi

Python, Tkinter and pySerial are installed separately using the operating system package manager. Their own distribution licenses are not replaced by the LXView license. [pySerial license](../third-party/python/pyserial-BSD-3-Clause.txt). The Python ZIP does not vendor these dependencies.

The release ZIPs include project terms and collected third-party notices alongside the binaries/runtime files. The Windows dependency-notice inventory remains under review for this beta; it is not a claim that every distribution obligation has been independently verified. LXView does not distribute LXPro or the other DOS applications shown in its screenshots. The optional LXPro utility is separately available from its own distribution.
