from .crypto_policy import NONCE


def nonce(i: int) -> bytes:
    if type(i) is not int or not 0 <= i < 1 << (8 * NONCE):
        raise ValueError("nonce")
    return i.to_bytes(NONCE, "big")
