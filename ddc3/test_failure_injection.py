from unittest import TestCase
from unittest.mock import patch
from .jobs import Job


class Failure(TestCase):
    def test_one_shot(self) -> None:
        values={"pw":"canary"}
        job=Job("encrypt",values)
        with patch("ddc3.jobs.EncryptionService.execute",side_effect=OSError(28,"canary")) as call:
            job.run()
            job.run()
        call.assert_called_once()
        self.assertEqual(job.error,"full")
        self.assertEqual(values,{})
