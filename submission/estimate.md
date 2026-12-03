# Cost and latency estimate

**Run:** model `gpt-6-luna`, 4 December 2026, 20 games (all 20 solved).
**Prices used:** $0.10 per million input tokens and $0.50 per million output tokens.

Each game in the report is one room investigation: 18 questions, 1 hint and a correct final guess (20 moves).
In Hartwell House the code decides every answer, the hint and whether a guess is right. The model only writes
the Landlady's line for each question. So a game makes 18 paid calls; the hint and the guess cost nothing.

## Latency

- Average AI response per question: **1.26 s**. 95th percentile: **1.85 s**. Slowest: 5.36 s.
- To a player, about one second feels like the Landlady pausing before she answers, which suits a horror game.
  The occasional 2–5 second wait is noticeable. The page shows "Something scratches back inside the wall…" while
  it waits, so it reads as part of the atmosphere rather than lag.
- A whole 20-move room took about 23 seconds of waiting in total (95th percentile 28 s).

## Cost

- Average cost per game (one room, 18 calls): **$0.00051**
  (about 3,170 input and 384 output tokens).
- 100 games: 0.00051 × 100 = **about $0.05**
- 1,000 games: 0.00051 × 1,000 = **about $0.51**
- A full stay in the house (8 rooms) is roughly 8 × $0.00051 ≈ **$0.004** if every room uses its 18 questions.

## One idea to lower cost or latency

Input tokens are about 62% of the cost (3,170 × $0.10 vs 384 × $0.50 per million). Each call repeats the same
long character description of the Landlady. Shortening that system prompt to a few lines should cut input
tokens by about half, saving roughly 30% per game. It should also trim a little latency, because the model
reads less on every call.

A second option is to skip the model for very common questions (for example "Is it alive?") and use a cached
scripted line. That would remove those calls entirely, at the cost of slightly less personal dialogue.
