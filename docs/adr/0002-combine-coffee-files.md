# 2. Combine both coffee files into one clean table

- Status: Superseded by [0006](0006-keep-machines-separate.md)
- Date: 2026-12-26

## Context

The two CSV files cover some of the same weeks but have different products and prices, and no matching sale times. They may come from two machines, but the files do not say so. File 2 has two rows that repeat another row exactly. Only File 1 has anonymous card IDs. Neither file states a currency.

## Decision

Combine the files, with a source column. Remove the two repeated rows. Replace card IDs with a visit number. Match product names that differ only in capitals. Leave the original CSV files unchanged.

## Consequences

One table can answer questions about either file or both. Comparisons must use the shared period, 8 February to 23 March 2025. The repeated rows could be real sales, so removing them may understate File 2 by 50.00. The app can measure repeat purchases but cannot list individual cards. Amounts are shown without a currency.
