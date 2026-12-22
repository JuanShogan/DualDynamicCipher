from pathlib import Path
from ..security_center import checks
from ..security.audit_log import report
from ..file_operations import write


class SecurityAuditor:
    def run_all_checks(
        self, auth: str, protection: int | None, dest: Path | None = None
    ) -> dict[str, str]:
        results = checks(auth, protection)
        if dest is not None:
            write(dest, report(results))
        return results
