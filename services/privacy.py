def filter_public_records(records, private_ids):
    """Exclude records explicitly marked private without mutating input."""
    excluded = set(private_ids)
    return [record for record in records if record["evidence_id"] not in excluded]
