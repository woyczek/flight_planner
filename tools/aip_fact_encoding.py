"""Pure finite JSON encoding; no JSON decoding or file access."""
import json

def encoded(value):
    try:
        return json.dumps(value, ensure_ascii=False, separators=(',', ':'), allow_nan=False)
    except (TypeError, ValueError, OverflowError, RecursionError):
        raise ValueError('invalid fact JSON') from None
