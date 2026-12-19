import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import pair
import pywintypes
from cryptography.exceptions import InvalidTag
from . import file_operations as f, key_manager as km, ddc3_format as fmt
from .metadata import safe
from .jobs import Job
from .security_center import checks

PW = "example only 12345"
CORRUPT = (InvalidTag, ValueError)


class FormatTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.p = Path(tmp.name)
        self.s = self.p/"original-\u2605.zip"
        self.s.write_bytes(b"public sample")
        self.dest = self.p/"result"

    def test_original_tag_vector(self):
        # Generated with git show v2.0.0:pair.py and public ascending byte sequences.
        raw = bytes.fromhex("44444332000102030405060708090a0b0c0d0e0f0000000000000017e551dba1de8b22933e5850a28b12cc4e0671fcd4a0fc1e089f4000d6240d32f23674a5aa60a130e1a872d46a488fe03a9e58069c8838f2cf8872836828147f9a69f006869890d7")
        data,key = self.p/"fixture",self.p/"key"
        data.write_bytes(raw)
        key.write_bytes(b"DDK2"+bytes(range(16))+bytes(range(32)))
        result, seed = f.decrypt(data,self.p,key)
        self.assertEqual(result.read_bytes(), b"Public DDC2 test vector")
        self.assertEqual(seed,pair.inspect_pair(data,key))

    def test_v2_bridge(self):
        for n in (0, 617, 32*pair.BLOCK+1):
            self.s.write_bytes(os.urandom(n))
            data,key=self.p/f"{n}.ddc",self.p/f"{n}.ddk"
            pair.encrypt(self.s,data,key)
            self.assertEqual(fmt.identify(data),("DDC2",3))
            out,_=f.decrypt(data,self.p,key)
            self.assertEqual(out.read_bytes(),self.s.read_bytes())
            with self.assertRaises(ValueError):
                f.decrypt(data,self.p,self.s,name="result")
            raw=data.read_bytes()
            data.write_bytes(raw[:-1]+bytes([raw[-1]^1]))
            with self.assertRaises(ValueError):
                f.decrypt(data,self.p,key,name="result")
            self.assertFalse(self.dest.exists())

    def test_modes(self):
        for mode in (1,2,3):
            data,key,seed=f.encrypt(self.s,self.p,mode,PW)
            self.assertEqual(fmt.identify(data),("DDC3",mode))
            self.assertNotIn(self.s.name.encode(),data.read_bytes())
            self.assertNotIn(PW.encode(),data.read_bytes())
            target=self.p/str(mode)
            target.mkdir()
            out,recovered=f.decrypt(data,target,key,PW)
            self.assertEqual(seed,recovered)
            self.assertEqual(out.name,self.s.name)
            self.assertEqual(out.read_bytes(),self.s.read_bytes())
            self.assertTrue(f.restricted(out))
            self.assertEqual(f.restricted(data),True)

    def test_size_buckets(self):
        sizes=[]
        for n in (0,1,pair.BLOCK,pair.BLOCK+1):
            self.s.write_bytes(os.urandom(n))
            data,key,_=f.encrypt(self.s,self.p,3)
            sizes.append(data.stat().st_size)
            self.assertEqual(f.decrypt(data,self.p,key,name=str(n))[0].read_bytes(),self.s.read_bytes())
        self.assertEqual(len(set(sizes[:3])),1)
        self.assertGreater(sizes[3],sizes[2])

    def test_bad_password_and_envelope(self):
        d,_,_=f.encrypt(self.s,self.p,1,PW)
        with self.assertRaises(InvalidTag):
            f.decrypt(d,self.p,password="wrong",name="result")
        value=bytearray(d.read_bytes())
        value[53]^=1
        d.write_bytes(value)
        with self.assertRaises(InvalidTag):
            f.decrypt(d,self.p,password=PW,name="result")
        self.assertFalse(self.dest.exists())

    def test_vault_and_wrong_key(self):
        d,k,_=f.encrypt(self.s,self.p,3)
        other=f.encrypt(self.s,self.p,3)[1]
        with self.assertRaises(ValueError):
            f.decrypt(d,self.p,other,name="result")
        uid,s,_,_=km.load(k)
        backup=self.p/"backup"
        f.write(backup,km.record(uid,s,PW))
        self.assertNotIn(s,backup.read_bytes())
        with self.assertRaises(InvalidTag):
            km.load(backup,"incorrect")
        self.assertEqual(f.decrypt(d,self.p,backup,PW,"result")[0].read_bytes(),self.s.read_bytes())
        k.write_bytes(k.read_bytes()[:-1]+bytes([k.read_bytes()[-1]^1]))
        with self.assertRaises(ValueError):
            km.load(k)

    def test_tampering(self):
        self.s.write_bytes(os.urandom(2*pair.BLOCK))
        d,k,_=f.encrypt(self.s,self.p,3)
        raw=d.read_bytes()
        start=24+32+1040
        split=start+pair.BLOCK+16
        for off in (0,4,5,9,22,23,24,56,1095,start,start+100,split-1,len(raw)-1):
            with self.subTest(offset=off):
                self.reject(d,k,raw[:off]+bytes([raw[off]^1])+raw[off+1:])
        for corrupt in (raw[:-1],raw+b"x",raw[:start]+raw[split:]+raw[start:split]):
            self.reject(d,k,corrupt)

    def reject(self,d,k,raw):
        d.write_bytes(raw)
        with self.assertRaises(CORRUPT):
            f.decrypt(d,self.p,k,name="result")
        self.assertFalse(self.dest.exists())
        self.assertFalse(list(self.p.glob("*.part")))
        self.assertEqual(raw,d.read_bytes())

    def test_domains_and_nonce(self):
        m,u=bytes(32),bytes(16)
        self.assertEqual(len({km.derive(m,u,r) for r in (b"data",b"meta",b"header",b"monitor",b"record")}),5)
        self.assertEqual(len({fmt.nonce(i) for i in range(10000)}),10000)
        self.assertEqual(fmt.nonce(1),bytes(11)+b"\1")

    def test_collision_and_unsafe_names(self):
        d,k,_=f.encrypt(self.s,self.p,3)
        before=self.s.read_bytes()
        with self.assertRaises(FileExistsError):
            f.decrypt(d,self.p,k)
        self.assertEqual(before,self.s.read_bytes())
        for name in ("CON","../bad","x:y","..","a. ","C:\\x","nul.txt"):
            with self.assertRaises(ValueError):
                safe(name)

    def test_source_exclusion(self):
        with f.source(self.s):
            with self.assertRaises(PermissionError):
                self.s.open("wb").close()

    def test_pending(self):
        rename=f.rename_open
        def interrupt(src,dest):
            if dest.suffix == ".ddc":
                raise OSError()
            rename(src,dest)
        with patch.object(f,"rename_open",side_effect=interrupt),self.assertRaisesRegex(km.Fault,"pending"):
            f.encrypt(self.s,self.p,3)
        p=next(self.p.glob("*.pending"))
        k=next(self.p.glob("*.ddk"))
        with self.assertRaises(ValueError):
            f.recover(p,self.s)
        target=f.recover(p,k)
        self.assertEqual(f.decrypt(target,self.p,k,name="result")[0].read_bytes(),self.s.read_bytes())

    def test_crash_cleanup(self):
        script="from ddc3.file_operations import *;import sys;c=stage(sys.argv[1]);f=c.__enter__();f.write(bytes(4096));f.flush();os._exit(23)"
        proc=subprocess.run([sys.executable,"-c",script,str(self.dest)])
        self.assertEqual(proc.returncode,23)
        self.assertFalse(list(self.p.glob("*.part")))
        self.assertFalse(self.dest.exists())

    def test_injected_write_errors(self):
        for err in (PermissionError(),OSError(28,"disk full")):
            with patch("os.fsync",side_effect=err),self.assertRaises(OSError):
                f.encrypt(self.s,self.p,3)
            self.assertEqual(list(self.p.iterdir()),[self.s])

    def test_security(self):
        result=checks()
        self.assertEqual(result.pop("integrity"),"untested")
        self.assertEqual(result.pop("protection"),"untested")
        self.assertEqual(set(result.values()),{"passok"})
        self.assertEqual(checks(protection=3)["protection"],"warning")
