# -*- coding: utf-8 -*-
"""Time parsing and formatting utilities."""
from datetime import datetime

def parse_datetime(time_val) -> datetime:
    """Converts various time representations (str, timestamp, datetime) to datetime."""
    if isinstance(time_val, datetime):
        return time_val
    elif isinstance(time_val, str):
        for fmt in ("%Y-%m-%d %H:%M:%S", "%Y/%m/%d %H:%M:%S", "%Y-%m-%d", "%Y/%m/%d"):
            try:
                return datetime.strptime(time_val, fmt)
            except ValueError:
                continue
        raise ValueError(f"Unrecognized string time format: {time_val}")
    elif isinstance(time_val, (int, float)):
        return datetime.fromtimestamp(time_val)
    else:
        raise TypeError(f"Unrecognized time format type: {type(time_val)}")