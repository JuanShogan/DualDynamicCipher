# Refactoring Plan

0. Freeze legacy samples and run Windows tests.
1. Remove key reopen and bound parsing.
2. Centralize fixed policy and verify public vectors.
3. Validate handle paths and publication transitions.
4. Check backups and rotate only to new files.
5. Separate monitoring and diagnostic evidence.
6. Integrate services, fault injection and unsigned release gates.

Use synthetic data and rerun frozen inputs at each gate.

Sprint 1 — Use validated DDK2 streams and bound DDC3 records before key work

Sprint 2 — Freeze v1 policy and isolate library primitives with public vectors

Sprint 3 — Validate Windows handle paths and track staged publication and recovery

Sprint 4 — Verify vault backups and add opt-in streaming rotation to new files

Sprint 5 — Separate monitoring and add versioned allowlisted security diagnostics

Sprint 6 — See VERIFICATION_31.md for local test, build and release gates.
