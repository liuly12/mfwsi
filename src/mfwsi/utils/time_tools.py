# -*- coding: utf-8 -*-
"""Time parsing and formatting utilities."""
from datetime import datetime

def parse_datetime(time_val) -> datetime:
    """Converts various time representations (str, timestamp, datetime) to datetime."""
    if isinstance(time_val, datetime):
        return time_val

    if isinstance(time_val, str):
        # 1. Try ISO 8601 first (handles 'T' separator, microseconds, timezone, etc.)
        try:
            return datetime.fromisoformat(time_val)
        except ValueError:
            pass

        # 2. Fallback for slash-separated or non-ISO common formats
        for fmt in ("%Y/%m/%d %H:%M:%S", "%Y/%m/%d"):
            try:
                return datetime.strptime(time_val, fmt)
            except ValueError:
                continue

        raise ValueError(f"Unrecognized string time format: {time_val}")

    if isinstance(time_val, (int, float)):
        return datetime.fromtimestamp(time_val)

    raise TypeError(f"Unrecognized time format type: {type(time_val)}")