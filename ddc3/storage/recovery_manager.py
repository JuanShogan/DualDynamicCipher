from enum import Enum, auto


class State(Enum):
    CREATED = auto()
    WRITING = auto()
    VERIFYING = auto()
    COMMITTING = auto()
    COMMITTED = auto()
    ROLLBACK = auto()
    RECOVERY_REQUIRED = auto()


NEXT = {
    State.CREATED: {State.WRITING, State.VERIFYING, State.ROLLBACK},
    State.WRITING: {State.VERIFYING, State.ROLLBACK},
    State.VERIFYING: {State.COMMITTING, State.ROLLBACK},
    State.COMMITTING: {State.COMMITTED, State.ROLLBACK, State.RECOVERY_REQUIRED},
    State.ROLLBACK: {State.RECOVERY_REQUIRED},
}


class RecoveryManager:
    def __init__(self) -> None:
        self.state = State.CREATED

    def move(self, target: State) -> None:
        if target not in NEXT.get(self.state, set()):
            raise RuntimeError("invalid transition")
        self.state = target
