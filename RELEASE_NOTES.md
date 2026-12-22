# DualDynamicCipher 3.1.0 Professional Security Edition

Unsigned Windows x64 release by explicit publisher exception for v3.1.0 only. Neither the EXE nor the manifest carries a publisher signature. A matching SHA-256 digest cannot establish publisher identity. Not independently security audited.

Use Python 3.12 on Windows. Run ddc3/install.bat, ddc3/test.bat and ddc3/start.bat from a new checkout. Build with ddc3/build.bat in a clean tree. Avoid using the root DDC2 launcher for DDC3 files.

- Read DDC2 and DDC3 without migration. Keep originals, keys and a verified restore.
- Verify password-protected portable copies in Key Vault. The raw original still works. Full key rotation is a separately confirmed Python API only.
- Security Center adds Argon2id and runtime dependency versions. A successful version comparison does not establish absence of vulnerabilities.
- Local Windows handle checks can reject path aliases. Use a trusted direct local path. New password protection accepts 12 through 32767 characters and rejects whitespace-only input. Old readers retain the same byte encoding.

## Standard distribution gate for subsequent releases

CI builds unsigned candidates. Run tools/verify-release.ps1 -Candidate to check local consistency only. Require reviewed code, Windows CI, a clean independent restore and an approved publisher before distribution. Use a disposable copy of the build tree, PowerShell 7, an activated build environment and the Windows SDK. The offline signing operator supplies a current-user code signing certificate thumbprint and trusted HTTPS timestamp endpoint to tools/sign-release.ps1 using -Signer and -TimestampServer. It signs the EXE, regenerates checksums and inventory and signs the manifest with detached CMS. Verify with tools/verify-release.ps1 -Signer using a separately trusted thumbprint. Do not distribute any failed or unsigned output as an official release.

See [verification evidence](docs/PR2_SECURITY_REVIEW.md) and [changes](SECURITY_CHANGELOG.md).
