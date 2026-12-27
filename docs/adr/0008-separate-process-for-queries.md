# 8. Run each query in its own process on a copy of one table

- Status: Proposed
- Date: 2026-12-26
- Adds to: [0005](0005-read-only-sqlite.md)

## Context

Record 0005 chose a read-only SQLite database with limits. Testing found two gaps. Some joins let a query about one machine read the other machine's table, because SQLite does not report every column it reads. Some nested queries also kept SQLite busy before its own time limit started to work, which would freeze the app.

## Decision

Run each query in a separate short-lived Python process. It opens the database file read-only, copies only the chosen machine's table into memory, closes the file and runs the query on the copy. The app stops the process if it takes too long. The process does not receive the API keys. The limits from record 0005 still apply inside it.

## Consequences

A query cannot reach the other machine's data or change the database file. Each query takes about 0.1 to 0.2 seconds longer, which is small beside the time a model needs to answer. Copying the table each time suits this small dataset, but a much larger one would need another approach.
