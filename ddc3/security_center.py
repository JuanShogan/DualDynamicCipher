import hmac
import os
import platform
import sys
import tempfile
from pathlib import Path

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
import pair
from . import file_operations as files
from .ddc3_format import nonce


def checks(auth="untested", protection=None):
    results = {"integrity":auth, "protection":"warning" if protection==3 else "untested"}

    def run(name, test):
        try:
            results[name] = "passok" if test() else "fail"
        except Exception:
            results[name] = "fail"

    run("aes",lambda: AESGCM(bytes(32)).encrypt(bytes(12),b"",None).hex()
        == "530f8afbc74536b9a963b4f1c4cb738b")
    run("hkdf",lambda: HKDF(hashes.SHA256(),42,bytes(range(13)),bytes(range(240,250)))
        .derive(b"\x0b"*22).hex()=="3cb25f25faacd57a90434f64d0362f2a2d2d0a90cf1a5a4c5db02d56ecc4c5bf34007208d5b887185865")
    run("hmac",lambda: hmac.digest(b"\x0b"*20,b"Hi There","sha256").hex()
        == "b0344c61d8db38535ca8afceaf0bf12b881dc200c9833da726e9376c2e32cff7")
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
