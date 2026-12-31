# What did the creator actually learn?

**It learned to predict the fixed reader better. Continuing to learn did not win another day.** A simple rule that never learns won on all five development dates. The first result supports the learning mechanism. The second exposes how closely the simulated reader follows the wording of the news.

## The key comparison

All three fans have to solve five or six entries on the same eight-word board. Each date gives every creator exactly the same candidate pool, original gap clues and fixed players. We recorded the choices before scoring the candidate pool for this audit.

| Creator | What it knows | Days won /5 | Fans in range /15 | Total distance from 5–6 |
|---|---|---:|---:|---:|
| Editorial | Prominence and number of crossings | 1 | 4 | 16 |
| Fixed visibility | Which source passages each fan can access | 5 | 15 | 0 |
| Stop after day one | Only the first policy update | 4 | 12 | 4 |
| Adaptive | All earlier rounds, updated after each day | 4 | 12 | 4 |

Distance counts how many solves each fan is outside the range. A day with 4, 6 and 8 solves costs three, even though its average is six. The fixed rule was devised after inspecting development behavior. Its five wins describe this sample. They are not evidence that it will win on unseen dates.

### What happened between days one and two?

On December 22, the editorial rule chose seven headline clues and one sports detail. Scores were 8, 7 and 7. The creator saw 21 correct headline attempts, one correct attempt with access to the detailed article, and two misses without it.

Adding one prior hit and one prior miss to each group gave estimated success rates of **22/23, 2/3 and 1/4**. The creator switched from maximizing prominence to minimizing the largest predicted miss of the target band. It still had to produce eight connected, sourced entries. On December 23, it chose four headline clues, two sports details, one entertainment detail and one current affairs detail. It forecast 5.66, 5.24 and 5.24 solves. The players scored **6, 5 and 5**. Repeating the old editorial rule that day scored **7, 7 and 6**.

The fixed visibility rule simply adds headline clues and details in the fan’s own topic. On December 23 it would have picked the same board. The adaptive and one-update creators subsequently picked different boards on December 24, 27 and 28, yet both won each day.

## Where the simple rule breaks

Each cell counts days won out of the same five. Reader changes are evaluation experiments. They never update the official policy.

| Reading strategy | Editorial | Fixed visibility | Stop after day one | Adaptive |
|---|---:|---:|---:|---:|
| Original matcher | 1 | 5 | 4 | 4 |
| First 100 body words per accessible story | 1 | 3 | 2 | 3 |
| Skim 100 body words per accessible story | 1 | 2 | 2 | 2 |
| Context ranker with full permitted text | 1 | 3 | 4 | 3 |

Across 375 candidate records, access counts predicted **343 exact three-person score combinations** for the original reader. They classified 371 boards correctly as inside or outside the target, with four false wins and zero missed wins. This explains why the simple rule is such a strong baseline. When the reader skims, the same counts predict just **33 exact combinations**. A passage can be available to a reader who never reaches the relevant sentence.

### Did additional observations help predictions?

On each of the last four dates, forecast the scores of every candidate using information from earlier dates. There are 272 candidates and 816 persona predictions per reader. Mean absolute error measures distance in words from the observed score. Lower is better.

| Forecast | Original | Opening 100 | Skim 100 | Context |
|---|---:|---:|---:|---:|
| Fixed visibility | 0.087 | 0.744 | 0.800 | 0.173 |
| Stop after day one | 0.457 | 0.851 | 0.895 | 0.513 |
| Adaptive | 0.298 | 0.781 | 0.825 | 0.373 |

The adaptive forecast reduced original-reader error by about 35% compared with stopping after one update. The simpler access count was more accurate. Equal weighting across dates preserves that ordering. Candidates share stories, answers and players, so 816 predictions are not 816 independent trials. The five dates and the deterministic reader limit what we can conclude. No human scores are included.

## Reproduce the comparison

Run **python -B -m daily.ablation** from a clone. It recomputes all board choices, paired comparisons, forecast errors and counts from the public tables. It needs no model or private articles. To regenerate the scores themselves from the original learning snapshots, install the project requirements and run **python -B -m daily.rebuild**. The latter rejects changed news snapshots.

- [Designs](results/board-designs.csv) contain each board fingerprint, original pool position, editorial merit and evidence mix. H denotes a headline. S, E and C denote the three kinds of body detail in sports, entertainment and current affairs.
- [Scores](results/board-scores.csv) are joined by date and fingerprint only after selection. Triples follow sports, entertainment, current affairs.
- [Selections](results/creator-choices.csv) and [totals](results/creator-controls.csv) report all four creators under each reader.
- [Forecast errors](results/creator-forecasts.csv) and [visibility checks](results/visibility-check.csv) include day-level results.

## Decision before the final evaluation

The [saved plan](results/holdout-plan.json) keeps the adaptive creator as the assignment entry because it uses the required five rounds of feedback. All three alternatives remain comparison arms. The primary metric is the number of days all three fans score five or six. Record the outcomes of every arm even if the fixed rule wins. No switching or tuning on December 29, 30 or 31.

Run **python -B -m daily.locked** to check the published plan against the source and learning log. Add **--local** to verify the private training snapshots and recorded updates. Neither command opens the final dates. The plan records source fingerprints rather than packaging a runtime. Publisher changes can prevent exact regeneration. The [frozen evaluation](results/final-comparison.json) is complete. The adaptive creator won two dates, the editorial ranking won one, and each simpler control won three.
