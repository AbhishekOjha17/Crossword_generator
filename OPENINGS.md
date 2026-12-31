# Can a better first clue unlock the rest of the board?

**Keep printed order as the default.** A different opening changed the score for six of fifteen full-context persona sessions when we tried all eight possible starts. The interest-based rule changed eleven starts but improved zero final scores. The evidence supports testing a suggested first clue in casual play. It gives no reason to change the shared competitive board.

[Downloadable replay](results/opening-replay.html) · [Decisions by day](results/opening-decisions.json) · [All reader results](results/routes-minilm.csv) · [Range across eight starts](results/routes-minilm-sweep.csv)

## Show this example in 30 seconds

Open the replay locally and choose **Show the two-letter chain**. Both sides use the December 27 sports persona, the original matcher and the same eight editorial clues. Compare turns 1, 3 and 4.

| Turn | Start at 5A | Start at 7A |
|---|---|---|
| 1 | Guesses CREASE for INGLIS and misses | Solves DUNNE |
| 2 | Solves BOXING | Passes on SYSTEMS |
| 3 | Solves EXETER | The U from DUNNE changes MATCH to SOUTH |
| 4 | Solves TALE | The S from SOUTH changes CREASE to INGLIS |
| Final with letters | 4/8 | 6/8 |
| Final with letters hidden | 4/8 | 4/8 |

Both paths have three solves after four turns. They have earned different letters. The first path already spent its only attempt at INGLIS. A player who could revisit a clue might behave differently.

This example is the largest observed difference on the rewritten boards. We found it after the sweep. The adaptive policy chose **1D** that day and scored **5/8** for this reader. The example illustrates a mechanism, and does not count as a win for the learner.

## What the experiment holds fixed

We reused the five locked development boards from December 22, 23, 24, 27 and 28. Each date, persona, wording and reader combination gets eight runs. Only the first selection changes. Thereafter the next entry has the most confirmed crossings, ties follow printed order, and a word gets one attempt. Miss limits stay at three, four and six. A suggestion is assumed to be followed. We did not measure actual acceptance.

Five dates × three personas × six readers × two wordings × eight starts gives **1,440 simulated paths** plus 1,440 paired runs with letters hidden from the guesser. Each day's paths reuse the same articles, clues and grid. Treat them as repeated measurements on five boards. The optional product experiment has no write path to the official learning state or the final evaluation.

### Direct policy search

Before each date, choose among six rules using only earlier dates. Begin with printed order. Compare cumulative counts in priority order, maximizing correct first guesses, then solves in the first three attempts, then persona sessions in the target band, then sessions reaching all eight attempts. An exact tie uses the rule order below. The board designer can see answer positions and whether a word appears in its source headline. The guesser only gets the clue, the pattern and its permitted news.

After locking the choices, replay all eight starts. Compute the score of each rule using only the full-context reader on editorial rewrites. Each rule gets one result per persona. This is an offline search using counterfactual simulator feedback. A deployed product would only observe the opening actually taken. Other reader and wording results never enter the update.

| Opening rule | First correct /15 | Solves through turn 3 /45 | Total /120 | All three in band /5 |
|---|---:|---:|---:|---:|
| Printed order | 14 | 42 | 93 | 3 |
| Most crossings | 11 | 38 | 93 | 3 |
| Headline, then most crossings | 15 | 41 | 93 | 3 |
| Own topic, then headline and crossings | 14 | 42 | 93 | 3 |
| Own topic, then headline and cross-topic links | 14 | 42 | 93 | 3 |
| Own topic, then body detail and crossings | 15 | 35 | 93 | 3 |
| Adaptive choice from previous dates | 14 | 42 | 93 | 3 |

On December 28 the learner switched from printed order to a headline entry. Over the previous four dates, headline had 12 correct starts and 32 solves through turn three. Printed order had 11 and 33. The first metric took priority. This changed the starting clue for all three personas to 6A. The full-context reader tied the printed result. Applying that same decision to the original matcher lost three solves across the five-day comparison, **76 versus 79**. The small sample and dependence on the reader make automatic rollout hard to justify.

### Where did the misses come from?

For the printed order on rewrites, group the 120 possible attempts by what the simulator could see and do. An absent word is missing from the tokenized text retained by that reader. A competing guess means the answer occurred somewhere in that view but the reader returned another word. This does not guarantee the passage provided enough context or that the reader admitted the answer to its candidate list.

| Reader | Correct without help on that turn | Saved by letters | Absent | Competing | Pass with answer present | Unreached |
|---|---:|---:|---:|---:|---:|---:|
| Original matcher | 64 | 15 | 23 | 12 | 4 | 2 |
| Full context | 86 | 7 | 24 | 3 | 0 | 0 |
| Opening 100 words | 77 | 6 | 32 | 5 | 0 | 0 |
| Skim 100 words | 79 | 8 | 31 | 2 | 0 | 0 |
| Headlines | 72 | 6 | 39 | 3 | 0 | 0 |
| Context with MiniLM | 85 | 8 | 24 | 3 | 0 | 0 |

In full context, 24 of 27 misses involved words absent from the permitted text. Changing the ranker alone cannot recover those words from the same vocabulary. The creator can instead choose an entry with public headline evidence, or give it a fair route through crossings if the player can generate candidates from beyond the passage. Preserve persona access throughout.

### Two ways to measure crossing effects

**Immediate credit.** At each reached clue, keep the question and reader fixed. Re-evaluate every subset of the letters earned before that turn. Each earlier solve gets its average marginal contribution to correctness over every possible ordering of those letters, the exact Shapley value for the local binary outcome. A trace with two jointly necessary letters assigns half a solve to each. This attributes information on one turn, without trying to infer human thought.

**Complete replay.** Hide all letters from the guesser from the beginning, while the scheduler still tracks solved cells. Later attempts and stopping can diverge. The original matcher gained 15 immediately rescued clues but 16 solves across complete printed-order replays. These two measurements answer different questions. A miss streak can also hit the limit on the last attempt, so the give-up flag and leaving clues unattempted are reported separately.

## Reproduce and inspect

Open **results/opening-replay.html** in a browser after cloning. It is self-contained and includes 720 editorial-rewrite paths. The HTML includes answer keys for review. It contains no raw article bodies, original source-gap prompts or participant records. The other 720 paths use source gaps and are summarized in the CSV.

~~~powershell
python -B -m unittest -q test_routes
python -B -m daily.routes
python -B -m daily.routes --minilm
~~~

The first command reconstructs the published decisions and verifies all 720 paths using the saved replay. The second requires the locked learning snapshots and writes [base results](results/routes.csv), [start sensitivity](results/routes-sweep.csv) and a five-reader viewer in private/routes/index.html. The last command requires the [offline MiniLM setup](CLUE_LAB.md) and rebuilds the six-reader replay. Neither command fetches news or calls a hosted model.

For a human pilot, randomly offer either the printed opening or a suggested clue on the same board. Log whether the suggestion was accepted and whether a first solve occurred within three attempts. Keep the ability to choose another clue. Compare assigned groups, including people who ignored the suggestion. This experiment has no human outcome data.
