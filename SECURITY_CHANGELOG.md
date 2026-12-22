# Security changes from 5bad0b7

| Component | Change and limit |
| --- | --- |
| pair / file_operations | DDC3 supplies its validated DDK2 stream. Legacy path callers remain supported. |
| crypto / ddc3_format / metadata | Frozen v1 constants, library-backed operations, role validation, public vectors and bounded framing before unwrap. Sequential indices remain per fresh master and UID. No persistent registry can detect reuse by callers of the low-level encoder. |
| windows_io / storage | Compare opened handle paths, enforce private staging, flush and check file extent, state transitions and no-replace publication. Cleanup errors propagate. Recovery reauthenticates all chunks on the handle it renames. State is in memory, pending evidence is on disk. |
| keys / key_manager | Verify records and staged backup bytes. Full rotation verifies the retained source, streams authenticated data into a new encryption and preserves original credentials. CNG/TPM is a mock-tested contract only. |
| dynamic / services / jobs | Split animation and system sampling. Move business dispatch out of QThread. Guard repeat runs, drop submitted parameters and keep secrets out of UI reports. |
| security / security_center | Public algorithm checks, version comparison and allowlisted structured report with codes. File status describes the last operation, not a continuous check. |
| CI and tools | Pin runtime/build packages, scan versions, check static errors, compare release readers, produce a Python package SBOM, manifest and executable digest. Separate signing from PR builds. |

Not independently security audited.

See the [PR 2 security review](docs/PR2_SECURITY_REVIEW.md) for rotation consent, staged verification, transaction recovery and release verification changes.
