from services.evidence import validate_evidence, cited_records

RECORDS = [{'evidence_id': f'E{i:03d}'} for i in range(1, 4)]

def test_valid_ids():
    r = validate_evidence('Work [E001] and [E003].', RECORDS)
    assert r.valid_ids == ('E001', 'E003') and not r.invalid_ids

def test_unknown_id():
    assert validate_evidence('Claim [E999]', RECORDS).invalid_ids == ('E999',)

def test_range():
    assert validate_evidence('[E001–E003]', RECORDS).valid_ids == ('E001', 'E002', 'E003')

def test_range_missing_private():
    r = validate_evidence('[E001-E003]', [RECORDS[0], RECORDS[2]])
    assert r.invalid_ids == ('E002',)

def test_bad_range():
    assert validate_evidence('[E003-E001]', RECORDS).invalid_ranges
    assert validate_evidence('[E001-E999999]', RECORDS).invalid_ranges

def test_no_citations():
    r = validate_evidence('Insufficient evidence.', RECORDS)
    assert r.cited_blocks == 0 and r.uncertainty_blocks == 1

def test_coverage():
    r = validate_evidence('# Summary\n- Fact [E001]\n- Suggestion', RECORDS)
    assert (r.cited_blocks, r.total_blocks) == (1, 2)

def test_explorer():
    assert cited_records(validate_evidence('[E002]', RECORDS), RECORDS) == [RECORDS[1]]

def test_empty():
    assert validate_evidence('', []).total_blocks == 0
