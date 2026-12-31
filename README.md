# Daily news crossword engine

The creator builds a 9×9 crossword from one day’s news. It learns from the attempts of three fixed readers. The goal is five or six correct answers out of eight for **every** reader on the same board.

## Final submission

[One-page write-up](submission/writeup.md) · [Word version](submission/writeup.docx) · [Five-round improvement log](submission/improvement.jsonl) · [Frozen comparison](results/final-comparison.json)

| Puzzle | News date | Sports | Entertainment | Current affairs | All three in range |
|---|---|---:|---:|---:|---|
| [Final 1](submission/final-1.json) | Dec 29, 2026 | 6 | 7 | 6 | No |
| [Final 2](submission/final-2.json) | Dec 30, 2026 | 6 | 6 | 6 | Yes |
| [Final 3](submission/final-3.json) | Dec 31, 2026 | 6 | 6 | 6 | Yes |

The five-round creator won **2/3 unseen dates**. The original editorial ranking won 1/3. Freezing after one update and the fixed visibility rule each won 3/3. The files above are the unedited outputs from the adaptive creator chosen in advance at commit b53b1ad. The comparison used the same daily candidates and fixed reader throughout.

### Verify from a fresh clone

Use Python 3.13 from the repository root. The first two commands require only Python’s standard library. The third is optional if you have the assignment checker.

~~~powershell
python -B -m daily.delivery
python -B -m daily.ablation
python -B check_puzzle.py submission/final-1.json submission/final-2.json submission/final-3.json
~~~

