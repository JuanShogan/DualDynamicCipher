# DDC3 engineering review

Scope: implementation review and functional verification on Windows. No independent security audit, certification or formal proof is claimed. The design uses library implementations of AES-GCM, HMAC, HKDF, Argon2id and user DPAPI. References include [RFC 9106](https://www.rfc-editor.org/rfc/rfc9106), [RFC 5869](https://www.rfc-editor.org/rfc/rfc5869) and [Windows file disposition](https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-setfileinformationbyhandle).

| Area | Evidence | Residual risk |
| --- | --- | --- |
| Confidentiality | Independent UID and 256-bit master per encryption. Distinct HKDF roles. Metadata and final padding verified. | Block count, mode and identifier remain visible. Raw DDK3 is a bearer secret. Pair replacement cannot establish provenance. |
| Passwords | Fixed Argon2id v19 parameters and fresh salt. AES-GCM binds the prefix. UI clears secret fields when submitting. | Offline guesses remain possible. Process memory, paging, dumps and backups cannot be securely erased by Python. No global revocation. |
| File operations | Windows read sharing excludes concurrent writers. A private DACL is applied at creation and checked before writing. Temporary handles are marked for deletion until flush and sync succeed. Existing destinations are rejected. | Use local trusted directories. No guarantee against malicious same-user processes, reparse point races, faulty storage or snapshot recovery. A narrow crash window remains between clearing deletion disposition and publication. Inspect orphan .part files privately. |
| Two-file commit | Ciphertext is staged under .pending. Key publication precedes final rename. Recovery verifies every chunk. | No cross-volume atomicity. Preserve input until a successful independent restore. |
| Authentication | Header MAC, exact expected physical length, GCM metadata and indexed tags. Negative tests cover corruption, truncation, append and swaps. | Security Center PASS is limited to the named check. The environment check measures OS and Python version, not endpoint safety. A successful import of a raw key checks consistency, not provenance. |
| Monitoring | Same DDC2 round and length computation. No secret is written to reports. | Lock history is diagnostic. Both files allow decryption in raw portable mode. No time-based revocation or forward secrecy. |

Not tested: physical power cuts, removable-device ejection, alternate Windows accounts, hostile storage drivers, hardware entropy devices, installation on all supported Windows builds, full-disk hardware faults or independent language review. Disk-full and denied-write cases use injected errors. No system security settings are changed. No access restrictions are relaxed for unsupported volumes.

Before release, review dependency licenses and signatures, verify CI logs, repeat tests on clean systems, validate recovery with separate drives and accounts, and obtain independent review. Report suspected issues privately without disclosing real keys, files or passwords.
