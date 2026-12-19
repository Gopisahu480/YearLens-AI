"""Deterministic citation checks; not a semantic fact checker."""
import re
from dataclasses import dataclass

ID = re.compile(r'\bE\d+\b', re.I)
RANGE = re.compile(r'\bE(\d+)\s*[-–—]\s*E(\d+)\b', re.I)
UNCERTAIN = re.compile(r'\b(insufficient|uncertain|unknown|missing|cannot determine|not enough|not recorded|does not establish)\b', re.I)

@dataclass(frozen=True)
class EvidenceReport:
    valid_ids: tuple[str, ...]
    invalid_ids: tuple[str, ...]
    invalid_ranges: tuple[str, ...]
    cited_blocks: int
    total_blocks: int
    uncertainty_blocks: int


def validate_evidence(text: str, records: list[dict]) -> EvidenceReport:
    """Check references against the exact records supplied to the model."""
    allowed = {str(r['evidence_id']) for r in records}
    found = {m.upper() for m in ID.findall(text)}
    bad_ranges = set()
    for match in RANGE.finditer(text):
        start, end = map(int, match.groups())
        if not 1 <= start <= end <= 500:
            bad_ranges.add(match.group())
        else:
            found.update(f'E{i:03d}' for i in range(start, end + 1))
    blocks = [line.strip() for line in text.splitlines()
              if line.strip() and not line.lstrip().startswith('#')
              and not re.fullmatch(r'[-*_\s]+', line)
              and not line.strip().endswith(':')]
    return EvidenceReport(tuple(sorted(found & allowed)), tuple(sorted(found - allowed)),
                          tuple(sorted(bad_ranges)),
                          sum(bool(set(ID.findall(b.upper())) & allowed) for b in blocks),
                          len(blocks), sum(bool(UNCERTAIN.search(b)) for b in blocks))


def cited_records(report: EvidenceReport, records: list[dict]) -> list[dict]:
    """Return only cited records from the allowed source set."""
    return [r for r in records if r['evidence_id'] in report.valid_ids]
