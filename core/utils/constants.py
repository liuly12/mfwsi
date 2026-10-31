# -*- coding: utf-8 -*-
"""
Physical and numerical constants used across the MFWSI framework.
"""
from typing import Final

# --- Numerical Constants ---
FLOAT_ACCURACY: Final[float] = 1e-9   # Tolerance for numerical comparisons

# --- Unit Conversion Factors ---
MM_TO_M: Final[float] = 1e-3          # Millimeters to meters
M3_TO_L: Final[float] = 1e3           # Cubic meters to liters

# --- Temporal Constants ---
DAY_TO_SECOND: Final[int] = 86400     # Seconds in a day
DAY_TO_HOUR: Final[int] = 24          # Hours in a day