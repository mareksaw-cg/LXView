LXView Windows 0.5.8 Beta 1 — third-party notices

The LXView freeware terms apply to the author's own work only. The
separate licenses below govern the relevant third-party components.
Keep this folder with the Windows executables. See DEPENDENCIES.txt for
version-specific source links and artifact checks.

The retained CPython binary modules (including the Visual C++ runtime)
were compared with the official Python 3.11.9 Windows x64 embed ZIP.
The Tcl/Tk binary sections and bundled Tk notice were compared with the
CPython binary dependency tag tcltk-8.6.12.1. Exact-source licenses are
supplied. CPython's distributed Windows license and its version-tagged
supplemental incorporated-software notices are preserved.

The package's earlier application-local UCRT and 39 API-set DLLs were
removed. On Windows 10/11 the operating system supplies them. The 950
remaining CArchive entries per EXE are unchanged; see DEPENDENCIES.txt.
This is a distribution-level notice and binary-inventory review, not a
complete source-code or security audit or legal certification.

The altgraph, packaging, pefile, setuptools, PyInstaller and hook-tool
notices in subdirectories are retained from the original build package
for completeness; the presence of a notice does not mean that that tool
is included as a runtime dependency. PyInstaller's own license includes
the bootloader exception for distributing applications.
