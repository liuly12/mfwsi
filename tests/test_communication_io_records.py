# -*- coding: utf-8 -*-
from datetime import datetime, timedelta
from mfwsi.communication.io.records import IORecords, RecordHistory


def test_records_add_and_get():
    """Test adding and retrieving records (insertion-order dependent)."""
    records = IORecords(input_attrs=['in1'], output_attrs=['out1'])
    t0 = datetime(2024, 1, 1)

    records.add_input_record('in1', 'arc1', t0, 10.0)
    records.add_input_record('in1', 'arc2', t0 + timedelta(hours=1), 20.0)

    latest = records.get_latest_input('in1', default_value=-1.0)
    assert latest == 20.0


def test_records_clean_expired():
    """Test the expiration logic for input records."""
    records = IORecords(input_attrs=['in1'], output_attrs=['out1'])
    t0 = datetime(2024, 1, 1)

    records.add_input_record('in1', 'arc1', t0, 10.0)
    records.add_input_record('in1', 'arc2', t0 + timedelta(hours=2), 20.0)

    records.clean_expired(current_time=t0 + timedelta(hours=1))
    assert len(records.input_records['in1']) == 1
    assert records.get_latest_input('in1', default_value=-1.0) == 20.0

    records.clean_expired(current_time=t0 + timedelta(hours=3))
    assert len(records.input_records['in1']) == 0
    assert records.get_latest_input('in1', default_value=-1.0) == -1.0


def test_clean_expired_clears_all_output_records():
    """output_records should be completely reset on clean_expired, regardless of time."""
    records = IORecords(input_attrs=['in1'], output_attrs=['out1'])
    t0 = datetime(2024, 1, 1)

    records.add_output_record('out1', 'arc1', t0 + timedelta(hours=10), 99.0)
    assert len(records.output_records['out1']) == 1

    # Even with a very early current_time, output records are wiped
    records.clean_expired(current_time=t0)
    assert len(records.output_records['out1']) == 0


def test_deep_copy_isolation():
    """Modifying the original value or returned value should not affect stored records."""
    records = IORecords(input_attrs=['in1'], output_attrs=[])
    t0 = datetime(2024, 1, 1)

    original = {'key': [1, 2, 3]}
    records.add_input_record('in1', 'arc1', t0 + timedelta(hours=1), original)

    # Mutate original after adding
    original['key'].append(4)
    stored = records.get_latest_input('in1', default_value=None)
    assert stored == {'key': [1, 2, 3]}, "Stored record should not reflect mutations to original"

    # Mutate returned value
    stored['key'].append(5)
    stored_again = records.get_latest_input('in1', default_value=None)
    assert stored_again == {'key': [1, 2, 3]}, "Stored record should not reflect mutations to returned copy"


def test_record_history_properties_empty():
    """Empty RecordHistory should return None for semantic properties."""
    rh = RecordHistory()
    assert rh.latest is None
    assert rh.latest_sender is None


def test_record_history_latest_sender():
    """latest_sender should return the sender name of the last inserted record."""
    records = IORecords(input_attrs=['in1'], output_attrs=[])
    t0 = datetime(2024, 1, 1)

    records.add_input_record('in1', 'sensor_A', t0, 1.0)
    records.add_input_record('in1', 'sensor_B', t0 + timedelta(hours=1), 2.0)

    assert records.input_records['in1'].latest_sender == 'sensor_B'


def test_get_latest_input_nonexistent_attr():
    """Requesting a non-existent attribute should return a deep copy of default."""
    records = IORecords(input_attrs=['in1'], output_attrs=[])
    default = {'fallback': True}
    result = records.get_latest_input('nonexistent', default_value=default)
    assert result == default
    # Verify it's a copy
    result['fallback'] = False
    assert records.get_latest_input('nonexistent', default_value=default) == {'fallback': True}


def test_clean_expired_none_valid_until_not_removed():
    """Records with valid_until=None should never be expired."""
    records = IORecords(input_attrs=['in1'], output_attrs=[])
    records.add_input_record('in1', 'arc_permanent', None, 'permanent_value')

    records.clean_expired(current_time=datetime(2099, 12, 31))
    assert len(records.input_records['in1']) == 1
    assert records.get_latest_input('in1', default_value=None) == 'permanent_value'


def test_clean_expired_boundary_equal_time():
    """valid_until == current_time should be treated as expired (<= semantics)."""
    records = IORecords(input_attrs=['in1'], output_attrs=[])
    t0 = datetime(2024, 1, 1)

    records.add_input_record('in1', 'arc1', t0, 10.0)
    records.clean_expired(current_time=t0)
    assert len(records.input_records['in1']) == 0