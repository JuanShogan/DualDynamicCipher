# DualDynamicCipher

A Windows desktop application for encrypting individual files. Each operation creates a new encrypted file (`.ddc`) and a matching portable key (`.ddk`). The original stays in place. Decryption works offline without an account.

**Keep the key separate.** The key file contains the full, unencrypted master secret. Anyone with both files can read the contents. Losing the key means losing access to the encrypted copy. This project has not undergone an independent security audit.

## Get started

Install 64-bit Python 3.12 on Windows with the Python launcher. Clone the repository and start the application from PowerShell.

```powershell
git clone https://github.com/JuanShogan/DualDynamicCipher.git
cd DualDynamicCipher
.\start.bat
```

The launcher creates a local virtual environment and installs dependencies on first use. That step needs access to a Python package index. Once installed, file operations need no network connection.

## Try a round trip

1. On **Encrypt**, drop a test file into the original file field. Choose separate destinations for the encrypted file and key. The defaults place both next to the original.
2. Click **Encrypt and create key** and confirm the paths. Existing files are never overwritten.
3. On **Decrypt**, select the matching pair. A valid header confirms the pairing. Full verification happens during decryption.
4. Choose a new output path and click **Verify and decrypt**. If you renamed the encrypted file, supply the original extension yourself. Compare the result with your test file.

The **Monitor** tab displays a time-derived lock, round number, CPU usage and working set. Logical rounds last 10 ms. The display samples roughly every 50 ms. No background process rewrites the files. Clock changes can repeat or skip rounds without affecting decryption. The lock provides no additional access control.

## Test and build

Run these commands from the repository root after the first launch. The test suite generates temporary files, including a 512 MiB sample. Allow at least 2 GiB of free space.

```powershell
$python = '.\.venv\Scripts\python.exe'
& $python -m unittest -v
& $python app.py --self-test
& $python -m pip install pyinstaller==6.22.3
& $python -m PyInstaller DualDynamicCipher.spec
```

The build produces `dist\DualDynamicCipher.exe`. The tests exercise wrong keys, tampering, reordered blocks, interruptions, time changes, a separate offline process and Qt drag and drop. The migration test uses temporary directories that may share a volume.

## Legacy Windows vault

Run `.\start.bat --legacy` only if you need the original DDC1 vault. It uses the current Windows user's DPAPI profile and may rotate the vault when opened. Export files from that mode before encrypting them with DDC2. The two formats are incompatible. After building, `demo.bat` runs the legacy sample in a separate temporary directory.

See [the format and security notes](ARCHITECTURE.md) for details about the key schedule, recovery and failure modes.

## License

[MIT](LICENSE). Third-party dependencies retain their own licenses.
