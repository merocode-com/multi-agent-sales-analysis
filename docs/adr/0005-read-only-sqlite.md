# 5. Give agents read-only access to a SQLite database

- Status: Accepted
- Date: 2026-12-26

## Context

The analyst agent writes database queries. A model can make mistakes or be misled by text in a question.

## Decision

Store the clean data in SQLite, which comes with Python. Open it read-only, allow only SELECT queries on the sales tables, and allow only a short list of functions such as count, sum and average. Limit query time, the number of rows and the total size of the result.

## Consequences

Agents cannot change the data or open other files through the database. The clean database is rebuilt by a notebook and is not stored in Git. Some valid but heavy queries may be stopped.
