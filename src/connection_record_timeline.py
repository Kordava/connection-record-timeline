"""Convert synthetic connection records to a chronological TSV."""
import argparse
import csv
import json
from datetime import datetime, timezone
from pathlib import Path
from tempfile import NamedTemporaryFile


def convert(source, output):
    """Validate chronology and publish a complete TSV into the destination."""
    path = None
    try:
        with source.open(encoding="utf-8") as incoming, NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="", dir=output.parent, delete=False
        ) as staged:
            path = Path(staged.name)
            writer = csv.writer(staged, delimiter="\t", lineterminator="\n")
            writer.writerow(("timestamp_utc", "connection", "event"))
            previous = None
            for number, line in enumerate(incoming, 1):
                try:
                    record = json.loads(line)
                    stamp = datetime.fromisoformat(record["at"])
                    connection, event = record["connection"], record["event"]
                    if stamp.utcoffset() is None or (previous and stamp < previous):
                        raise ValueError("timestamps must have offsets and be in order")
                    if not isinstance(connection, str) or not connection or event not in {"open", "close"}:
                        raise ValueError("invalid connection event")
                    writer.writerow((stamp.astimezone(timezone.utc).isoformat().replace("+00:00", "Z"),
                                     connection, event))
                    previous = stamp
                except (ValueError, KeyError, TypeError) as error:
                    raise ValueError(f"line {number}: {error}") from error
        path.replace(output)
    finally:
        if path is not None:
            path.unlink(missing_ok=True)


def main():
    """Convert one saved local record to a timeline file."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("record", type=Path)
    parser.add_argument("timeline", type=Path)
    args = parser.parse_args()
    try:
        convert(args.record, args.timeline)
    except (ValueError, OSError) as error:
        parser.exit(2, f"{error}\n")
    return 0
