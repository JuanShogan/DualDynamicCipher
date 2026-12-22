from unittest import TestCase
from .storage.recovery_manager import RecoveryManager,State


class States(TestCase):
    def test_skip(self) -> None:
        tx=RecoveryManager()
        with self.assertRaises(RuntimeError):
            tx.move(State.COMMITTED)
        self.assertIs(tx.state,State.CREATED)
