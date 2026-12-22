# Cryptographic Design

See [wire rules](../DDC3_FORMAT.md). Each encryption draws a fresh OS master and UID. HKDF-SHA-256 under DDC3/ separates header and record HMAC keys, metadata and data AES keys and monitor seed. Metadata uses nonce zero and header AAD. Data starts at zero under a distinct key with header, encrypted metadata and index as AAD. Changing the header requires full re-encryption.

Argon2id v19 uses exact UTF-8, 65536 KiB, 3 passes, 4 lanes and 32 output bytes. KEK wrapping binds the prefix. DPAPI uses prefix entropy. Raw DDK3 contains the master. Protecting a copy cannot revoke it. Monitoring never grants access.
