"""Report schema deliberately excludes free text, paths and exception messages."""

from datetime import datetime, timezone
import json
from .. import __version__
from .security_state import STATES, GROUPS
from .integrity import versions


def report(checks: dict[str, str]) -> bytes:
    allowed = {
        name: checks.get(name, "untested")
        for names in GROUPS.values()
        for name in names
    }
    details = {
        k: dict(status=STATES[v], code=0 if v == "passok" else i)
        for i, (k, v) in enumerate(allowed.items(), 1001)
    }
    return json.dumps(
        dict(
            version=__version__,
            utc=datetime.now(timezone.utc).isoformat(),
            dependencies=versions(),
            checks=allowed,
            details=details,
            groups=GROUPS,
        ),
        indent=2,
    ).encode()
