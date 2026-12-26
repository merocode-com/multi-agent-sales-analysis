# 3. Write our own small wrapper and fixed agent steps

- Status: Accepted
- Date: 2026-12-26

## Context

The app must work with OpenAI or Claude and stay simple. Agent frameworks add many features this project does not need.

## Decision

Write one small wrapper around the official OpenAI and Anthropic Python libraries, without copying another project. Run three agents in a fixed order: planner, analyst, verifier. Allow one retry when the verifier rejects an answer.

## Consequences

The code is short and its cost is easy to limit. We maintain it ourselves, and a new provider needs a small change to the wrapper. A verifier lowers the chance of a wrong answer but cannot remove it.
