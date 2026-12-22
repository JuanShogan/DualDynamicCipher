from unittest import TestCase
from tempfile import TemporaryDirectory
from pathlib import Path
from .storage.file_validator import verify_handle
import win32file as wf


class Validation(TestCase):
    def test_handle_mismatch(self) -> None:
        with TemporaryDirectory() as t:
            p=Path(t)/"sample"
            p.touch()
            h=wf.CreateFile(str(p),0x80000000,1,None,3,0,None)
            try:
                with self.assertRaises(ValueError):
                    verify_handle(h,p.with_name("other"))
            finally:
                h.Close()

    def test_junction(self) -> None:
        import _winapi
        from .windows_io import local
        with TemporaryDirectory() as t:
            target,alias=Path(t)/"dir",Path(t)/"alias"
            target.mkdir()
            _winapi.CreateJunction(str(target),str(alias))
            with self.assertRaises(ValueError):
                local(alias/"sample")

    def test_symlink(self) -> None:
        from .windows_io import local
        with TemporaryDirectory() as t:
            target,alias=Path(t)/"file",Path(t)/"alias"
            target.touch()
            try:
                alias.symlink_to(target)
            except OSError as exc:
                if exc.winerror==1314:
                    self.skipTest("Windows symlink privilege unavailable")
                raise
            with self.assertRaises(ValueError):
                local(alias)

    def test_dos_alias(self) -> None:
        import win32api
        from .windows_io import local, source
        with TemporaryDirectory() as t:
            folder = Path(t)/"long temporary folder"
            folder.mkdir()
            sample = folder/"public sample.txt"
            sample.write_bytes(b"test")
            alias = Path(win32api.GetShortPathName(str(folder)))
            self.assertEqual(local(alias/"output"),Path(win32api.GetLongPathName(str(folder)))/"output")
            with source(alias/sample.name) as stream:
                self.assertEqual(stream.read(),b"test")
