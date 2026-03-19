ALPHABET = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
BASE = len(ALPHABET)
CHAR_TO_INDEX = {ch: i for i, ch in enumerate(ALPHABET)}


def encode_base62(num: int) -> str:
    if num < 0:
        raise ValueError("num must be non-negative")

    if num == 0:
        return ALPHABET[0]

    chars = []
    while num > 0:
        num, rem = divmod(num, BASE)
        chars.append(ALPHABET[rem])

    return "".join(reversed(chars))


def decode_base62(code: str) -> int:
    if not code:
        raise ValueError("code must not be empty")

    num = 0
    for ch in code:
        value = CHAR_TO_INDEX.get(ch)
        if value is None:
            raise ValueError(f"invalid base62 character: {ch}")
        num = num * BASE + value

    return num