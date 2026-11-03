"""SKUs for new check-in products: RSA- plus a number, counting up from 20000."""

PREFIX = "RSA-"
FIRST = 20000


def sku_for(n: int) -> str:
    return f"{PREFIX}{n}"


def hand_out(start: int, count: int, used: set[str]) -> tuple[list[str], int]:
    """count SKUs from start upward, skipping any in used (upper-cased by the caller).
    Returns the SKUs and the number to start from next time."""
    out, n = [], start
    while len(out) < count:
        sku = sku_for(n)
        if sku.upper() not in used:
            out.append(sku)
        n += 1
    return out, n
