"""Parse one raw probability response under the experiment 9 grammar."""

import re
from decimal import Decimal

NUMBER = re.compile(r"(\d*\.?\d+)(\s?%)?")


def parse_response(raw_text):
    text = raw_text.strip()
    if not text:
        return {"value": None, "reject_reason": "empty"}
    match = NUMBER.fullmatch(text)
    if match is None:
        return {"value": None, "reject_reason": "not_numeric"}
    value = Decimal(match[1])
    divisor = 100 if match[2] else 1
    if value > divisor:
        return {"value": None, "reject_reason": "out_of_range"}
    return {"value": float(value / divisor), "reject_reason": None}
