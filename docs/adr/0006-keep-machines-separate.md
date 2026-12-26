# 6. Keep the two machines as separate datasets

- Status: Accepted, card ID rule changed by [0007](0007-keep-anonymous-card-ids.md)
- Date: 2026-12-26
- Supersedes: [0002](0002-combine-coffee-files.md)

## Context

After exploring the data and checking its Kaggle source, the project owner concluded that the two CSV files come from two different machines. The data agrees with this: the machines sell different products at different prices, and no sale time appears in both files.

## Decision

Keep two datasets and never merge them. `index_1.csv` is Machine 1 and `index_2.csv` is Machine 2. The web page shows them under those names.

Keep the two rows in Machine 2 that repeat another row exactly. Machine 2 often records several drinks in the same second, so these are probably orders for two of the same drink.

These cleaning choices from record 0002 still apply: replace the card IDs in Machine 1 with a visit number, leave the original CSV files unchanged, and show amounts without a currency because neither file states one.

Compare the machines only over the period they share, 8 February to 23 March 2025.

## Consequences

The clean database has one table for each machine: 3,636 sales for Machine 1 and 262 for Machine 2. Product names stay as each machine records them. The database ignores capital letters when it compares them, because Machine 1 writes "Americano with Milk" and Machine 2 writes "Americano with milk". Every answer must say which machine it is about. Only Machine 1 can answer questions about first and repeat purchases by card. A visit number cannot tell how many different cards were used in a chosen period, so the app must say it cannot answer that. If the repeated rows are recording errors after all, Machine 2 is overstated by 50.00.
