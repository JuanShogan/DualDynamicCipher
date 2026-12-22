from unittest import TestCase
from unittest.mock import patch
from .security_center import checks


class Integrity(TestCase):
    def test_unverified(self) -> None:
        with patch("ddc3.security_center.versions",return_value={"x":"NOT_VERIFIED"}):
            self.assertEqual(checks()["dependencies"],"untested")
