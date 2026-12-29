# Sending a file to the HP 200LX

Use LXRECV v0.2.3 from the DOS Beta 1 ZIP, with LXTSR v0.5.4 active and a working viewer connection at 115200 baud.

1. Save your work and check free disk space on the HP.
2. At the DOS prompt, change to the actual destination directory, for example `C:\FILES`.
3. Run `C:\LX\LXRECV` (adjust for the actual location of the program).
4. The viewer pauses screen mirroring and displays a file-transfer panel when it detects the receiver. Click **Send file**.
5. Choose a small test file on the viewer computer (LXTEST.TXT or LXTEST.BIN from the DOS ZIP) and confirm its suggested DOS 8.3 filename. Existing destination names are not intentionally overwritten; choose an unused name.
6. Leave the default 256-byte block size for the first test, and wait for confirmation. The viewer reports acknowledged bytes, retries, rate and completion. LXRECV verifies the length and cumulative CRC16 before committing the temporary file.
7. Verify the file yourself on the HP, including its name, size and contents where practical. The viewer resumes mirroring automatically after the receiver finishes; use Dismiss to hide its summary.

Transfer **one file per LXRECV invocation**, maximum 8 MiB. DOS-compatible 8.3 filenames only. Transfer goes into the HP's current directory. No remote directory creation, file timestamps or HP-to-viewer file transfer are supported.

Use Cancel in the viewer or Esc on the HP to interrupt a transfer. In case of connection failure, check the HP and press Esc if necessary. A missing final acknowledgement can mean the file was committed: inspect the target rather than assuming success or failure. Interrupted power or disk failure can leave `LXRECV.$$$`; inspect any stale temporary file before deleting it. If files are important, keep their original copies and verify the result independently.

If repeated retries or burst timeouts occur, try 128 or 64 bytes instead of 256. Frequent CRC or sequence errors may indicate a cable, connection, receive, or timing problem. If the HP is slow or unstable, switch to a lower transmitter budget before further tests.

CRC detects corruption of received file data; it is not cryptographic security and does not provide verification from disk readback. File transfers are over the connected serial cable, not a network.

On Android, the system document picker grants the viewer access to the selected source file. LXView itself requests no broad storage, location or internet permission. A cloud document provider may download a file if you explicitly select it.

