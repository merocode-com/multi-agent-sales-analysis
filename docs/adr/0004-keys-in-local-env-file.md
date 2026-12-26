# 4. Keep API keys in a local .env file

- Status: Accepted
- Date: 2026-12-26

## Context

The code is public, and the app needs private API keys. It runs on the user's own PC first.

## Decision

Read keys from a `.env` file that Git ignores. Share `.env.example`, which has the same names and no keys. Only the Python server reads the keys, and it never sends them to the browser or writes them to a log. The server accepts connections only from the same PC (127.0.0.1), refuses requests from other websites, and limits the size and number of questions.

## Consequences

Each user supplies their own keys. The keys are plain text on that PC, so anyone with access to the PC account can read them. The limits on the server stop other devices and websites from spending money with the keys. Putting the app online would need a different way to store keys and a new record.
