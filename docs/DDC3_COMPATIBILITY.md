# Ddc3 Compatibility

Synthetic DDC2 and DDC3 password, current-user DPAPI and portable samples were generated before edits from 5bad0b7. Restore and compare ASCII 'public baseline 3.0' after each stage. DPAPI fixtures stay local. Also retain the public v2.0.0 test vector. No DDC3 wire changes permitted.

All four frozen inputs restored during the staged local checks. For reproducible cross-version tests, pass the absolute path of a clean checkout of 732998aa0b571005a734cfc8eb07e03588aec267 to python tools/compatibility.py. Both directions passed locally with a 1 MiB + 256 byte input. No other-account DPAPI claim.
