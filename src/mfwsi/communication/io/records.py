# -*- coding: utf-8 -*-
"""Manages IO records, handling cross-timestep caching and expiration."""
from typing import Dict, Tuple, Any
from datetime import datetime
import logging
from mfwsi.utils.dict_tools import deep_copy

logger = logging.getLogger(__name__)

class IORecords:
    """Record manager for short-to-long and long-to-short timestep exchanges."""

    def __init__(self, input_attrs: list, output_attrs: list):
        self.input_records: Dict[str, Dict[Tuple[str, datetime], Any]] = {attr: {} for attr in input_attrs}
        self.output_records: Dict[str, Dict[Tuple[str, datetime], Any]] = {attr: {} for attr in output_attrs}

    def add_input_record(self, attr: str, arc_name: str, valid_until: datetime, value: Any):
        self.input_records[attr][(arc_name, valid_until)] = deep_copy(value)

    def add_output_record(self, attr: str, arc_name: str, valid_until: datetime, value: Any):
        self.output_records[attr][(arc_name, valid_until)] = deep_copy(value)

    def clean_expired(self, current_time: datetime):
        """Remove records that have expired (valid_until <= current_time)."""
        for attr, records in self.input_records.items():
            for key in list(records.keys()):
                valid_until = key[1]
                if valid_until and valid_until <= current_time:
                    del records[key]
        self.output_records = {attr: {} for attr in self.output_records}

    def get_latest_input(self, attr: str, default_value: Any) -> Any:
        """Get the latest valid input record, fallback to default."""
        records = self.input_records.get(attr, {})
        if not records:
            return deep_copy(default_value)
        # Get the record with the most recent timestamp
        latest_key = max(records.keys(), key=lambda k: k[1])
        return deep_copy(records[latest_key])