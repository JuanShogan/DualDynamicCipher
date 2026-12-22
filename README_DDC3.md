# DualDynamicCipher 3.1.0 · Professional Security Edition

Previous stable Windows x64 release. [Download the executable](https://github.com/JuanShogan/DualDynamicCipher/releases/download/v3.0.0/DualDynamicCipher-3.0.0.exe) or follow the source instructions below. The original DDC2 application, fixtures and entry points stay intact. For DDC3 use the scripts **inside ddc3**. Start with disposable samples and keep independent originals.

## Install and run

Use trusted local directories without junctions or symlinks. Network shares, device paths, alternate streams and parent traversal are rejected. Copy portable pairs to an ordinary local folder before opening them.

Use 64-bit Python 3.12 with the Windows Python launcher, a local NTFS work area and several GiB of free space for the tests. From the repository root in PowerShell run

~~~powershell
.\ddc3\install.bat
.\ddc3\start.bat
~~~

The installer creates a repository-local .venv, installs dependencies and compiles Qt Linguist catalogs. Set DDC_PYTHON to an existing configured Python executable to use it instead when starting, testing or building. No administrator access or network services are required for file operations.

## First round trip

1. Choose Encrypt. Drop one or more sample files into the list, select an existing output folder and choose a mode. Confirm the batch. New output filenames use random identifiers. The app refuses to replace existing files. A failure stops the batch and completed files remain.
2. **Password Protected** embeds a password-wrapped secret in the ciphertext. Enter the same passphrase twice, at least 12 characters. Use a unique, randomly generated passphrase. The hint measures length only. There is no recovery password.
3. **Windows Protected** embeds a DPAPI blob tied to the current Windows profile. Profile loss may make the file unreadable. This is unsuitable for exchange between users.
4. **Portable Key** also requires a key directory. Choose a separate protected folder. Keep the matching UID.ddk private. A raw copy and the ciphertext together permit decryption. For FAT/exFAT media first create outputs on NTFS and copy the completed portable files separately. Check destination permissions. The files themselves have no DPAPI binding in this mode.
5. Open Decrypt, select a file and check the detected version and mode. Detection reads unverified header fields. Enter the password or supply the matching key, as applicable. For password-protected key backups provide both the key and its password. Choose a separate output folder or an unused basename. DDC3 restores the embedded basename by default. DDC2 requires its original raw DDK2 and defaults to restored- followed by the ciphertext stem.
6. Wait for success and compare the result to the original. Cancellation is cooperative at progress checkpoints, including during an active batch. An in-progress Argon2 call or final rename cannot be interrupted.

## Recovery and key management

If portable publication stops after key creation, load the UID.ddc.pending file and its key on Decrypt and choose Recover pending pair. Recovery authenticates the entire file before completing the rename. A pending file without the corresponding key cannot be recovered. Retain the original and retry to new outputs. Never assume a two-drive transaction is atomic.

Key Vault accepts DDK3 records. Select the key, provide its password if protected and import to verify the ID, protection and check status. The file remains in place. Export writes a byte-for-byte backup. Create protected key writes a separate password-wrapped copy of the same secret. Re-enter the current password for each action. A raw backup remains usable even after wrapping. The vault stores no catalog or usage log. DDK2 is supported only in Decrypt.

## Monitoring and diagnostics

Home uses a temporary monitor seed until a file operation supplies a file seed. The original DDC2 algorithm calculates 100 logical rounds per second. The worker samples roughly every 50 ms and the rings paint separately. Lock length is shown instead of secret material. Detailed history retains up to 60 one-second samples in memory. Clock changes can repeat rounds. Monitoring neither changes stored files nor gates decryption. The process CPU metric is normalized across logical CPUs. Sample delay measures worker-to-UI delivery.

Settings switches between eight Qt catalogs without replacing the worker, selection or task. The OS language supplies the initial choice. The only stored preference is the locale. Security Center tests runtime primitives, a sample nonce sequence, a temporary ACL and a generated DDC2 round trip. Protection checks depend on the last mode. File authentication reports the last operation. Export repeats the checks and saves JSON without passwords, file names or keys.

## Development and release gate

~~~powershell
.\ddc3\test.bat
.\ddc3\build.bat
~~~

Build recompiles catalogs, runs the complete suite, creates a single Windows executable, runs its isolated self-test and produces dist/DualDynamicCipher-3.1.0.exe.sha256. Review the separate Windows Actions job, security notes and binary licensing before any public release. Do not publish from an unreviewed branch. Use the approved tag to archive the complete source and attach the matching checksum, release notes, security statement and dependency notices.

[Format](DDC3_FORMAT.md) · [Security review](SECURITY_DDC3.md) · [Compatibility](DDC2_COMPATIBILITY.md) · [Changes](CHANGELOG_DDC3.md)

## Guided Windows walkthrough

Run the Windows executable from a writable folder in PowerShell.

~~~powershell
.\dist\DualDynamicCipher-3.1.0.exe --walkthrough
~~~

The demonstration uses the production pages and background jobs. It supplies generated paths in place of file dialogs and approves encryption only for the demonstration sample. It uses a temporary settings file and switches among all eight languages without changing the normal application preference. It also checks an intentionally incorrect password, backup and recovery with a protected key copy, security report export and a fixed DDC2 vector from the v2.0.0 tests.

When the window closes, inspect the new DDC3-review-* folder in the working directory. Successful completion writes verified.json and application screenshots. Partial screenshots alone do not indicate success. Temporary samples and keys are removed on normal exit. The screenshots show only demonstration data. Normal launch still prompts before encryption.
