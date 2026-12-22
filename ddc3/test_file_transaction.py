from unittest import TestCase
from tempfile import TemporaryDirectory
from pathlib import Path
from . import file_operations as files


class Transaction(TestCase):
    def test_trailing_bytes(self) -> None:
        with TemporaryDirectory() as t:
            with self.assertRaises(OSError), files.stage(Path(t)/"out") as f:
                f.write(b"test")
                f.seek(0)
            self.assertFalse(list(Path(t).iterdir()))
