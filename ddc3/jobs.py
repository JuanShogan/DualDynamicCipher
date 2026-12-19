import errno
from pathlib import Path

from PySide6.QtCore import QThread, Signal
from cryptography.exceptions import InvalidTag
import pywintypes

from . import file_operations as files, key_manager as km
from .ddc3_format import identify
from .security_center import checks


class Job(QThread):
    progress = Signal(int)

    def __init__(self, action, params):
        super().__init__()
        self.action, self.params = action, params
        self.completed = 0
        self.value = self.error = None
        self.last = -1

    def step(self, value):
        if self.isInterruptionRequested():
            raise km.Fault("cancelled")
        if value != self.last:
            self.progress.emit(value)
            self.last = value

    def run(self):
        try:
            self.value = self.execute()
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
            if self.action != "identify":
                self.params.clear()

    def execute(self):
        v,a = self.params,self.action
        if a=="identify":
            return identify(v["path"])
        if a in ("check","report"):
            result = checks(v["auth"],v["protection"])
            if a=="report":
                import json
                from datetime import datetime, timezone
                files.write(v["dest"],json.dumps(dict(version="3.0.0",
                    utc=datetime.now(timezone.utc).isoformat(),checks=result),indent=2).encode())
            return result
        if a in ("import","protect","export"):
            uid,s,mode,raw = km.load(v["vk"],v["vp"])
            if a=="import":
                return (uid.hex(),mode,"used"),""
            km.require(v["vo"],"missing")
            if a=="protect":
                self.validate(v["new"],v["repeat"])
                raw = km.record(uid,s,v["new"])
                mode = km.PASSWORD
            path = Path(v["vo"])/(uid.hex()+(".protected.ddk" if a=="protect" else ".backup.ddk"))
            files.write(path,raw)
            return (uid.hex(),mode,"copied"),str(path)
        if a=="encrypt":
            paths,mode = v["files"],v["mode"]
            km.require(paths and v["1"] and (mode!=3 or v["keys"]),"missing")
            if mode==1:
                self.validate(v["pw"],v["again"])
            for i,path in enumerate(paths):
                self.step(i*100//len(paths))
                data,key,seed = files.encrypt(path,v["1"],mode,v["pw"],v["keys"],
                    lambda n:self.step((100*i+n)//len(paths)))
                self.completed += 1
            return f"{len(paths)}  ·  {data.name}",seed,mode,"DDC3"
        km.require(v["encrypted"],"missing")
        path = v["encrypted"][0]
        fmt,mode = identify(path)
        if a=="recover":
            target = files.recover(path,v["key"],v["open"],self.step)
            return str(target),None,mode,fmt
        km.require(v["2"],"missing")
        dest,seed = files.decrypt(path,v["2"],v["key"],v["open"],v["name"],self.step)
        return str(dest),seed,mode,fmt

    @staticmethod
    def validate(password, confirm):
        km.require(password==confirm,"mismatch")
        km.require(len(password)>=12 and not password.isspace(),"short")
