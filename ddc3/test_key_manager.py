from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import create_autospec
from .keys.hardware_provider import HardwareProvider
from .keys.key_store import KeyStore
from . import key_manager as km


class Records(TestCase):
    def test_backup(self) -> None:
        with TemporaryDirectory() as t:
            p=Path(t)
            k=p/"key"
            k.write_bytes(km.record(bytes(16),bytes(32)))
            _,mode,copy=KeyStore.export_backup(k,p,"",new="public sample 123")
            self.assertEqual(mode,1)
            self.assertEqual(km.load(copy,"public sample 123")[1],bytes(32))
            self.assertEqual(km.load(k)[2],3)

    def test_provider_contract(self) -> None:
        mock=create_autospec(HardwareProvider,instance=True)
        mock.unseal.side_effect=PermissionError()
        with self.assertRaises(PermissionError):
            mock.unseal(b"test",b"context")

    def test_uid(self) -> None:
        with self.assertRaises(km.Fault):
            km.record(bytes(15),bytes(32))
