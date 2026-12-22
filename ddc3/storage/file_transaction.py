import os
from typing import BinaryIO
from .recovery_manager import State, RecoveryManager
from .secure_delete import rollback


class FileTransaction(RecoveryManager):
    def __init__(self, stream: BinaryIO) -> None:
        super().__init__()
        self.stream = stream
        self.move(State.WRITING)

    def verify(self) -> None:
        self.move(State.VERIFYING)
        self.stream.flush()
        os.fsync(self.stream.fileno())
        if os.fstat(self.stream.fileno()).st_size != self.stream.tell():
            raise OSError("short write")

    def rollback(self) -> None:
        rollback(self.stream, self)
