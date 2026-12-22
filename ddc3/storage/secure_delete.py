"""Request delete-on-close on our own handle only. No secure erase claim."""

from typing import BinaryIO
from ..windows_io import disposition
from .recovery_manager import RecoveryManager, State


def rollback(stream: BinaryIO, lifecycle: RecoveryManager) -> None:
    lifecycle.move(State.ROLLBACK)
    try:
        disposition(stream, True)
    except OSError:
        lifecycle.move(State.RECOVERY_REQUIRED)
        raise
