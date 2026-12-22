import errno
from threading import Lock

from PySide6.QtCore import QThread, Signal
from cryptography.exceptions import InvalidTag
import pywintypes

from . import key_manager as km
from .services.encryption_service import EncryptionService


class Job(QThread):
    progress = Signal(int)

    def __init__(self, action, params):
        super().__init__()
        self.action, self.params = action, params
        self.completed = 0
        self.value = self.error = None
        self.last = -1
        self.once = Lock()

    def step(self, value):
        if self.isInterruptionRequested():
            raise km.Fault("cancelled")
        if value != self.last:
            self.progress.emit(value)
            self.last = value

    def run(self):
        if not self.once.acquire(blocking=False):
            return
        service = EncryptionService(self.step)
        try:
            self.value = service.execute(self.action,self.params)
        except km.Fault as exc:
            self.error = str(exc)
        except InvalidTag:
            self.error = "invalid"
        except FileExistsError:
            self.error = "exists"
        except (OSError, pywintypes.error) as exc:
            self.error = {5:"denied",32:"changed",112:"full",183:"exists"}.get(
                getattr(exc,"winerror",0),"full" if getattr(exc,"errno",0)==errno.ENOSPC else "io")
        except ValueError:
            self.error = "damaged"
        except Exception:
            self.error = "io"
        finally:
            self.completed = service.completed
            if self.action != "identify":
                self.params.clear()
