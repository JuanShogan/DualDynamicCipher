# DDC3 version 1 wire format

All integers are unsigned big-endian. Readers MUST reject unsupported versions, modes, oversized fields, failed authentication, truncated or trailing bytes. All tags are 16 bytes for AES-256-GCM and 32 bytes for HMAC-SHA-256. Machine time is used only for monitoring.

## File layout

1. Prefix P = ASCII DDC3, version u8 = 1, mode u8 (1 password, 2 Windows, 3 portable), random 16-byte UID.
2. Header H = P || u16 envelope size (0..4096) || envelope. Follow with HMAC-SHA-256(K(header), H).
3. M = 1040 bytes AES-GCM output under K(meta), nonce 12 zero bytes, AAD H. Plaintext is u64 byte length, u16 byte count of UTF-8 basename, basename, zero fill to 1024 bytes. Reject unsafe Windows names, separators, alternate streams and nonzero fill. Outputs default to UID-based names for ciphertext and keys.
4. One or more 1 MiB encrypted blocks, including at least one for empty input. Pad the final plaintext block with zeros. Block count = max(1, ceil(length / 1048576)). Each block uses AES-GCM under K(data), 12-byte index starting at zero as nonce, AAD H || M || nonce. The final partial length is private, but the padded block count is visible. Verify exact physical size and padding. Never publish plaintext before every tag passes.

Each encryption draws a fresh 32-byte master secret S and UID independently from the OS. K(role) is HKDF-SHA-256(S, salt=UID, info=ASCII DDC3/ followed by role, output=32). Roles are header, meta, data, monitor. Never reuse S and UID. Data and metadata use distinct keys.

## Key envelopes

Mode 1 uses salt[16] || nonce[12] || AES-GCM(S, AAD=P) with independent random salt and nonce. Argon2id v19 over exact UTF-8 password, 65536 KiB, 3 passes, 4 lanes, 32 bytes, no normalization. Mode 2 uses Windows user DPAPI with P as optional entropy, UI forbidden. Mode 3 has an empty envelope and requires the companion below.

DDK3 key record = ASCII DDK3 || version 1 || protection u8 || UID || body || HMAC-SHA-256(K(record), all preceding bytes). Protection 3 stores S directly and 1 uses the mode 1 envelope with the first 22 record bytes as AAD. Standalone checks of a raw key detect accidental damage only. Matching the file header is mandatory. IDs are public. Password-wrapping a backup does not revoke the original raw key.

## Compatibility

DDC2 dispatches to the unchanged pair.read_pair and pair.transform with the original DDK2. DDC2 contains no filename. Restore to a new user-selected name. All monitoring uses pair.dynamic with its original 10 ms slots and 32–128 characters. K(monitor) supplies the seed after a DDC3 operation. The initial process-only seed has no association with a file. Monitoring grants no access control.

## Application policy

New password envelopes, including protected copies, require at least 12 characters and reject all-whitespace passwords. The reader preserves compatibility with previously accepted nonempty passwords. Raw portable records are distinct from password records. Direction-changing controls in basenames are rejected to avoid misleading file extensions. Wire layout and derivation parameters are unchanged.
