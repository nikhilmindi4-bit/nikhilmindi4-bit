# CloudWatch alarm handoff

**Python · AWS CloudWatch alarm states · Incident management**

[Read the sample handoff](REPORT.md) · [Inspect the events](sample.csv) · [Review the tests](test_handoff.py)

At shift change, a list of notifications can hide a recurring incident. This command-line tool reconstructs alarm episodes and produces a Markdown handoff that an engineer can paste into an incident ticket.

## Case study — checkout errors return

At 09:30 UTC, seven simulated notifications describe two open alarms, one recovery and a gap in database monitoring. The incoming engineer needs to make three decisions.

| Priority | Evidence | Next action |
| --- | --- | --- |
| 1. Check customer impact | Checkout errors returned five minutes after recovery. | Compare failed requests with total traffic and successful orders. Check recent deployments and involve the checkout owner if failures continue. |
| 2. Assess the backlog | The queue alarm has been active for 22 minutes. A duplicate notification arrived. | Compare the age of the oldest message with processing throughput. Check worker health before changing capacity. |
| 3. Restore visibility | Database CPU stopped reporting after five minutes in alarm. | Check the latest metric timestamp, resource status and alarm configuration. Keep recovery unconfirmed until fresh evidence arrives. |

**Example manager update** — Checkout errors have returned and the order queue remains elevated. Customer impact is still being assessed. Database monitoring has a gap, so the cause remains unconfirmed. The next update is due at 09:45 UTC.

## Reproduce the report

From this directory, use Python 3.10+ with the standard library. The example runs offline without an AWS account.

```bash
python3 handoff.py sample.csv --as-of 2026-02-09T09:30:00Z
python3 -m unittest -v
```

The test suite compares generated output with the published report and checks duplicates, time zones, missing data, invalid states, timestamp conflicts and the snapshot cutoff.

## Input and assumptions

Use a normalized CSV with the header `timestamp,alarm,state`. This project uses synthetic events. It does not connect to AWS or ingest raw EventBridge JSON.

- **timestamp** — ISO 8601 with a UTC offset. The cutoff is inclusive.
- **alarm** — Unique identifier within the input, using letters, digits, dots, colons, underscores or hyphens. Include account and region in the identifier when combining environments.
- **state** — `ALARM`, `OK` or `INSUFFICIENT_DATA`.

Events are sorted by time. Repeated alarms keep their original start. Conflicting states for one alarm at the same instant stop processing. Missing data interrupts an episode. A later alarm starts a new one.

Durations measure observed alarm states only. Include prior state transitions when preparing a shift extract. Missing history can shorten durations or omit existing incidents. Verify current conditions before taking action.
