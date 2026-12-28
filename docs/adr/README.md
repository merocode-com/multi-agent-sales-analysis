# Architecture decision records

Each file records one important decision: why it was needed, what was chosen and what follows from it.

- Name files with the next number and a short title, such as `0006-short-title.md`.
- Keep each record to about a page, with Status, Context, Decision and Consequences.
- Do not rewrite an accepted decision. Add a new record and mark the old one "Superseded by" with its number.
- These files are public. Leave out keys, passwords, private addresses, personal details and details of unfixed security problems.

| Number | Decision |
| --- | --- |
| [0001](0001-record-decisions.md) | Keep decision records in the repository |
| [0002](0002-combine-coffee-files.md) | Combine both coffee files into one clean table (superseded by 0006) |
| [0003](0003-own-wrapper-and-fixed-agent-steps.md) | Write our own small wrapper and fixed agent steps |
| [0004](0004-keys-in-local-env-file.md) | Keep API keys in a local .env file |
| [0005](0005-read-only-sqlite.md) | Give agents read-only access to a SQLite database |
| [0006](0006-keep-machines-separate.md) | Keep the two machines as separate datasets |
| [0007](0007-keep-anonymous-card-ids.md) | Keep the anonymous card IDs |
| [0008](0008-separate-process-for-queries.md) | Run each query in its own process on a copy of one table |
| [0009](0009-manage-packages-with-uv.md) | Manage Python and packages with uv |
