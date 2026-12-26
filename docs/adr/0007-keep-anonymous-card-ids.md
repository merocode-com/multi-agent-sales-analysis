# 7. Keep the anonymous card IDs

- Status: Accepted
- Date: 2026-12-26
- Changes: the card ID rule in [0006](0006-keep-machines-separate.md)

## Context

Record 0006 replaced the card IDs in Machine 1 with a visit number, to protect privacy. The IDs are already anonymous in the public dataset, such as `ANON-0000-0000-0001`, so removing them adds little protection. It also makes it impossible to follow one card's purchases in order or to count the different cards used in a period.

## Decision

Keep the original card ID in the Machine 1 table as `card_id`, with the visit number beside it. Agents may read both. The rest of record 0006 still applies.

## Consequences

Machine 1 can answer questions about one card's purchase history, returning cards and the number of cards used in a period. Card IDs can appear in query results, so they can be sent to the chosen AI provider and shown on the web page. A card can be shared, so answers must talk about cards and not people. The cleaning notebook stops if a card value is not in the anonymous form. An anonymous ID still links all purchases made with one card, so someone who knows when a person bought one coffee could find the rest. This dataset is already public, so keeping the IDs adds little risk, but review this decision before using private sales data.
