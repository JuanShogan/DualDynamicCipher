STATES = {
    "passok": "PASS",
    "warning": "WARNING",
    "fail": "FAIL",
    "untested": "NOT_VERIFIED",
}
GROUPS = {
    "crypto": ("aes", "hkdf", "hmac", "nonce", "argon"),
    "key": ("protection",),
    "filesystem": ("acl",),
    "integrity": ("integrity", "compat"),
    "runtime": ("environment",),
    "dependencies": ("dependencies",),
}
