# DDC2 file format and security model

## Pairing

Every encryption samples an independent 16-byte ID and 32-byte master secret from the operating system. An optional Python entropy callback can supply an additional 32 bytes. When enabled, SHA-256 combines the OS bytes followed by the extra bytes. No hardware entropy provider is bundled.

The key file contains the four ASCII bytes DDK2, the ID and the master secret, in that order. Its length is 52 bytes. It has no passphrase or machine binding. Copies work identically to the original.

The 28-byte data header H contains the ASCII bytes DDC2, the ID and the original byte count as an unsigned 64-bit big-endian integer. The next 32 bytes are HMAC-SHA-256 over H under the header key. The reader checks IDs, compares the MAC in constant time and checks the total expected length before processing chunks.

## Key separation and chunk authentication

[HKDF-SHA-256](https://www.rfc-editor.org/rfc/rfc5869) derives three 32-byte keys from the master secret. The salt is the ID. The ASCII info strings are `DDC2/header`, `DDC2/data` and `DDC2/monitor`.

The payload consists of consecutive 1 MiB chunks, except for the final chunk which may be shorter. Empty input produces one authenticated empty chunk. Each [AES-256-GCM](https://cryptography.io/en/latest/hazmat/primitives/aead/) operation uses the data key and a zero-based chunk index encoded in 12 big-endian bytes as the nonce. Associated data is H followed by the nonce. Each ciphertext chunk includes a 16-byte tag. Never reuse an ID and master secret to encrypt a second payload.

The format protects file bytes. It exposes the ID and size. Default names reveal the original name. Permissions, timestamps and alternate streams are not preserved. Pair verification cannot establish the sender's identity or detect replacement of both files.

## Logical rounds

Divide Unix time in nanoseconds by 10,000,000 and take the floor to obtain round T. HMAC-SHA-256 under the monitor key authenticates the ASCII prefix `verify/` followed by signed 64-bit big-endian T to derive the round key.

Compute two HMAC-SHA-256 values under the round key over the ASCII prefix `lock/` followed by a single byte, first 0 and then 1. Concatenate their lowercase hexadecimal encodings. Display the first 32 + (T mod 97) characters.

Only the monitor uses these values. The round key never replaces the AES data key. File holders can calculate any round, including past rounds. There is no forward secrecy, expiry, rollback protection or remote revocation.

## Failure handling

Each output is staged in its destination directory, flushed and synced, then renamed using Windows no-overwrite semantics. Key publication precedes ciphertext publication. The two renames are independent. A crash can leave a key without a matching ciphertext. Keep the original, check available space and retry with fresh output names.

A partial plaintext may exist in a temporary file while chunks are being verified. Exceptions normally clean up temporary files. A forced exit can leave sensitive `.ddc-*.part` files. Inspect these only after the process exits. Use trusted directories and keep source files unchanged during processing. Secure erasure of RAM, swap, backups and filesystem remnants is not guaranteed.
