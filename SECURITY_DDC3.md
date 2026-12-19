# DDC3 engineering review

Scope: implementation review and functional verification on Windows. No independent security audit, certification or formal proof is claimed. The design uses library implementations of AES-GCM, HMAC, HKDF, Argon2id and user DPAPI. References include [RFC 9106](https://www.rfc-editor.org/rfc/rfc9106), [RFC 5869](https://www.rfc-editor.org/rfc/rfc5869) and [Windows file disposition](https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-setfileinformationbyhandle).

| Area | Evidence | Residual risk |
| --- | --- | --- |
| Confidentiality | Independent UID and 256-bit master per encryption. Distinct HKDF roles. Metadata and final padding verified. | Block count, mode and identifier remain visible. Raw DDK3 is a bearer secret. Pair replacement cannot establish provenance. |
| Passwords | Fixed Argon2id v19 parameters and fresh salt. AES-GCM binds the prefix. UI clears the secret fields used by each job when submitting. | Offline guesses remain possible. Process memory, paging, dumps and backups cannot be securely erased by Python. No global revocation. |
| File operations | Windows read sharing excludes concurrent writers. A private DACL is applied at creation and checked before writing. Temporary handles are marked for deletion until flush and sync succeed. Existing destinations are rejected. | Use local trusted directories. No guarantee against malicious same-user processes, reparse point races, faulty storage or snapshot recovery. A narrow crash window remains between clearing deletion disposition and publication. Inspect orphan .part files privately. |
| Two-file commit | Ciphertext is staged under .pending. Key publication precedes final rename. Recovery verifies every chunk. | No cross-volume atomicity. Preserve input until a successful independent restore. |
| Authentication | Header MAC, exact expected physical length, GCM metadata and indexed tags. Negative tests cover corruption, truncation, append and swaps. | Security Center PASS is limited to the named check. The environment check measures OS and Python version, not endpoint safety. A successful import of a raw key checks consistency, not provenance. |
| Monitoring | Same DDC2 round and length computation. No secret is written to reports. | Lock history is diagnostic. Both files allow decryption in raw portable mode. No time-based revocation or forward secrecy. |

Not tested: physical power cuts, removable-device ejection, alternate Windows accounts, hostile storage drivers, hardware entropy devices, installation on all supported Windows builds, full-disk hardware faults or independent language review. Disk-full and denied-write cases use injected errors. No system security settings are changed. No access restrictions are relaxed for unsupported volumes.

Before release, review dependency licenses and signatures, verify CI logs, repeat tests on clean systems, validate recovery with separate drives and accounts, and obtain independent review. Report suspected issues privately without disclosing real keys, files or passwords.


## PR #1 implementation review

Reviewed branch base 4698e27 and head 8fea3a7. Scope included the format and key APIs, DDC2 adapter, GUI jobs, extraction, recovery, packaged self-test and workflow. These priorities describe implementation risk under local file access. They are not CVSS scores.

| Priority | Finding | Change and regression evidence |
| --- | --- | --- |
| High | Publication and recovery released their input handle before renaming. Cleanup resolved paths again. A path change could detach the published object from the authenticated one. | Keep the same file handle through publication and recovery. Use [FILE_RENAME_INFO](https://learn.microsoft.com/en-us/windows/win32/api/winbase/ns-winbase-file_rename_info) without replacement. Re-arm deletion on the owned staging handle if publication fails. Late-collision and failed-publication tests preserve existing targets. |
| High | A direct key-record API caller passing an empty password could unintentionally request an unprotected record. The GUI had a separate minimum length check. | Raw output requires omission of the password argument. New password wrapping rejects short or all-whitespace values at the key layer. Decryption retains the old password encoding and acceptance rules. |
| Medium | Device paths, streams and redirection through links were insufficiently constrained. Directional text controls could disguise restored names. | Reject non-local paths, alternate streams, reserved components, reparse points and bidirectional control characters in restored names. Check the source handle type. Use trusted local NTFS directories without junctions. |
| Medium | Portable state transitions and final-rename failure were only partly tested. | Preserve the authenticated pending object after key commit. The new subprocess test forces termination after key publication, then authenticates, recovers and restores. Conflicting and corrupt pending files are not published. |
| Medium | Record length checks were not bound to protection mode at the earliest parsing point. | Validate envelope and body lengths before password processing or DPAPI. Regression tests check rejection before calling unwrap and rejection of damaged Windows envelopes. |
| Low | An unsuccessful import or failed diagnostic could leave a previous result displayed. | Clear prior state on submission. Desktop tests check the failed import removes the prior ID and protection label. |
| Build | CI used moving action tags. | Pin checkout, Python setup and artifact upload to reviewed release commit IDs. CI has read-only repository permissions. Python package integrity and a full dependency audit remain separate release checks. |

### Operational recovery

- Before the staging handle is released for rename, process termination normally triggers delete-on-close. Windows rejected rename with deletion still active in local testing. An abrupt exit during the short commit interval may leave private staging bytes. Do not redistribute a temporary directory.
- Before key publication, a crash may leave a pending ciphertext without a usable key. Restart from the retained original. After key publication, keep both files and use Recover pending pair. Recovery requires a writable local directory and delete access to the pending file. If a destination exists, preserve both and resolve the conflict manually.
- Directory path checks are point-in-time checks. This does not isolate a hostile process running as the user or pin ancestor directories. No claim of protection against storage rollback or physical power loss is made.
- DDC3 uses separate HKDF labels for data, metadata, headers, key records and monitoring. The deterministic block index is scoped to a fresh file key. A fresh per-file UID and master secret are required on every encryption. No wire format or DDC2 algorithm changes were made.
