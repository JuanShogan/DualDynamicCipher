# DualDynamicCipher 3.1

**English** · [简体中文](docs/i18n/README.zh_CN.md) · [日本語](docs/i18n/README.ja_JP.md) · [한국어](docs/i18n/README.ko_KR.md) · [Français](docs/i18n/README.fr_FR.md) · [Deutsch](docs/i18n/README.de_DE.md) · [Español](docs/i18n/README.es_ES.md) · [Русский](docs/i18n/README.ru_RU.md)

Encrypt files offline on Windows. Protect each file with a passphrase, your Windows profile, or a separate portable key. DDC3 keeps the original in place and can also restore existing DDC2 file pairs.

3.1 verifies key backups and checks rotated files before saving them. Security Center now checks Argon2id and dependency versions. [3.1.0](RELEASE_NOTES.md) · [PR #2](docs/PR2_SECURITY_REVIEW.md)

**[Download DualDynamicCipher 3.1.0 for Windows x64](https://github.com/JuanShogan/DualDynamicCipher/releases/download/v3.1.0/DualDynamicCipher-3.1.0.exe)** · [SBOM](https://github.com/JuanShogan/DualDynamicCipher/releases/download/v3.1.0/sbom.json) · [SHA-256](https://github.com/JuanShogan/DualDynamicCipher/releases/download/v3.1.0/DualDynamicCipher-3.1.0.exe.sha256) · [Release notes](https://github.com/JuanShogan/DualDynamicCipher/releases/tag/v3.1.0) · [v3.0.0](https://github.com/JuanShogan/DualDynamicCipher/releases/tag/v3.0.0) · [v2.0.0](https://github.com/JuanShogan/DualDynamicCipher/releases/tag/v2.0.0)

![The Windows dashboard showing the current logical round, lock length, process measurements and authentication status](docs/screenshots/v3.1/home.png)

## Start with a test file

The standalone EXE is unsigned and needs no Python installation. Save the Windows EXE and its SHA-256 file in the same folder. The SBOM lists software dependencies and is optional for this check. Open PowerShell in the download folder and run the following commands.

```powershell
$exe = '.\DualDynamicCipher-3.1.0.exe'
$expected = (Get-Content "$exe.sha256" -Raw).Split(' ')[0]
(Get-FileHash $exe -Algorithm SHA256).Hash -eq $expected
```

If the result is `False`, stop and check the download. A matching digest confirms the file matches the checksum. It does not identify the publisher.

1. Run the EXE. In **Settings**, choose your language if you want to override the system default.
2. Open **Encrypt** and drop one or more files into the list. Select an existing local NTFS output folder and a protection mode below. Confirm the batch.
3. Open **Decrypt** and load a resulting `.ddc`. Supply the required password or key. Choose a separate output folder to avoid a filename collision.
4. Verify the restored content against your original before relying on the encrypted copy. The app refuses to overwrite existing files.

| Mode | What to keep | Important limitation |
| --- | --- | --- |
| Password Protected | The encrypted file and a unique passphrase of at least 12 characters | There is no password reset. |
| Windows Protected | The encrypted file and access to the original Windows profile | Losing the DPAPI profile can mean losing access. |
| Portable Key | The encrypted file and the matching `.ddk`, stored separately | Anyone holding both raw files can decrypt them. |

The screenshots below follow a generated sample through the English Windows app. Portable mode uses a random identifier for the two output names. DDC3 restores the original filename by default.

| Encrypt | Decrypt |
| --- | --- |
| ![Encrypting sample.bin with a separate portable key folder](docs/screenshots/v3.1/encrypt.png) | ![Restoring the matching portable file pair](docs/screenshots/v3.1/decrypt.png) |

## Keys and recovery

Use **Key Vault** to verify a DDK3 record, export a backup or wrap a copy with a password. **Protecting a copy leaves the original raw key valid.** Security Center warns about this exposure in portable mode.

If a drive disconnects after the key is saved, select the matching `.ddc.pending` and key in **Decrypt**, then choose **Recover pending pair**. Recovery authenticates all chunks before renaming the file. If there is no usable key, retry from your retained original.

| Key Vault | Security Center |
| --- | --- |
| ![Verifying a generated portable key by its public ID](docs/screenshots/v3.1/vault.png) | ![Diagnostic results including the portable key warning](docs/screenshots/v3.1/security.png) |

## What changes every 10 milliseconds?

The **Dual Dynamic** monitor computes a logical round from the system clock and derives a 256-bit round key using HMAC-SHA-256. That key generates a lock whose length cycles from 32 to 128 characters. The app displays only the length and samples roughly every 50 ms. Clock changes can repeat or skip rounds. Stored files stay unchanged and decryption does not depend on the clock.

File encryption uses a fresh secret and identifier per file. HKDF-SHA-256 separates keys for header authentication, encrypted metadata, content and monitoring. AES-256-GCM protects each indexed 1 MiB chunk. Padding hides the exact length while exposing the block count. Password mode uses Argon2id to derive the wrapping key.

<details>
<summary>More screenshots from the Windows walkthrough</summary>

![Dual Dynamic monitoring history](docs/screenshots/v3.1/dynamic.png)
![Language settings](docs/screenshots/v3.1/settings.png)
![About DualDynamicCipher 3.1.0](docs/screenshots/v3.1/about.png)

</details>

## Compatibility and development

To recover a DDC2 file, select the original `.ddc` and `.ddk` on **Decrypt** and supply the desired output name. DDC2 cannot read DDC3. The root-level `app.py` and `start.bat` remain the DDC2 entry points. Use the **ddc3** scripts for version 3.

```powershell
git clone https://github.com/JuanShogan/DualDynamicCipher.git
cd DualDynamicCipher
.\ddc3\install.bat
.\ddc3\start.bat
```

Building from source requires Windows and Python 3.12. Run `.\ddc3\test.bat` for the full suite or `.\ddc3\build.bat` to test, package and verify the EXE. For an isolated demonstration, run `.\DualDynamicCipher-3.1.0.exe --walkthrough` from a writable folder containing the EXE.

This project has not undergone an independent security audit. Use trusted local directories. Keep backups and read the [security review](SECURITY_DDC3.md) before using sensitive data.

[User guide](README_DDC3.md) · [DDC3 format](DDC3_FORMAT.md) · [DDC2 compatibility](DDC2_COMPATIBILITY.md) · [DDC2 format](ARCHITECTURE.md) · [Changelog](CHANGELOG_DDC3.md) · [MIT license](LICENSE)
