import pandas as pd
from icalendar import Calendar

def load_data(files):
    """Parse uploaded CSV, text and calendar files."""
    records = []
    errors = []

    for name, content in files:
        try:
            if name.lower().endswith(".csv"):
                import io
                df = pd.read_csv(io.BytesIO(content))
                for row in df.to_dict("records"):
                    records.append({
                        **row,
                        "source": name
                    })

            elif name.lower().endswith(".txt"):
                for line in content.decode("utf-8").splitlines():
                    if line.strip():
                        records.append({
                            "activity": line,
                            "source": name
                        })

            elif name.lower().endswith(".ics"):
                calendar = Calendar.from_ical(content)

                for event in calendar.walk("VEVENT"):
                    start = event.get("DTSTART")

                    records.append({
                        "date": str(start.dt) if start else "",
                        "activity": str(event.get("SUMMARY", "")),
                        "source": name
                    })

        except Exception:
            errors.append(f"Could not read {name}")

    return records, errors

