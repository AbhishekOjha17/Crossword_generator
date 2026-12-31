# What makes a word worth putting in a news crossword?

**First research checkpoint · Word selection, reading strategies and crossing decisions**

A full article helped the statistical models identify reader-tagged words. With an equal 96-token budget, our simulated skimmer failed to beat reading from the beginning. The largest surprise was a model comparison that reversed when we changed how multiword names were handled.

This checkpoint measures **overlap with reader-selected keyphrases**. It does not measure remembered facts, human enjoyment, or success on the three final dates. No human pilot has been run. [Architecture](design/Dubdub-Reading-to-Crossword.svg) · [Reproduction instructions](README.md)

## 1. What was measured

We used the [preprocessed DUC-2001 news corpus](https://github.com/boudinfl/duc-2001-pre/tree/50d432bc3e02e65500fe0ff78a1025e39a43c9a7). Its 308 stories come with reader-supplied keyphrases. We created an internal research split from the published test corpus. This precludes comparison to the original benchmark. The corpus is historical and its subject mix differs from Dubdub's daily feed.

- **Data isolation.** Group articles connected by TF-IDF cosine similarity of at least 0.28, then assign whole groups to partitions. There are 145 groups, with 193 stories for training, 48 for development and 67 for testing. The test set contains 36 groups. Similarity grouping reduces duplicate leakage but cannot identify every repeated event. Only the split procedure uses global text similarity. Ranking IDF is fitted on each training subset.
- **Target.** Split reader phrases into individual uppercase alphabetic tokens, keep 3–9 letters and intersect with eligible noun/adjective tokens in the full article. Thus a phrase can yield several hits and an individual token can receive credit even if a full phrase is essential. Repetition of the same word across several reader phrases gets one vote per article. The target remains identical across views.
- **Scoring.** Precision@3 is the number of distinct matches divided by three. Missing slots always cost points. Hit rate is the share of articles with at least one match. Recall divides matches by all eligible reference words. The raw metrics also include the reciprocal rank of the first hit. A match establishes lexical overlap only.
- **Input.** Opening uses the first 96 dataset tokens, including punctuation. Skim uses the first sentence, then favors sentences with proper names and numbers relative to length, restores display order and stops at the same budget. Full uses everything. The POS tags are precomputed on full articles, so limited views are a text-budget simulation, not a new raw-text parser. No real page styles, images, attention traces or headlines are inferred.

## 2. How much did the reading strategy matter?

Test precision@3 on the same 67 stories. Trainable rows use 193 stories and the same features. Every method selected at most three eligible words. View-specific rankers were trained and tested on their respective views, so this compares complete pipelines.

| Selector | Opening | Simulated skim | Full |
|---|---:|---:|---:|
| Frequency, early tie-break | 56.2% | 53.2% | 68.2% |
| Logistic regression | 57.7% | 55.2% | 70.1% |
| Extra Trees, 80 trees | 56.2% | 57.7% | 74.6% |
| Eligible reference words still visible, mean | 61.0% | 53.9% | 100% |

**The skimmer discarded relevant words.** It exposed 7.1 percentage points fewer reference candidates than the opening did. A better ranking algorithm cannot select a candidate that is missing. On the full article, the strongest observed test row has 150 matches in 201 slots. Logistic regression was slightly better on development data (80.6% vs 79.9% for trees), so declaring a permanent winner from the test set would overstate this result.

Paired differences in percentage points use 2,000 resamples of whole test groups, preserving matched article IDs. These are descriptive 95% percentile intervals, with multiple comparisons and no adjustment for model selection.

| Comparison | Difference | Interval |
|---|---:|---:|
| Full minus skim, logistic | +14.9 | +3.4 to +25.2 |
| Full minus opening, logistic | +12.4 | +3.7 to +19.4 |
| Skim minus opening, logistic | −2.5 | −11.7 to +7.1 |
| Full logistic minus full frequency | +2.0 | −6.0 to +8.5 |
| Full logistic minus full trees | −4.5 | −8.5 to −0.6 |

[All metrics](results/metrics.csv) · [Paired intervals](results/uncertainty.json) · [Split and package versions](results/manifest.json)

## 3. Did more training help?

Nested training subsets keep the evaluation stories fixed. The unit is an article, not the number of token rows.

| Logistic training stories | Opening | Simulated skim | Full |
|---|---:|---:|---:|
| 48 | 54.2% | 52.7% | 69.7% |
| 96 | 58.2% | 54.2% | 70.6% |
| 193 | 57.7% | 55.2% | 70.1% |

Full-text gains plateaued in this run. The largest training run used 29,246 candidate rows, including 2,292 positive labels. The full-text logistic coefficient for first-sentence membership was +1.03, while fractional first position had coefficient −2.04. These are conditional log-odds coefficients on different scales. They are neither human attention weights nor probabilities. Correlated predictors such as count and frequency × IDF must be interpreted jointly. [Learned weights](results/weights.json)

## 4. How did model judgment change?

We made 36 local calls using Ollama. Two installed models received the same six short test stories in all three views. The panel used article length and a stable identifier ordering, with no selection by score. The models got no labels or candidate menu. Each model used the same prompt, seed, temperature zero, JSON constraint and 60 output tokens. Invalid words are absent from the visible article, outside the length and alphabet rules, or duplicate. The candidate generators differ from the statistical pipeline, so the two tables do not support a head-to-head leaderboard.

| Local model | Reading view | Legal picks / 18 | Matched / 18 | Median seconds |
|---|---|---:|---:|---:|
| Gemma 3 4B | Opening | 15 | 5 | 6.67 |
| Gemma 3 4B | Skim | 14 | 4 | 8.16 |
| Gemma 3 4B | Full | 16 | 4 | 13.39 |
| Qwen 2.5 Coder 7B | Opening | 8 | 1 | 9.62 |
| Qwen 2.5 Coder 7B | Skim | 7 | 1 | 10.72 |
| Qwen 2.5 Coder 7B | Full | 7 | 2 | 25.08 |

For each article, divide common legal picks by all distinct picks from both models, counting an empty union as zero. The mean overlap was 25.0% for opening, 23.6% for skim and 31.9% for full. Traces reveal both different choices and different rates of following the output contract. The median includes local system load. Six stories do not establish general model superiority.

### Follow-up experiment · A single-word adapter changed the ranking

We inspected invalid replies and found several multiword names. As an exploratory intervention, we kept the original cached replies and selected the last legal, visible, unused token from each proposed phrase. No model calls or labels were used for repair.

| Matched slots / 18 | Opening | Skim | Full |
|---|---:|---:|---:|
| Gemma, strict → repaired | 5 → 5 | 4 → 5 | 4 → 4 |
| Qwen, strict → repaired | 1 → 6 | 1 → 5 | 2 → 8 |

On full text Qwen went from 7 legal picks to 15. The ranking reversed even though both models returned exactly the same text as before. **A format failure was confounded with judgment.** Selecting one token from a name can also destroy its meaning. Keep strict results primary, review answer quality, then repeat the repair comparison on new articles before adopting it.

[Per-article decisions](results/llm_decisions.csv) · [Agreement](results/llm_summary.json) · [Repair results](results/repair.json)

### Hosted API status

The first free-only OpenRouter trials for GLM and Nemotron returned HTTP 401. The key check failed too. No hosted predictions are included in the tables. Grok was excluded by the free-only requirement. Credentials and raw responses stay outside Git.

## 5. Can a single crossing affect four solves?

In a separate fictional fixture only PUNE moves. After PANDYA, P is compatible with PUNE and PURI, while N rules out PURI. The lexical player uses body text only for its own interests. It selects the first compatible capitalized token from a retrieved story. Each order gives each word one chance. Numbering changes with layout, so pairing uses stable clue identity.

| Reader | Mean A → B | Orders in the 5–6 band A → B |
|---|---:|---:|
| Sports | 3.286 → 3.875 | 0 → 18,360 |
| Entertainment | 5.000 → 5.500 | 40,320 → 40,320 |
| Current affairs | 7.000 → 7.000 | 0 → 0 |

Across all 40,320 clue permutations, 504 sports traces gained four solves. The direct solve prevented early abandonment, allowing three later hits. Reversing the cities in the headline erased every sports difference. This control exposed first-mention bias. Neither layout met the all-persona target. The permutations describe one designed fixture, not independent players. [Reproducible traces](results/crossings.json)

## 6. Optional forecasting experiment

The sandbox planner updates six evidence-by-crossing categories with four prior pseudo-observations per category and enumerates score outcomes. For the original synthetic layout, a single in-sample update changed predicted chances of 5–6 for sports, entertainment and current affairs from 40.7%, 56.0%, 58.5% to 46.4%, 81.1%, 29.0%. The weakest forecast became worse. This is a mechanics test only and stays outside the official creator.

## 7. Still untested

1. A fresh human pilot with unaided recall, independent word selection and unprimed play. Log time and exposure only with consent. Independently compare layout cues against an equal-budget text baseline.
2. Real dated ingestion and publisher validation. The first archive access check returned HTTP 403. No publisher body was used as a substitute for the research corpus.
3. Full crossword construction from those dated snapshots, automatic updates driven only by fixed player traces, and paired frozen evaluation on three unseen dates. The synthetic layouts and DUC text experiments are not final puzzles.

The private supplied checker and sample are separate from the benchmark. A checker pass tests structure and play-log consistency. It cannot establish grounding or difficulty.

