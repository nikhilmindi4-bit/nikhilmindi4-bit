"""Turn a single environment's alarm transition CSV into a Markdown handoff."""

import argparse
import csv
import re
from datetime import datetime, timezone


def parse_time(value):
    stamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if stamp.tzinfo is None:
        raise ValueError("timestamp needs a UTC offset")
    return stamp.astimezone(timezone.utc)


def report(stream, cutoff):
    events = {}
    for line, row in enumerate(csv.DictReader(stream), 2):
        try:
            name, state = row["alarm"], row["state"]
            if not re.fullmatch(r"[A-Za-z0-9.:_-]+", name or ""):
                raise ValueError("invalid alarm identifier")
            if state not in ("OK", "ALARM", "INSUFFICIENT_DATA"):
                raise ValueError("unknown state")
            stamp = parse_time(row["timestamp"] or "")
            if stamp > cutoff:
                continue
            if events.setdefault((stamp, name), state) != state:
                raise ValueError("conflicting states at the same time")
        except (ValueError, KeyError) as error:
            raise ValueError(f"CSV line {line}: {error}") from error

    active = {}
    closed = []
    gaps = {}
    for (stamp, name), state in sorted(events.items()):
        if state == "INSUFFICIENT_DATA":
            gaps.setdefault(name, stamp)
            if name in active:
                closed.append(("Interrupted", name, active.pop(name), stamp))
            continue
        gaps.pop(name, None)
        if state == "ALARM":
            active.setdefault(name, stamp)
        elif name in active:
            closed.append(("Recovered", name, active.pop(name), stamp))

    rows = [("Open", k, v, cutoff) for k, v in active.items()]
    rows.extend(("No data", k, v, cutoff) for k, v in gaps.items())
    rows.extend(reversed(closed))
    lines = [
        "# Cloud operations handoff",
        "",
        f"Snapshot at {cutoff:%Y-%m-%d %H:%M:%S} UTC",
        "",
        f"**{len(active)} open** · **{len(gaps)} without data** · "
        f"**Recovered episodes: {sum(r[0] == 'Recovered' for r in closed)}**",
        "",
        "| Status | Alarm | Start (UTC) | End or cutoff (UTC) | Minutes |",
        "| --- | --- | --- | --- | ---: |",
    ]
    for status, name, start, end in rows:
        minutes = (end - start).total_seconds() / 60
        lines.append(f"| {status} | `{name}` | {start:%Y-%m-%d %H:%M:%S} "
                     f"| {end:%Y-%m-%d %H:%M:%S} | {minutes:.1f} |")
    lines.extend(["", "Times reflect observed alarm states. An interruption means "
                  "telemetry stopped before recovery was confirmed."])
    return "\n".join(lines)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv_file")
    parser.add_argument("--as-of", required=True, type=parse_time)
    args = parser.parse_args()
    try:
        with open(args.csv_file, encoding="utf-8-sig", newline="") as source:
            print(report(source, args.as_of))
    except (OSError, ValueError, csv.Error) as error:
        parser.error(str(error))
