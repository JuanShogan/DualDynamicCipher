"""PR 2. Synthetic data only, Windows handles and deterministic fault injection."""

from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from cryptography.exceptions import InvalidTag
import pair

from . import file_operations as files, ddc3_format as fmt, key_manager as km
from .keys.key_rotation import rotate
from .services.encryption_service import EncryptionService


class Review(TestCase):
    def setUp(self) -> None:
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.src = self.root / "sample"
        self.src.write_bytes(b"synthetic input")
        self.pw = "test wrapping phrase"

    def test_protected_to_raw_requires_separate_consent(self) -> None:
        for mode in (km.PASSWORD, km.WINDOWS, km.PORTABLE):
            d, k, _ = files.encrypt(self.src, self.root, mode, self.pw)
            if k:
                uid, master, _, _ = km.load(k)
                k = self.root / "wrapped.ddk"
                files.write(k, km.record(uid, master, self.pw))
            before = set(self.root.iterdir())
            with self.subTest(mode=mode), self.assertRaisesRegex(km.Fault, "cancelled"):
                rotate(d, self.root, mode=3, confirmed=True, password=self.pw, key=k)
            self.assertEqual(before, set(self.root.iterdir()))
            data, key = rotate(
                d,
                self.root,
                mode=3,
                confirmed=True,
                password=self.pw,
                key=k,
                allow_raw_export=True,
            )
            restored, _ = files.decrypt(data, self.root, key, name=str(mode))
            self.assertEqual(restored.read_bytes(), self.src.read_bytes())

    def test_no_silent_password_discard(self) -> None:
        for mode in (2, 3):
            with self.assertRaisesRegex(km.Fault, "mismatch"):
                rotate(
                    self.src, self.root, mode=mode, confirmed=True, new_password=self.pw
                )
        with self.assertRaisesRegex(km.Fault, "cancelled"):
            rotate(self.src, self.root, mode=1, confirmed=False)
        self.assertEqual(list(self.root.iterdir()), [self.src])

    def test_rotation_readback_and_rollback(self) -> None:
        d, k, _ = files.encrypt(self.src, self.root, 3)
        original = fmt.encode

        def damaged(src, out, *args) -> None:
            original(src, out, *args)
            out.seek(-1, 2)
            last = out.read(1)
            out.seek(-1, 2)
            out.write(bytes([last[0] ^ 1]))

        with (
            patch.object(fmt, "encode", side_effect=damaged),
            self.assertRaises(InvalidTag),
        ):
            rotate(d, self.root, mode=3, key=k, confirmed=True)
        self.assertEqual(set(self.root.iterdir()), {d, k, self.src})
        self.assertEqual(
            files.decrypt(d, self.root, k, name="restored")[0].read_bytes(),
            self.src.read_bytes(),
        )

    def test_rotation_boundaries(self) -> None:
        for mode, size in ((1, 0), (2, fmt.BLOCK), (3, fmt.BLOCK + 1)):
            self.src.write_bytes(bytes(size))
            d, k, seed = files.encrypt(self.src, self.root, 3)
            history = []
            new, copy = rotate(
                d,
                self.root,
                mode=mode,
                key=k,
                confirmed=True,
                new_password=self.pw if mode == 1 else "",
                progress=history.append,
            )
            restored, new_seed = files.decrypt(
                new, self.root, copy, self.pw, name=str(mode)
            )
            self.assertNotEqual(seed, new_seed)
            self.assertEqual(restored.read_bytes(), self.src.read_bytes())
            self.assertEqual(history, sorted(history))
            self.assertEqual(history[-1], 99)

    def test_short_write_rejected(self) -> None:
        class Short(BytesIO):
            def write(self, value: bytes) -> int:
                return super().write(value[:-1])

        with self.assertRaises(OSError):
            fmt.encode(
                BytesIO(b"x"),
                Short(),
                "sample",
                1,
                3,
                "",
                bytes(16),
                bytes(32),
                lambda n: None,
            )
        with self.assertRaises(OSError):
            pair.transform(
                BytesIO(b"x"), Short(), b"header", 1, bytes(32), False, lambda n: None
            )

    def test_failed_handle_validation_removes_empty_stage(self) -> None:
        with (
            patch.object(files, "verify_handle", side_effect=ValueError("unsafe")),
            self.assertRaises(ValueError),
        ):
            files.write(self.root / "target", b"test")
        self.assertEqual(list(self.root.iterdir()), [self.src])

    def test_key_close_error_preserves_recoverable_pair(self) -> None:
        write = files.write

        def late_error(*args, **kwargs) -> None:
            write(*args, **kwargs)
            raise OSError("simulated close error")

        with (
            patch.object(files, "write", side_effect=late_error),
            self.assertRaisesRegex(km.Fault, "pending"),
        ):
            files.encrypt(self.src, self.root, 3)
        (pending,) = self.root.glob("*.pending")
        (key,) = self.root.glob("*.ddk")
        self.assertFalse(pending.with_suffix("").exists())
        data = files.recover(pending, key)
        out, _ = files.decrypt(data, self.root, key, name="data")
        self.assertEqual(out.read_bytes(), self.src.read_bytes())

    def test_stream_setup_failure_releases_handle(self) -> None:
        with patch("os.fdopen", side_effect=OSError("stream init")):
            with self.assertRaises(OSError):
                files.write(self.root / "target", b"test")
            with self.assertRaises(OSError), files.source(self.src):
                self.fail("source unexpectedly opened")
        self.assertEqual(list(self.root.iterdir()), [self.src])
        with self.src.open("r+b") as stream:
            self.assertEqual(stream.read(), b"synthetic input")

    def test_recovery_checks_last_tag_and_keeps_input(self) -> None:
        data, key, _ = files.encrypt(self.src, self.root, 3)
        pending = data.with_suffix(".ddc.pending")
        data.rename(pending)
        raw = pending.read_bytes()
        damaged = raw[:-1] + bytes([raw[-1] ^ 1])
        pending.write_bytes(damaged)
        with self.assertRaises(InvalidTag):
            files.recover(pending, key)
        self.assertFalse(data.exists())
        self.assertEqual(pending.read_bytes(), damaged)

    def test_rotation_pending_can_recover(self) -> None:
        data, _, _ = files.encrypt(self.src, self.root, km.WINDOWS)
        original = files.rename_open

        def interrupted(stream, dest: Path) -> None:
            if dest.suffix == ".ddc":
                raise PermissionError()
            original(stream, dest)

        with (
            patch.object(files, "rename_open", side_effect=interrupted),
            self.assertRaisesRegex(km.Fault, "pending"),
        ):
            rotate(data, self.root, mode=3, confirmed=True, allow_raw_export=True)
        (pending,) = self.root.glob("*.pending")
        (key,) = self.root.glob("*.ddk")
        recovered = files.recover(pending, key)
        for name, path, credential in (("old", data, None), ("new", recovered, key)):
            result, _ = files.decrypt(path, self.root, credential, name=name)
            self.assertEqual(result.read_bytes(), self.src.read_bytes())

    def test_status_from_authenticated_stream(self) -> None:
        d, k, _ = files.encrypt(self.src, self.root, 3)
        args = {"encrypted": [d], "2": self.root, "key": k, "open": "", "name": "out"}
        with patch(
            "ddc3.services.encryption_service.identify",
            side_effect=AssertionError("reopen"),
        ):
            result = EncryptionService(lambda n: None).execute("decrypt", args)
        self.assertEqual(result[2:], (3, "DDC3"))
