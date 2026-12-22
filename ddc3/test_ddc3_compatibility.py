from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from . import file_operations as files, key_manager as km


class Layout(TestCase):
    def test_short_before_kdf(self) -> None:
        with TemporaryDirectory() as folder:
            path = Path(folder)/"input"
            path.write_bytes(b"DDC3"+bytes([1,1])+bytes(16)+bytes([0,76])+bytes(76))
            with patch.object(km,"unwrap") as unwrap, self.assertRaises(km.Fault):
                files.decrypt(path, folder)
            unwrap.assert_not_called()
