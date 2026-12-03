# Hartwell House (Twenty Questions): cost and speed report

Model: gpt-6-luna. Date: 2026-12-04 01:12. Games played: 20 (20 solved). Each game is one room investigation with a fixed script: 18 questions, 1 hint and a final correct guess (20 moves).

In this game the code decides every answer, the hint and the guess; the model only writes the Landlady's line for each question, so a game makes 18 paid model calls (the hint and the guess are free).

## Latency (seconds)

| What | Average | Median | 95th percentile | Slowest |
|---|---|---|---|---|
| Game (20 moves) | 22.77 | 21.66 | 28.11 | 29.26 |
| Model move | 1.26 | 1.19 | 1.85 | 5.36 |
| Model call | 1.26 | 1.19 | 1.84 | 5.36 |

## Tokens and calls (average per game)

- Model calls: 18.0
- Input tokens: 3170
- Output tokens: 384
- Retries after an unreadable reply (all games): 0
- Failed calls, replaced by a scripted line (all games): 0

## Cost (USD)

Prices used: $0.1 per million input tokens, $0.5 per million output tokens.

| What | Average | Median | 95th percentile | Most expensive |
|---|---|---|---|---|
| One game | $0.00051 | $0.00050 | $0.00054 | $0.00055 |

Total for 20 games: $0.01018
