# 3.1.0 · Professional Security Edition

- Verify key backups, authenticate rotated files before publication and require explicit consent for protected-to-raw exports.
- Preserve pending ciphertext after key publication errors and reject short writes.
- Add Argon2id and dependency diagnostics, localized portable key warnings and a CycloneDX inventory.
- Preserve the DDC2 and DDC3 formats. See the [review](docs/PR2_SECURITY_REVIEW.md).

# 3.0.0 · Minimal Black Edition

- Adds a versioned DDC3 container with encrypted filenames and lengths, fixed-size padded blocks and fresh per-file secrets.
- Adds Argon2id wrapping, Windows user DPAPI and external DDK3 records with optional protected backups.
- Reads existing DDC2 pairs with the existing header reader and streaming decoder. DDC2 cannot read DDC3.
- Adds Windows ACL checks, delete-pending temporary handles, no-overwrite publication and a recovery command for interrupted portable pairs.
- Adds eight localized pages, two animated rings, live measurements, batch processing and cancellation.
- Adds known-answer checks, JSON reports, Windows CI and a build gate. No changes to v2.0.0 or its public release.
- This is an unsigned Windows x64 release. Keep originals. See SECURITY_DDC3.md for remaining limitations.
