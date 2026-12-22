# 3.1.0 local verification

Windows 11 build 26200, Python 3.12.14, synthetic test data. Not independently security audited.

| Evidence | Result |
| --- | --- |
| Baseline and candidate | 54 original tests passed. Candidate build passed 74 tests before packaging. Two additional filesystem tests brought the final run to 76 passed in 26.082 s. |
| Compatibility | Four pre-edit samples restored repeatedly. tools/compatibility.py compared 3.0.0 and 3.1 in both directions for DDC2 and three DDC3 modes, including same-user DPAPI. |
| Primitives | AES-256-GCM empty input, RFC 5869 A.1, RFC 4231 case 1 and [RFC 9106 section 5.3](https://www.rfc-editor.org/rfc/rfc9106.html#section-5.3) passed. Exact lengths, tag corruption, truncation, append and block swaps rejected. |
| Storage | Tested real Windows ACL and handle behavior, symlink, junction, conflicting targets, cancellation and forced subprocess exits. Junction creation initially failed in a restricted sandbox and succeeded on the Windows host. Simulated sync failures for disk full and permission denial. Recovery rejected corrupt pending files. |
| Property tests | Three deterministic Hypothesis properties, up to 500 examples each, checked surplus record bytes, envelope modes and lengths, and invalid physical lengths. No failures. No coverage-guided or extended fuzzing campaign. |
| Performance | One local run, DDC3 portable 32 MiB 0.156 s encrypt and 0.146 s restore. Legacy DDC2 512 MiB 2.295 s each. 100000 dynamic states in 1.0928 s. Results include local caching and are not guarantees. |
| Desktop | Packaged self-test returned zero. Offscreen Qt walkthrough completed 24 checkpoints across eight pages and eight languages. Raw portable protection correctly showed WARNING. No manual visual certification. |
| Supply chain | Ruff F/E9, Bandit medium and higher, pip-audit 2.10.0 on explicitly pinned runtime/build packages passed locally. Trusted checked-in TS parsing is exempted from B314 in one test. No wheel hash lock or complete native binary inventory. Version scans are time-limited. |
| Candidate | SHA-256 b48bbc15c0f93c2aa7c81fff5124bdfee3be8bfe8210effd2d7fc8f5816f1bb4. Manifest verification passed. Release verification rejected unsigned output. Positive signing path not tested. |

## Residual risks and DDC4

No physical power cut, separate Windows account, untrusted driver, actual disk exhaustion or TPM test. No secure erase, guaranteed directory durability or two-volume atomicity. Closing the delete-disposition gap, pinning ancestor directories and crash-state reconciliation need further work. Recovery after key publication requires both valid files. Keep trusted backups. A same-user process may still interfere. Portable raw copies are bearer secrets. No revocation, anti-rollback or protection from a compromised runtime.

For DDC4 separately review a versioned key-slot design, independently authenticated immutable content descriptors, explicit per-key usage budgets and hardware recovery. Specify migration and downgrade handling with independent vectors before changing any format.
