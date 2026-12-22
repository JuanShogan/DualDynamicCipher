# PR 2 engineering security review

Reviewed the 3.1 branch at 841be31 against main at 5bad0b7 and rechecked the remediation diff. Not independently security audited.

## Scope and assurance

Followed the desktop worker through the service, authenticated readers, output staging, key backup, rotation and recovery. Reviewed the fixed crypto policy, library calls, file limits, dependency checks, CI and release verification. The Windows tests use synthetic files. This is an implementation review and functional regression suite. It provides no proof of cryptographic strength or security certification.

## Findings and remediation

| Priority | Observation | Resolution and evidence |
| --- | --- | --- |
| High | Rotation accepted a new password for output modes that ignored it. A protected input could become a raw portable pair with only general rotation consent. | Reject unused new passwords. Read actual input protection from the verified record. Require separate explicit raw export permission for password, DPAPI and password-wrapped portable inputs. Exercise all three in test_pr_review. |
| High | Successful rotation previously meant the input was authenticated and the new writes completed. Output credentials and content were not independently read back. | Authenticate the staged envelope or companion, header, metadata and all chunks. Check fresh UID and data key and compare restored bytes to the still-open original before publication. Same-length staged corruption aborts without publishing. |
| High | An exception closing an already published companion could trigger rollback of the pending ciphertext. | Mark successful key rename before close. Preserve pending data on subsequent failure. Inject a late error, recover and restore. Also test rotation interrupted at final rename. |
| Medium | Several writes accepted a short return count. A size-versus-position comparison alone cannot detect this. | Require exact counts in DDC2 transform and DDC3 header and chunk output. Short-stream tests assert failure. |
| Medium | Staging validation could fail before deletion was armed. Descriptor release depended on successful Python stream setup. | Arm deletion on the owned handle before validation. Explicitly own and close descriptors even on setup failure. Inject both failures and check absence of temporary output and sharing locks. |
| Medium | The service reported protection based on a separate preliminary open. | Obtain mode and format from authenticated input. File selection remains a preview. The service test forbids a second identification pass during restore. |
| Medium | Manifest parsing and signature verification read the path separately. | Read one byte array for JSON and CMS. Check candidate digests and rejection of unsigned artifacts. Trusted signing remains untested. |
| Test quality | Earlier AEAD negative tests changed multiple inputs at once. | Start with a passing round trip and vary key, nonce, tag or AAD independently. Check a damaged final tag in pending recovery. |

## Cryptographic compatibility

DDC2 retains its existing header, master interpretation, HKDF labels, block indices, AAD and payload layout. DDC3 v1 continues to use OS-generated 16-byte UIDs and 32-byte masters, HKDF-SHA-256 role separation, authenticated headers, fixed-size encrypted metadata and AES-256-GCM chunks with sequential 96-bit indices. The metadata key differs from the data key. Password envelopes retain exact UTF-8, Argon2id v19 with 65536 KiB, 3 passes and 4 lanes, plus prefix AAD. DPAPI retains user scope and prefix entropy. Dynamic state grants no permission to decrypt. No format migration is required.

## Operator and API notes

- Rotation creates a new file with a new UID. It retains the original and does not revoke old credentials. The API requires confirmed=True. Only a deliberate protected-to-raw transition may additionally specify allow_raw_export=True. new_password applies only to password output. Keep any portable key separately.
- Readback adds sequential I/O. It checks bytes seen on the staged handle before final sync and publication. It does not prove storage durability. Keep originals through a separate restore.
- Before companion publication, normal rollback removes the owned staging object. After companion publication, retain both the key and pending ciphertext. Use Recover pending pair on a trusted local volume. The operation verifies each tag before rename. If no matching key exists, retain the original and investigate manually.
- Run python -m unittest discover -v and python tools/compatibility.py with the path to the pinned v3.0.0 checkout. The Windows workflow repeats cross-version restores and exercises the packaged application. See the PR for run results.

## Verified results for 72ca2f3

Both jobs in [Windows CI run 50961709994](https://github.com/JuanShogan/DualDynamicCipher/actions/runs/50961709994) completed successfully. The reviewed code remained unchanged after this run for the report update.

| Check | Evidence |
| --- | --- |
| [Windows runner](https://github.com/JuanShogan/DualDynamicCipher/actions/runs/50961709994/job/157325467215) | 89 tests passed in 38.537 seconds with no skips. This includes 11 new PR regression tests. Ruff and Bandit passed their configured checks. |
| Compatibility | Both directions passed against the pinned v3.0.0 checkout for DDC2 and DDC3 password, user DPAPI and portable modes. |
| Packaged application | The build, executable self-test, eight-page and eight-language walkthrough, candidate digest verification and artifact upload succeeded. |
| [Dependency scan](https://github.com/JuanShogan/DualDynamicCipher/actions/runs/50961709994/job/157325466680) | pip-audit reported no known vulnerabilities in the pinned packages checked at run time. |
| Local Windows verification | 89 tests passed in 32.527 seconds. The packaged walkthrough completed 30 checkpoints. The release verifier rejected the unsigned executable. |

These checks cover synthetic data and the configured test environments. The release signing path remains unverified. The candidate has no distribution approval.

## Outstanding limits

No cross-volume atomicity, physical power-loss test, secure memory erasure, separate-account DPAPI test, hardware provider validation or trusted signing trial. Directory checks cannot isolate same-user malware or pin every ancestor. A crash around rename can leave a private staging object or incomplete pair. Raw key possession remains sufficient with its ciphertext. Public vectors and dependency advisories cover only the tested cases and versions. Release builds require publisher approval, signing and clean-system validation.
