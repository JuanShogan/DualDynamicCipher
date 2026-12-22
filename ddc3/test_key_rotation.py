from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from .keys.key_rotation import rotate
from . import file_operations as f


class Rotation(TestCase):
    def test_copy_and_cancel(self) -> None:
        with TemporaryDirectory() as t:
            p=Path(t)
            s=p/"input"
            s.write_bytes(bytes(1048577))
            d,k,_=f.encrypt(s,p,3)
            before=d.read_bytes()
            def cancel(n: int) -> None:
                if n>50:
                    raise InterruptedError()
            with self.assertRaises(InterruptedError):
                rotate(d,p,mode=3,key=k,confirmed=True,progress=cancel)
            self.assertEqual(set(p.iterdir()),{d,k,s})
            pw="test rotation phrase"
            new,_=rotate(d,p,mode=1,key=k,confirmed=True,new_password=pw)
            self.assertNotEqual(new,d)
            self.assertEqual(f.decrypt(new,p,password=pw,name="out")[0].read_bytes(),s.read_bytes())
            self.assertEqual(d.read_bytes(),before)
