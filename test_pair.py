import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from pair import BLOCK, encrypt, decrypt, inspect_pair, dynamic

BASE = Path(__file__).resolve().parent


def digest(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").digest()


class PairTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.src, self.data, self.key, self.out = (
            self.root / n for n in ("sample-\u2605.bin", "a.ddc", "a.ddk", "restored.bin"))
        self.src.write_bytes(os.urandom(7777))
        encrypt(self.src, self.data, self.key)

    def test_correct(self):
        decrypt(self.data, self.key, self.out)
        self.assertEqual(digest(self.src), digest(self.out))

    def test_randomized(self):
        a, b = self.root / "b.ddc", self.root / "b.ddk"
        encrypt(self.src, a, b)
        self.assertNotEqual(a.read_bytes()[60:], self.data.read_bytes()[60:])
        self.assertNotEqual(b.read_bytes()[20:], self.key.read_bytes()[20:])
        self.assertNotEqual(b.read_bytes()[4:20], self.key.read_bytes()[4:20])

    def test_wrong_secret_same_id(self):
        self.key.write_bytes(self.key.read_bytes()[:20] + os.urandom(32))
        with self.assertRaises(ValueError):
            decrypt(self.data, self.key, self.out)
        self.assertFalse(self.out.exists())

    def test_cross(self):
        a, b = self.root / "b.ddc", self.root / "b.ddk"
        encrypt(self.src, a, b)
        for x, y in [(a, self.key), (self.data, b)]:
            with self.assertRaises(ValueError):
                decrypt(x, y, self.out)

    def test_tamper(self):
        raw = self.data.read_bytes()
        for i in (0, 21, 34, 60, len(raw)-1):
            self.data.write_bytes(raw[:i] + bytes([raw[i] ^ 1]) + raw[i+1:])
            with self.assertRaises(ValueError):
                decrypt(self.data, self.key, self.out)
            self.assertFalse(self.out.exists())
        for corrupt in (raw[:-1], raw+b"x"):
            self.data.write_bytes(corrupt)
            with self.assertRaises(ValueError):
                decrypt(self.data, self.key, self.out)

    def test_boundary_and_reorder(self):
        for n in (0, 1, BLOCK, 2*BLOCK, 2*BLOCK+1):
            a, b, c = (self.root / f"{n}.{suffix}" for suffix in ("ddc", "ddk", "out"))
            self.src.write_bytes(os.urandom(n))
            encrypt(self.src, a, b)
            decrypt(a, b, c)
            self.assertEqual(digest(c), digest(self.src))
            if n == 2*BLOCK:
                raw = a.read_bytes()
                a.write_bytes(raw[:60]+raw[76+BLOCK:]+raw[60:76+BLOCK])
                with self.assertRaises(ValueError):
                    decrypt(a, b, self.out)

    def test_migration_offline_restart(self):
        with tempfile.TemporaryDirectory(dir=BASE) as folder:
            moved = Path(folder)/"moved.ddc"
            shutil.copyfile(self.data, moved)
            key = self.root/"separate.ddk"
            shutil.copyfile(self.key, key)
            print("Volumes:", moved.drive, key.drive)
            subprocess.run([sys.executable, "-c",
                "import sys; from pair import decrypt\n"
                "def audit(event,args):\n"
                " if event.startswith('socket.'): raise RuntimeError('offline')\n"
                "sys.addaudithook(audit); decrypt(*sys.argv[1:])", moved, key, self.out],
                check=True, cwd=BASE)
            self.assertEqual(digest(self.out), digest(self.src))

    def test_clock(self):
        seed = inspect_pair(self.data, self.key)
        for t in (1700000000, 1700086400, 1600000000, 1):
            with patch("pair.time.time_ns", return_value=t*10**9):
                self.assertEqual(dynamic(seed), dynamic(inspect_pair(self.data, self.key), t*10**9))
                decrypt(self.data, self.key, self.root/str(t))

    def test_dynamic(self):
        seed = inspect_pair(self.data, self.key)
        self.assertEqual(dynamic(seed, 0), dynamic(seed, 9999999))
        states = [dynamic(seed, i*10000000) for i in range(100)]
        self.assertEqual({len(s[1]) for s in states}, set(range(32,129)))
        self.assertEqual(len({s[2] for s in states}), 100)
        self.assertTrue(all(len(s[2]) == 32 for s in states))
        self.assertEqual(dynamic(seed, 10**9)[0], 100)
        start = time.perf_counter()
        for i in range(100000):
            dynamic(seed, i*10000000)
        print("100k dynamic states seconds:", round(time.perf_counter()-start, 4))

    def test_interrupt(self):
        def fail(p):
            raise InterruptedError()
        a, b = self.root / "b.ddc", self.root / "b.ddk"
        with self.assertRaises(InterruptedError):
            encrypt(self.src, a, b, fail)
        self.assertFalse(a.exists() or b.exists() or list(self.root.glob("*.part")))

    def test_crash(self):
        a, b = self.root / "b.ddc", self.root / "b.ddk"
        result = subprocess.run([sys.executable, "-c",
            "from pair import *;import sys;encrypt(*sys.argv[1:],progress=lambda n:os._exit(27))",
            self.src, a, b], cwd=BASE)
        self.assertEqual(result.returncode, 27)
        self.assertFalse(a.exists() or b.exists())
        encrypt(self.src, a, b)
        decrypt(a, b, self.out)
        self.assertEqual(digest(self.out), digest(self.src))

    def test_no_overwrite(self):
        old = digest(self.src)
        with self.assertRaises(FileExistsError):
            decrypt(self.data, self.key, self.src)
        with self.assertRaises(FileExistsError):
            encrypt(self.src, self.root/"new.ddc", self.key)
        self.assertEqual(old, digest(self.src))
        self.assertFalse((self.root/"new.ddc").exists())

    def test_large(self):
        a, b = self.root / "large.ddc", self.root / "large.ddk"
        with self.src.open("wb") as f:
            for _ in range(512):
                f.write(os.urandom(BLOCK))
        start = time.perf_counter()
        encrypt(self.src, a, b)
        middle = time.perf_counter()
        decrypt(a, b, self.out)
        end = time.perf_counter()
        self.assertEqual(digest(self.src), digest(self.out))
        print(f"512 MiB encrypt {middle-start:.3f}s decrypt {end-middle:.3f}s")

    def test_qrng(self):
        a, b = self.root / "x.ddc", self.root / "x.ddk"
        with self.assertRaises(ValueError):
            encrypt(self.src, a, b, extra_entropy=lambda n: b"bad")
        encrypt(self.src, a, b, extra_entropy=os.urandom)
        decrypt(a, b, self.out)
        self.assertEqual(digest(self.src), digest(self.out))

    def test_second_publish_failure(self):
        a, b = self.root / "x.ddc", self.root / "x.ddk"
        rename = os.rename
        def publish(src, dest):
            if dest == a:
                raise OSError("simulated disconnect")
            rename(src, dest)
        with patch("pair.os.rename", side_effect=publish), self.assertRaises(OSError):
            encrypt(self.src, a, b)
        self.assertFalse(a.exists())
        self.assertTrue(b.exists())
        self.assertFalse(list(self.root.glob("*.part")))
        self.assertEqual(self.src.stat().st_size, 7777)
