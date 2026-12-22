# Threat Model

Treat bytes, names, companions and destinations as untrusted. Assume trusted local directories, Windows, RNG and libraries. Detect corruption before publication. A bearer of both portable files can decrypt or substitute a valid pair. Passwords permit offline guessing. DPAPI depends on the user profile.

Same-user malware, local administrators, snapshots, crash dumps, malicious drivers and storage rollback remain outside the boundary. Python cannot guarantee erasure. Keep originals until an independent restore. Never automatically delete an orphan.
