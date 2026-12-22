import json
from unittest import TestCase
from .security.audit_log import report


class Reports(TestCase):
    def test_filter(self) -> None:
        data=report({"password":"canary","aes":"fail"})
        self.assertNotIn(b"canary",data)
        self.assertEqual(json.loads(data)["details"]["acl"]["status"],"NOT_VERIFIED")
        with self.assertRaises(KeyError):
            report({"aes":"canary"})
