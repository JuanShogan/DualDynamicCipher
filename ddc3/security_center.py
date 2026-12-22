import os
import platform
import sys
import tempfile
from pathlib import Path

from .crypto import crypto_vectors as vectors
from .security.integrity import PINNED, versions
import pair
from . import file_operations as files
from .ddc3_format import nonce


def checks(auth="untested", protection=None):
    if auth not in ("passok","fail","untested"):
        auth = "untested"
    results = {"integrity":auth, "protection":"warning" if protection==3 else "untested"}

    def run(name, test):
        try:
            results[name] = "passok" if test() else "fail"
        except Exception:
            results[name] = "fail"

    run("aes",vectors.aes)
    run("hkdf",vectors.hkdf)
    run("hmac",vectors.mac)
    run("argon",vectors.argon)
    deps = versions()
    results["dependencies"] = ("untested" if "NOT_VERIFIED" in deps.values()
                               else "passok" if deps == PINNED else "warning")
    run("nonce",lambda: all(len(nonce(i))==12 and int.from_bytes(nonce(i),"big")==i
                          for i in (*range(4096),2**32,2**64)))
    run("environment",lambda: os.name=="nt" and sys.version_info>=(3,12) and platform.system()=="Windows")
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp)
        def acl_test():
            files.write(p/"probe",b"probe")
            return files.restricted(p/"probe")
        def legacy_test():
            data, key = p/"a.ddc",p/"a.ddk"
            (p/"sample").write_bytes(b"DDC2")
            pair.encrypt(p/"sample",data,key)
            dest,_ = files.decrypt(data,p,key)
            return dest.read_bytes()==b"DDC2"
        def key_test():
            from . import key_manager as km
            prefix = b"DDC3\x01"+bytes([protection])+os.urandom(16)
            s = os.urandom(32)
            pw = os.urandom(16).hex()
            return km.unwrap(prefix,km.wrap(prefix,s,pw),pw)==s
        run("acl",acl_test)
        run("compat",legacy_test)
        if protection in (1,2):
            run("protection",key_test)
    return results
