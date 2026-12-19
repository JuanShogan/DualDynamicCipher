import hashlib
from pathlib import Path

exe = Path("dist/DualDynamicCipher-3.0.0.exe")
with exe.open("rb") as f:
    digest = hashlib.file_digest(f,"sha256").hexdigest()
exe.with_suffix(".exe.sha256").write_text(digest+"  "+exe.name+"\n", encoding="ascii")
print(digest)
