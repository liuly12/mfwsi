# -*- coding: utf-8 -*-
from datetime import datetime, timedelta
from mfwsi.communication.io.records import IORecords

def test_records_add_and_get():
    """Test adding and retrieving records."""
    records = IORecords(input_attrs=['in1'], output_attrs=['out1'])
    t0 = datetime(2024, 1, 1)
    
    records.add_input_record('in1', 'arc1', t0, 10.0)
    records.add_input_record('in1', 'arc2', t0 + timedelta(hours=1), 20.0)
    
    # Should get the latest record (t0 + 1 hour)
    latest = records.get_latest_input('in1', default_value=-1.0)
    assert latest == 20.0

def test_records_clean_expired():
    """Test the expiration logic for multi-timestep coordination."""
    records = IORecords(input_attrs=['in1'], output_attrs=['out1'])
    t0 = datetime(2024, 1, 1)
    
    records.add_input_record('in1', 'arc1', t0, 10.0)
    records.add_input_record('in1', 'arc2', t0 + timedelta(hours=2), 20.0)
    
    # Advance time by 1 hour: first record expires
    records.clean_expired(current_time=t0 + timedelta(hours=1))
    assert len(records.input_records['in1']) == 1
    assert records.get_latest_input('in1', default_value=-1.0) == 20.0
    
    # Advance time by 3 hours: all expired
    records.clean_expired(current_time=t0 + timedelta(hours=3))
    assert len(records.input_records['in1']) == 0
    assert records.get_latest_input('in1', default_value=-1.0) == -1.0