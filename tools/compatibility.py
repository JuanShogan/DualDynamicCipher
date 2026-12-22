"""Run from the candidate tree with a separate pinned 3.0 source checkout."""
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
import sys

WRITE = """
import pair, sys
from pathlib import Path
from ddc3 import file_operations as files
p = Path(sys.argv[1])
s = p / "test.bin"
s.write_bytes(bytes(range(256))*4097)
pair.encrypt(s,p/"old.ddc",p/"old.ddk")
for mode in (1,2,3):
    files.encrypt(s,p,mode,"public fixture 123")
"""
READ = """
from pathlib import Path
import sys
from ddc3 import file_operations as files
p = Path(sys.argv[1])
items = list(p.glob("*.ddc"))
if len(items)!=4:
    raise RuntimeError("missing sample")
for d in items:
    result,_ = files.decrypt(d,p,d.with_suffix(".ddk"),"public fixture 123",d.stem)
    if result.read_bytes() != bytes(range(256))*4097:
        raise RuntimeError("restore mismatch")
"""


def main() -> None:
    old = Path(sys.argv[1]).resolve(strict=True)
    current = Path(__file__).resolve().parents[1]
    if old == current:
        raise ValueError("separate source checkout required")
    for writer,reader in ((old,current),(current,old)):
        with TemporaryDirectory() as tmp:
            for root,code in ((writer,WRITE),(reader,READ)):
                subprocess.run([sys.executable,"-E","-c",code,tmp],cwd=root,check=True)
    print("Both directions passed for DDC2 and all three DDC3 modes")


if __name__ == "__main__":
    main()
