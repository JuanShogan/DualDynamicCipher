from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
import pair
from . import file_operations as files


class Legacy(TestCase):
    def test_single_open(self) -> None:
        with TemporaryDirectory() as folder:
            p = Path(folder)
            src, data, key = p/"sample", p/"data.ddc", p/"key.ddk"
            src.write_bytes(b"known")
            pair.encrypt(src, data, key)
            with patch.object(Path, "open", side_effect=AssertionError("reopen")):
                out, _ = files.decrypt(data, p, key)
            self.assertEqual(out.read_bytes(), b"known")
