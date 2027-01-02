# Dubdub V2 · Five rounds of feedback, and what they did to the frozen creator

The frozen creator met the target on **2 of 3 evaluation days**. A board passes when Sports, Entertainment and Current affairs each solve five or six of eight clues.

| Evaluation date | Sports | Entertainment | Current affairs | All in range |
|---|---:|---:|---:|---|
| 2026-12-30 | 6 | 5 | 5 | Yes |
| 2026-12-31 | 5 | 6 | 5 | Yes |
| 2027-01-01 | 7 | 7 | 5 | No |

On the 2 dates that can be matched to the earlier V1 submission, V1 met the target 2 times and this run 2 times. V1's scores come from the deterministic reader, so that comparison is descriptive.

## What the five rounds did

| Day | Scores | Gap | Edit | Reason |
|---|---|---:|---|---|
| 2026-12-25 | 8 / 7 / 7 | 4 | hold | All three readers are over the band (sports_fan 8, entertainment_fan 7, current_affairs_fan 7) with attempts 8 each, so we hold the settings |
| 2026-12-26 | 7 / 6 / 5 | 1 | focus to current_affairs | sports_fan is over the band with 8 attempts (1 empty, 0 wrong), so focus is set to the lowest in‑band reader's topic (current_affairs) |
| 2026-12-27 | 5 / 6 / 5 | 0 | hold | All three readers are in band (sports_fan 5, entertainment_fan 6, current_affairs_fan 5) with attempts 8, empty 2, wrong 1/0/1 respectively, so no setting change. |
| 2026-12-28 | 6 / 7 / 6 | 1 | focus to sports | entertainment_fan is over the band with 8 attempts, 1 empty, 0 wrong |
| 2026-12-29 | 5 / 4 / 5 | 1 | focus to entertainment | entertainment_fan is under the band (score 4) with 8 attempts, 2 empty and 2 wrong guesses, so focus is set to entertainment |

The policy at freeze time differs from the starting policy in: focus balanced to entertainment.

## Compared with the two earlier runs

| Run | Reviewer | Headline slots | In range | Gap per day |
|---|---|---:|---|---|
| Control | held all five rounds | 4 | 2 of 3 | 3, 0, 0 |
| Previous submission | five free choices | 4, then links 2 | 0 of 3 | 1, 1, 1 |
| This run | the fixed table | 3 | 2 of 3 | 0, 0, 2 |

The control and the previous submission were equally far from the band in total, three points each, but the control cleared all three readers on two days while the previous submission never did. This run is the only one of the three that is both inside the band twice and within one point on its failing day.

## What the reviewer does now

The reviewer applies a fixed table instead of choosing freely: hold when all three readers are in band; read the trace, where an empty guess means no candidate was found and a wrong guess means the clue misled; move focus when the gap is two-sided; move headlines only toward the composition with the best measured pass rate, and stop there; one edit per round, with a reason that names the reader, its side of the band and the attempt counts it read.

On the five score triples from the previous submission the table cannot reproduce any of the five choices it made, including the one that pointed focus at the reader already solving 8 of 8.

## What decides a score

| Clue type | Solved | Rate |
|---|---|---|
| Headline | 78 / 78 | 1.00 |
| Body, the reader's own topic | 38 / 38 | 1.00 |
| Body, another topic | 24 / 76 | 0.32 |

A reader's score equals its headline slots plus its own-topic body slots plus the outside clues it happened to solve, and that holds on 24 of 24 fan-days. Every point a reader lost came from a clue outside its own topic, where its permitted text holds no article body.

## Why the score moves without the policy moving

With the measured outside rate of 0.32, a board gives a reader `headline slots + own-topic body slots + Bin(outside clues, rate)`. On the three frozen boards that puts the expected chance of passing at 0.40, 0.40, 0.40 per board.

## Forecast

The recorded forecast is the ranker's own expected score per reader. It is off by 0.94 words per reader on average and +0.43 against the actual score, so the ranking model is close but slightly low.

## Limits

- Three evaluation days, one board each.
- The model treats the three readers as independent. They share a board, so bad days cluster.
- These are simulated readers with a fixed retrieval rule. No human solving was measured.
- The run used 44 Groq API calls.
