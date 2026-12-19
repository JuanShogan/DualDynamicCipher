# DDC2 and DDC3 verification

Local environment: Windows 11 x64 build 26200, CPython 3.12.14, PySide6 Essentials 6.12.1, cryptography 51.0.1, PyWin32 312, argon2-cffi 25.1.0, PyInstaller 6.22.3.

## Baseline and bridge

The initial checkout matched origin/main at 4698e27. Its executable source and tests matched tag v2.0.0 at fd8a7f4. Only README and screenshot assets differed. All 25 original tests passed before changes. The branch adds a separate ddc3 package and leaves the original source and tests intact.

The DDC3 bridge calls pair.read_pair and pair.transform from the original implementation, under new Windows staging. The public fixture in test_original_tag_vector was generated with the tagged pair.py using synthetic ascending bytes and a public literal. The bridge recovered those exact bytes and the original monitor seed. Additional generated DDC2 files of 0 bytes, 617 bytes and 32 MiB + 1 byte passed. Wrong keys and damaged content were rejected without final plaintext. The unchanged suite also includes a 512 MiB DDC2 round trip and a separate Python process with socket operations denied.

## Windows checks

- Local build gate: 54/54 tests passed, including 25 original tests, 14 DDC3 core tests, 11 security regression tests and four desktop tests.
- Additional native Windows Qt run: 4/4 desktop tests passed. Exercised 8 languages, 8 pages, 1024×680 and 1280×800 layouts, drag and drop, background cancellation, password field clearing, persistent preferences and task identity across a language change.
- Round trip for password, DPAPI and portable modes passed. Changed header, metadata, body and tags, reordered blocks, extra bytes and truncation were rejected. Recovery after a simulated second rename failure passed. A forced exit of a dedicated child while staging left no partial file in the test directory.
- The packaged executable passed --self-test on Windows. This checks all three modes, recovered bytes, seed consistency, runtime checks and catalog loading. It does not simulate a separate physical machine.
- The tests use generated samples only. The Windows Actions result is reported separately in the pull request. Do not infer remote CI success from local results.

Run ddc3/test.bat from the project root to reproduce. See SECURITY_DDC3.md for limitations.
