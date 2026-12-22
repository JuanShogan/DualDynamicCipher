"""Windows-only regression checks for review findings. All inputs are synthetic."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from . import file_operations as files, key_manager as km
from .metadata import safe
from .windows_io import local


class ReviewTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.src = self.root / "test.bin"
        self.src.write_bytes(b"test" * 64)
        self.out = self.root / "out"

    def test_late_collision_preserves_competing_destination(self):
        with self.assertRaises(FileExistsError):
            with files.stage(self.out) as stream:
                stream.write(b"private staging")
                self.out.write_bytes(b"existing")
        self.assertEqual(self.out.read_bytes(), b"existing")
        self.assertFalse(list(self.root.glob("*.part")))

    def test_failed_key_publish_cleans_owned_pending_only(self):
        def fail(key, raw, *, published):
            key.write_bytes(b"unrelated")
            raise FileExistsError()
        with patch.object(files, "write", side_effect=fail), self.assertRaises(FileExistsError):
            files.encrypt(self.src, self.root, 3)
        self.assertEqual(next(self.root.glob("*.ddk")).read_bytes(), b"unrelated")
        self.assertFalse(list(self.root.glob("*.pending")))
        self.assertFalse(list(self.root.glob("*.part")))

    def test_failed_single_rename_rearms_cleanup(self):
        with patch.object(files, "rename_open", side_effect=PermissionError()), self.assertRaises(PermissionError):
            files.write(self.out, b"private")
        self.assertEqual(list(self.root.iterdir()), [self.src])

    def test_crash_after_key_commit_then_recovery(self):
        script = """
import os, sys
from ddc3 import file_operations as f
original = f.rename_open
def publish(stream, dest):
    if dest.suffix == '.ddc':
        os._exit(41)
    original(stream, dest)
f.rename_open = publish
f.encrypt(sys.argv[1],sys.argv[2],3)
"""
        proc = subprocess.run([sys.executable,"-c",script,self.src,self.root])
        self.assertEqual(proc.returncode,41)
        pending = next(self.root.glob("*.pending"))
        key = next(self.root.glob("*.ddk"))
        self.assertFalse(pending.with_suffix("").exists())
        actual = files.recover(pending,key)
        restored,_ = files.decrypt(actual,self.root,key,name="out")
        self.assertEqual(restored.read_bytes(),self.src.read_bytes())

    def test_recovery_refuses_conflict_and_corruption(self):
        data,key,_ = files.encrypt(self.src,self.root,3)
        pending = data.with_suffix(".ddc.pending")
        pending.write_bytes(data.read_bytes())
        with self.assertRaises(FileExistsError):
            files.recover(pending,key)
        self.assertEqual(data.read_bytes(),pending.read_bytes())
        other = self.root/"other.ddc.pending"
        other.write_bytes(pending.read_bytes()[:-1])
        with self.assertRaises(ValueError):
            files.recover(other,key)
        self.assertFalse(other.with_suffix("").exists())
        self.assertTrue(other.exists())

    def test_untrusted_paths(self):
        for path in ("NUL", "out:stream", "COM1.txt", "file. ", "C:relative", "../up",
                     r"\\server\share\sample", r"\\?\C:\file"):
            with self.subTest(path=path), self.assertRaises(ValueError):
                local(path)
        with self.assertRaises(ValueError):
            safe("sample\u202e.txt")

    def test_password_creation_policy(self):
        for bad in ("","short"," "*16):
            with self.assertRaises(km.Fault):
                km.record(bytes(16),bytes(32),bad)
            with self.assertRaises(km.Fault):
                files.encrypt(self.src,self.root,1,bad)
        self.assertFalse(list(self.root.glob("*.part")))
        self.assertFalse(list(self.root.glob("*.ddc")))

    def test_header_lengths_rejected_before_unwrapping(self):
        d,_,_=files.encrypt(self.src,self.root,1,"temporary test phrase")
        raw=d.read_bytes()
        for n in (0,1,75,77,4097):
            d.write_bytes(raw[:22]+n.to_bytes(2,"big")+raw[24:])
            with patch.object(km,"unwrap") as unwrap, self.assertRaises(ValueError):
                files.decrypt(d,self.root,name="out")
            unwrap.assert_not_called()
        self.assertFalse(self.out.exists())

    def test_windows_blob_corruption(self):
        d,_,_=files.encrypt(self.src,self.root,2)
        value=bytearray(d.read_bytes())
        value[24]^=1
        d.write_bytes(value)
        with self.assertRaises(km.Fault):
            files.decrypt(d,self.root,name="out")
        self.assertFalse(self.out.exists())

    def test_wrong_key_record_lengths(self):
        for mode,n in ((1,32),(3,76)):
            self.out.write_bytes(b"DDK3\x01"+bytes([mode])+bytes(16+n+32))
            with patch.object(km,"unwrap") as unwrap, self.assertRaises(km.Fault):
                km.load(self.out)
            unwrap.assert_not_called()

    def test_cancel_during_restore(self):
        def cancel(_):
            raise InterruptedError()
        d,key,_=files.encrypt(self.src,self.root,3)
        with self.assertRaises(InterruptedError):
            files.decrypt(d,self.root,key,name="out",progress=cancel)
        self.assertFalse(self.out.exists())
        self.assertFalse(list(self.root.glob("*.part")))
        self.assertTrue(d.exists() and key.exists())
