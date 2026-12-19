import pandas as pd
from icalendar import Calendar
from services.security import allowed_file, MAX_FILES, MAX_RECORDS

def load_data(files):
    """Parse uploaded CSV, text and calendar files."""
    records = []
    errors = []

    for name, content in files[:MAX_FILES]:
        if len(records) >= MAX_RECORDS:
            break
        if not allowed_file(name, len(content)):
            errors.append(f"Unsupported or oversized file: {name}")
            continue
        try:
            if name.lower().endswith(".csv"):
                import io
                df = pd.read_csv(io.BytesIO(content), nrows=MAX_RECORDS-len(records))
                for row in df.to_dict("records"):
                    records.append({
                        **row,
                        "source": name
                    })

            elif name.lower().endswith(".txt"):
                for line in content.decode("utf-8").splitlines():
                    if len(records) >= MAX_RECORDS:
                        break
                    if line.strip():
                        records.append({
                            "activity": line,
                            "source": name
                        })

            elif name.lower().endswith(".ics"):
                calendar = Calendar.from_ical(content)

                for event in calendar.walk("VEVENT"):
                    if len(records) >= MAX_RECORDS:
                        break
                    start = event.get("DTSTART")

                    records.append({
                        "date": str(start.dt) if start else "",
                        "activity": str(event.get("SUMMARY", "")),
                        "source": name
                    })

        except Exception:
            errors.append(f"Could not read {name}")

    return records, errors