The first command checks grid reconstruction, connected entries, play order, known letters, stopping rules, score totals and agreement with the logs. The second reconstructs the practice comparisons. Neither fetches articles. To run the creator see [Run the assignment](#run-the-assignment). To inspect a game interactively, open the [development replay](results/opening-replay.html) in a browser from your clone.

### What the checks found

All three files passed the supplied checker. The private replay also checked the publication timestamps, matched all 24 filled clues to exact source passages, replayed all 72 attempts and verified that the training and final article sets were disjoint. These checks establish traceability. They cannot measure enjoyment.

On December 29 the entertainment reader solved 2D, a football clue, using YORK from unrelated coverage. Removing YORK from entertainment article bodies in a diagnostic copy changed the guess to YEOH. Removing only the crossing letter left the guess unchanged. Across the three boards, hiding letters did not change the original reader’s solve totals. The [run summary](results/final-summary.json) includes the shorter reading strategies.

The eight answers in each file are distinct. Rob CROSS appears on December 29 and 31 in different articles. Some body excerpts, particularly December 31’s 6D, lack context outside their articles. I preserved the tested clues. A future editorial pass should check for repeats across days, pronouns without context and stray spaces around punctuation before freezing the next version.

## Did five rounds of learning help?

The original creator hit the target on 1/5 development days. The adaptive creator reached 4/5, tying a version frozen after the first update. A fixed rule that counts access to the source text reached 5/5. Later updates improved prediction accuracy but won no additional days. These results describe simulated play.

[Read the comparison](CREATOR.md) · [Inspect all strategies](results/creator-controls.csv) · [Check the final evaluation plan](results/holdout-plan.json)

Run **python -B -m daily.ablation** to reconstruct the results from 375 candidate records without downloading articles or model weights.

## Can changing the first clue unlock two more answers?

With the same sports reader and eight rewritten clues, one route scored 4/8 and another scored 6/8. In the second route DUNNE supplied the U in SOUTH, which supplied the S in INGLIS. Hiding crossings gave 4/8 on both routes. This is a selected development example. The adaptive opening rule tied printed order overall for the full-context reader.

[Read the opening experiment](OPENINGS.md) · [Inspect decisions](results/opening-decisions.json) · [Compare six readers](results/routes-minilm.csv)

[![Two routes on the same December 27 board](design/opening-replay.png)](results/opening-replay.html)

## How sensitive is the evaluator to clue wording?

[Clue lab and volunteer study](CLUE_LAB.md) · [Six reader comparisons](results/clue-minilm.csv) · [Which guesses changed?](results/clue-pairs.csv)

The creator reached the three-persona target on four of five development days. Rewriting the clues on the same boards dropped this to one day with the original player. The clue lab tests how much of the score depends on source wording. These are simulated results.

After learning, run **python -B -m daily.contrast** and open **private/contrast/base/index.html**. For a practice reading session run **python -B -m daily.study --practice --open**. Both use only the five development dates.

## Run the assignment

[Recent experiments and limitations](RECENT.md) · [Five-round log](results/recent-learning.json)

From this folder install the dependencies with **python -m pip install -r requirements.txt**. Run **python -m daily.engine learn --fetch** to collect five December dates and run the creator, fixed personas, baseline and research replays. Rerun with **python -m daily.engine learn** for offline playback. A fresh download may reflect publisher edits. The private cache is outside Git.

Open **private/december/learn/review.html** in a browser to play or inspect attempts. The review file includes solutions and is intended for local review only. Puzzles, evidence, policy and improvement.jsonl live alongside it. The original checker runs automatically if present. Run **python -B -m unittest** for regression checks.

The [frozen plan](results/holdout-plan.json) records the policy, three control strategies and code fingerprints. **python -B -m daily.locked** verifies the public plan. Add **--local** to verify the original practice snapshots and play logs. The completed evaluation used **python -B -m daily.locked --run --fetch** once with those matching inputs. It writes to **private/december/final** and refuses to overwrite completed results. The public submission can be checked without rerunning the final evaluation.

If the original private snapshots and exports are available, **python -B -m daily.delivery --local** verifies the evidence against the local articles, reproduces play and runs the isolated YORK diagnostic. No API credentials are needed for the assignment. The experiments below are optional.


---

# Dubdub · News crossword experiments

This repository contains the first research checkpoint. It measures how word selection changes with the amount of article text, the reading strategy and the model. It also includes a separate test of how a crossing letter affects a fixed crossword player. Results and limitations are in [REPORT.md](REPORT.md).

[Editable Excalidraw design](design/Dubdub-Reading-to-Crossword.excalidraw) · [View the diagram](design/Dubdub-Reading-to-Crossword.svg)

## Run locally

Use Python 3.13. From this folder in PowerShell run

~~~powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe benchmark.py
.\.venv\Scripts\python.exe crossing_lab.py --json results/crossings.json
.\.venv\Scripts\python.exe planner.py
.\.venv\Scripts\python.exe -B -m unittest -v
~~~

On first use, corpus.py retrieves the [DUC-2001 preprocessed corpus](https://github.com/boudinfl/duc-2001-pre/tree/50d432bc3e02e65500fe0ff78a1025e39a43c9a7) and checks the archive SHA-256. The local data directory and individual article decisions stay out of Git. Keep the archive for offline rebuilds. Delete only the generated data/corpus.json when changing the split or parser. This research resplits a test-only corpus, so its scores are internal comparisons, not leaderboard results. Use the original repository's attribution and access terms.

## Compare generative models locally

If Ollama is running with gemma3:4b and qwen2.5-coder:7b already installed, run

~~~powershell
python models.py
python compare.py
~~~

No cloud calls or API keys. A completed request is cached by model digest, prompt, article text and decoding settings. Set aside results/local before changing prompt versions or models. Both models must complete the same panel for compare.py to score it. Six short articles are a diagnostic sample. Try a larger paired panel with models.py --n and compare(n) before drawing broad conclusions.

## Where to inspect decisions

- corpus.py defines the eligibility filter, deterministic similarity groups, input budgets and skim heuristic.
- benchmark.py estimates weights, fits a second tree model, evaluates against frequency and computes paired group bootstrap intervals.
- results/metrics.csv contains development and test runs. results/weights.json stores feature names, coefficients and observation counts. IDF dictionaries and per-document predictions are regenerated locally.
- models.py submits the same text and instructions to both models. compare.py computes exact matches and model overlap.
- crossing_lab.py and planner.py use invented stories. Neither is a submission puzzle. The planner is a sandbox for optional forecasts, separate from model selection.
- The supplied PDF, checker and sample are kept private and unchanged. The research commands work without them.

## Experiment boundary

Reader keyphrases are a proxy for editorial salience. The documents contain sentence and part-of-speech structure, with no screen layout, gaze, actual user scrolls or delayed memory responses. Compare voluntary human word choice, recall and solving independently before interpreting the ranked words as a human model. The official creator must learn from fixed gameplay only. Never use experimental model swaps as official improvement evidence.


## Free hosted runs

Place a fresh OpenRouter key in a locally ignored .env file beside hosted.py using OPENROUTER_API_KEY= followed by the value. The nonempty file value takes priority over the process environment. In a synced folder prefer a Windows user variable if you want to keep the key out of cloud storage. Never paste credentials into issues, prompts or Git. Check with git check-ignore .env before adding any credentials.

~~~powershell
python hosted.py --trial
python hosted.py
python compare.py --hosted z-ai/glm-5.3:free nvidia/nemotron-3.5-super-vl:free
~~~

Only explicitly listed free model IDs are allowed. The client checks the live catalog, sets zero maximum provider prices and never falls back to a paid model. Free availability changes. A 401 requires a valid key. A 429 or unavailable route may require a later retry. Responses are cached without the key in results/hosted. No hosted metrics are generated from partial panels. The free client requests JSON with the same instructions as the local runs, though API decoding capabilities differ.

## Reproduce the exploratory formatting test

Run python repair.py after the local model comparison. This script reuses cached replies. It tries the last visible, legal word from each phrase. A legal token may still be an editorially poor answer. The main table always uses the original strict criterion.

The archive source and DUC reader labels are attributed to Florian Boudin's preprocessed DUC-2001 repository and Xiaojun Wan and Jianguo Xiao, *Single Document Keyphrase Extraction Using Neighborhood Knowledge*, AAAI 2008. Raw corpus files stay outside Git.
