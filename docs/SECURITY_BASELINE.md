# Security Baseline

Confirmed at 5bad0b7 (package matches v3.0.0). Windows baseline passed 54 tests in 32.016 s. Not independently security audited.

Root app uses pair directly. The demo and legacy UI use the separate clock-driven DDC1 Vault. DDC3 launcher → Window.submit → Job.execute → file_operations → ddc3_format or pair. Inputs deny write/delete sharing. Staging checks a protected DACL, arms deletion, flushes and syncs before a no-replace handle rename. Job maps exceptions to codes and clears submitted fields. Only the monitoring seed returns to the dashboard.

Confirmed issues to fix and retest include the DDC2 key path reopen, late physical length validation, unchecked backup writes and missing dependency diagnostics. Review subsequent fixes in SECURITY_CHANGELOG.md. Unknowns include real power failure and hostile ancestor replacement.
