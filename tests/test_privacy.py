from services.privacy import filter_public_records

def test_private_exclusion():
    records = [{"evidence_id": "E001"}, {"evidence_id": "E002"}]
    assert filter_public_records(records, ["E001"]) == [records[1]]
    assert len(records) == 2

def test_all_private():
    assert filter_public_records([{"evidence_id": "E001"}], ["E001"]) == []
