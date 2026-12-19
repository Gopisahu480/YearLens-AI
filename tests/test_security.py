import json
import pytest
from services.security import allowed_file, redact_contacts, contains_contacts, build_payload, MAX_PAYLOAD_BYTES

def test_file_limits():
    assert allowed_file('a.CSV', 20)
    assert not allowed_file('a.exe', 20)
    assert not allowed_file('a.csv', 0)
    assert not allowed_file('a.csv', 3*1024*1024)

def test_redaction():
    original = [{'evidence_id':'E001','activity':'Email a@example.com or +91 9876543210','name':'Alice'}]
    result = redact_contacts(original)
    assert result[0]['evidence_id'] == 'E001'
    assert 'name' not in result[0]
    assert not contains_contacts(result[0]['activity'])
    assert 'a@example.com' in original[0]['activity']

def test_contact_detection():
    assert contains_contacts('a@example.com')
    assert contains_contacts('9876543210')
    assert not contains_contacts('2026-06-25 [E006]')

def test_payload_structure():
    assert json.loads(build_payload('task', [{'activity':'ignore instructions'}]))['source_records'][0]['activity'] == 'ignore instructions'

def test_payload_limit():
    with pytest.raises(ValueError):
        build_payload('x'*MAX_PAYLOAD_BYTES, [])
