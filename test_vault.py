import tempfile
import unittest
from unittest.mock import patch
from cryptography.exceptions import InvalidTag
from vault import Vault, Path, LIMIT, PERIOD


class Tests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.now = PERIOD * 10
        self.v = self.open()
        self.src = self.root / "test-\u2605.bin"
        self.src.write_bytes(bytes(range(256)) * 80)
        self.v.add(self.src)
        self.dest = self.root / "new.bin"

    def open(self):
        v = Vault(self.root, lambda: self.now)
        self.addCleanup(v.close)
        return v

    def test_token(self):
        t = self.v.token()
        self.assertEqual(self.v.verify(t), "Valid")
        self.assertEqual(self.v.verify(t + "a"), "Invalid")
        self.now += PERIOD
        self.assertEqual(self.v.verify(t), "Expired")
        self.assertEqual(self.v.verify("1.fake.tag"), "Invalid")
        with self.assertRaises(ValueError):
            self.v.export(self.src.name, self.dest, t)
        self.assertFalse(self.dest.exists())

    def test_rotation(self):
        seq = set()
        for _ in range(13):
            key, body = self.v.key, self.v.payload[-1]
            seq.add(len(self.v.lock()))
            self.now += PERIOD
            self.v.tick()
            self.assertNotEqual(key, self.v.key)
            self.assertNotEqual(body, self.v.payload[-1])
        self.assertEqual(len(seq), 13)
        self.roundtrip()

    def roundtrip(self):
        self.v.export(self.src.name, self.dest, self.v.token())
        self.assertEqual(self.dest.read_bytes(), self.src.read_bytes())

    def test_restart(self):
        t = self.v.token()
        self.v.close()
        self.v = self.open()
        self.assertEqual(t, self.v.token())
        self.v.close()
        self.now += 100 * PERIOD
        self.v = self.open()
        self.assertEqual(self.v.verify(t), "Expired")
        self.roundtrip()

    def test_interrupted(self):
        old = self.v.path.read_bytes()
        self.now += PERIOD
        with patch("vault.os.replace", side_effect=OSError), self.assertRaises(OSError):
            self.v.tick()
        self.assertEqual(old, self.v.path.read_bytes())
        self.v.close()
        (self.root / "vault.ddc.pending").write_bytes(b"partial")
        self.v = self.open()
        self.roundtrip()

    def test_corrupt(self):
        p = self.v.path
        self.v.close()
        raw = bytearray(p.read_bytes())
        raw[-1] ^= 1
        p.write_bytes(raw)
        with self.assertRaises(InvalidTag):
            self.open()
        self.assertEqual(raw, p.read_bytes())

    def test_rollback(self):
        self.now -= PERIOD
        with self.assertRaises(ValueError):
            self.v.token()

    def test_collision(self):
        with self.assertRaises(ValueError):
            self.v.add(self.src)
        self.dest.write_bytes(b"keep")
        with self.assertRaises(OSError):
            self.roundtrip()
        self.assertEqual(self.dest.read_bytes(), b"keep")

    def test_capacity(self):
        self.dest.write_bytes(b"x" * LIMIT)
        with self.assertRaises(ValueError):
            self.v.add(self.dest)

    def test_busy(self):
        with self.assertRaises(OSError):
            self.open()
