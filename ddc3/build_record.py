"""Inventory pinned runtime and build packages, separate from signing."""

from pathlib import Path
from importlib.metadata import version
import hashlib
import json
import platform
import sys
import uuid
from datetime import datetime, timezone


def record() -> None:
    dist = Path("dist")
    components = []
    for path in [Path("requirements.txt"), Path("ddc3/requirements.txt")]:
        for line in path.read_text().splitlines():
            if "==" not in line:
                continue
            name, pin = line.split("==")
            if version(name) != pin:
                raise RuntimeError(name)
            components.append(
                dict(
                    type="library",
                    name=name,
                    version=pin,
                    purl=f"pkg:pypi/{name.lower()}@{pin}",
                )
            )
    sbom = dict(
        bomFormat="CycloneDX",
        specVersion="1.5",
        serialNumber=uuid.uuid4().urn,
        version=1,
        components=components,
    )
    (dist / "sbom.json").write_text(json.dumps(sbom, indent=2))
    data = dict(
        utc=datetime.now(timezone.utc).isoformat(),
        python=sys.version,
        platform=platform.platform(),
        version="3.1.0",
        files={},
    )
    for name in ("DualDynamicCipher-3.1.0.exe", "sbom.json"):
        with (dist / name).open("rb") as stream:
            data["files"][name] = hashlib.file_digest(stream, "sha256").hexdigest()
    (dist / "manifest.json").write_text(json.dumps(data, indent=2), encoding="utf8")


if __name__ == "__main__":
    record()
