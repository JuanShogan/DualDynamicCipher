from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
from unittest import TestCase
from . import file_operations as files


class Throughput(TestCase):
    def test_portable(self) -> None:
        with TemporaryDirectory() as t:
            p=Path(t)
            s=p/"sample"
            s.write_bytes(bytes(range(256))*131072)
            a=perf_counter()
            d,k,_=files.encrypt(s,p,3)
            b=perf_counter()
            restored,_=files.decrypt(d,p,k,name="out")
            c=perf_counter()
            self.assertEqual(s.read_bytes(),restored.read_bytes())
            print(f"DDC3 32 MiB portable encrypt {b-a:.3f}s decrypt {c-b:.3f}s")
