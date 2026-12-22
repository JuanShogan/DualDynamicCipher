from importlib.metadata import version, PackageNotFoundError

PINNED = {
    "cryptography": "51.0.1",
    "argon2-cffi": "25.1.0",
    "pywin32": "312",
    "PySide6-Essentials": "6.12.1",
}


def versions() -> dict[str, str]:
    result = {}
    for name in PINNED:
        try:
            result[name] = version(name)
        except PackageNotFoundError:
            result[name] = "NOT_VERIFIED"
    return result
