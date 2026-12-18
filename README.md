# DualDynamicCipher

Encrypt a file on Windows and restore it offline on another PC. Each encryption creates a portable pair — an encrypted file (`.ddc`) and its matching key (`.ddk`). No account or network connection is needed.

**[Download DualDynamicCipher.exe for Windows x64](https://github.com/JuanShogan/DualDynamicCipher/releases/download/v2.0.0/DualDynamicCipher.exe)** · v2.0.0 · 40.3 MiB · No Python installation required

[Release notes](https://github.com/JuanShogan/DualDynamicCipher/releases/tag/v2.0.0) · [SHA-256 checksum](https://github.com/JuanShogan/DualDynamicCipher/releases/download/v2.0.0/DualDynamicCipher.exe.sha256) · [How it works](#how-the-dual-dynamic-design-works) · [Build from source](#run-from-source)

> [!IMPORTANT]
> **Keep the key private and back it up separately.** The `.ddk` contains the full, unencrypted master secret. Anyone with both files can decrypt them. If you lose the key, the app cannot recover the encrypted copy. The project has not undergone an independent security audit.

## Quick start

The Windows executable is unsigned. Download it from the release link above. To check the file, open PowerShell in your download folder and compare the result below with the [published checksum](https://github.com/JuanShogan/DualDynamicCipher/releases/download/v2.0.0/DualDynamicCipher.exe.sha256).

```powershell
(Get-FileHash .\DualDynamicCipher.exe -Algorithm SHA256).Hash
```

Double-click `DualDynamicCipher.exe`. Try the steps below with a disposable file first. The screenshots show the Windows app processing a generated ZIP archive. The same steps work for photos, videos, documents and other binary files.

### 1. Encrypt a file

1. On **Encrypt**, drag `Project.zip` into **Original file** or click **Browse**.
2. Use the two **Save as** buttons to choose where each output goes. Both default to the original folder. For sensitive data, put the key on a separate, protected drive.
3. Click **Encrypt and create key**, confirm all three paths and wait for **Both files created**. The app keeps the original and refuses to overwrite existing files.

![Encrypt tab showing Project.zip and the two completed outputs in separate folders](docs/screenshots/encrypt.png)

| File | What to do with it |
| --- | --- |
| `Project.zip` | Keep this readable original until you have verified recovery. |
| `Project.zip.ddc` | Store or transfer the encrypted copy. Its default filename reveals the original name. |
| `Project.zip.ddk` | Protect the key separately. Encrypting the same ZIP again produces a different pair. |

### 2. Restore and verify

1. Open **Decrypt**. The app fills in the latest pair automatically. After restarting or moving to another PC, browse to the matching `.ddc` and `.ddk` files.
2. Check for **Header verified**. This confirms the pair matches the header. The app checks the contents during decryption.
3. Choose a new destination such as `Restored\Project.zip`. If you renamed the encrypted file, supply the original extension yourself.
4. Click **Verify and decrypt**. Wait for **All chunks verified**, then open the restored file.

![Decrypt tab after all chunks were verified and Project.zip was restored](docs/screenshots/decrypt.png)

For a byte-for-byte check, run this in PowerShell from the folder containing the example directories. A successful comparison returns `True`.

```powershell
$original = Get-FileHash .\Documents\Project.zip
$restored = Get-FileHash .\Restored\Project.zip
$original.Hash -eq $restored.Hash
```

### 3. Inspect the live monitor

With a matching pair loaded, select **Monitor**. Watch the round number, lock length and lock value change. The lower panel shows the application's CPU usage and working set. The key stays hidden. You never need to copy the displayed lock to decrypt a file.

![Monitor tab showing a verified header, logical round, 39-character lock, CPU usage and memory](docs/screenshots/monitor.png)

## How the dual dynamic design works

**File encryption** and **the live monitor** use separate keys. Only the monitor depends on the clock.

| Component | How it works |
| --- | --- |
| File pairing | Each encryption draws a fresh 128-bit file identifier and 256-bit master secret from the operating system. HKDF-SHA-256 derives separate keys for the header, file contents and monitor. |
| Data protection | HMAC-SHA-256 authenticates the header. AES-256-GCM authenticates and encrypts each 1 MiB chunk with a unique index under the file key. The reader checks the expected length and chunk order. |
| Dynamic round key | Every 10 ms of Unix time identifies a new logical round. HMAC-SHA-256 combines the monitor key and round number to derive a 256-bit round key. |
| Dynamic lock | The round key generates the displayed hexadecimal string. Its length cycles from 32 to 128 characters. The display samples about every 50 ms, so it skips some of the 100 logical rounds per second. |

The two dynamic values stay synchronized because the lock derives from the same round key. **Neither file changes while the app is closed.** When reopened, the monitor calculates the current round directly. Clock differences can change the displayed lock, and clock rollback can repeat it. Neither affects recovery. The lock provides no expiry, revocation or additional protection against someone who has both files.

Read the [DDC2 file format and security model](ARCHITECTURE.md) for the exact key derivation, nonce layout and failure handling.

## Troubleshooting

| Symptom | Next step |
| --- | --- |
| Pair check failed | Check that both files came from the same encryption operation, even if their names match. |
| Authentication failed | Preserve both inputs and try a known-good backup. A valid header alone cannot rule out damaged content. |
| Destination already exists | Choose a new output filename. |
| A drive disconnected during processing | Keep the original and retry with new filenames. The two outputs are committed separately. A lone key or sensitive temporary file may remain. Inspect temporary files only after the app exits. |

## Run from source

Install 64-bit Python 3.12 on Windows with the Python launcher. Clone the repository and start the application from PowerShell.

```powershell
git clone https://github.com/JuanShogan/DualDynamicCipher.git
cd DualDynamicCipher
.\start.bat
```

The launcher creates a local virtual environment and installs dependencies on first use. That step needs access to a Python package index. Once installed, file operations need no network connection.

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
