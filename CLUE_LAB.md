# What does a high crossword score actually measure?

**The creator met the three-persona target on four of five development days. Rewording the same 40 clues reduced that to one day with the same player.** The grid, answers, articles and persona access stayed fixed. The result is sensitive to how easily a player can retrieve a missing word from the source. It gives us a reason to test clue quality separately before claiming the puzzle is well calibrated for people.

[All reader scores](results/clue-minilm.csv) · [Paired changes](results/clue-pairs.csv) · [Base run](results/clue-contrast.csv)

## Try entry 4A on December 22

Open **private/contrast/minilm/index.html** locally. Select the full context reader and the entertainment fan. The answer is STOKES. The persona sees the cricket headline but cannot inspect that story’s body.

- With the exact headline gap the player supplies STOKES.
- A rewritten clue asks for the England cricketer in the Australian stands. The player chooses CROWDS, a plausible six-letter word from the text but the wrong kind of answer for a person.
- Supplying the first crossed letter S eliminates CROWDS. STOKES wins. The sports fan could already solve the rewrite without that letter.

This exposes a specific weakness. The ranker rewards nearby evidence but has no explicit check that the candidate names a person. A useful follow-up is to compare typed entities with the present ranker on a separate development sample. Keep both the correct and the incorrect switches.

## Controlled measurements

Five learning boards used 18 Guardian stories each on December 22, 23, 24, 27 and 28, 2026. The editorial alternatives in **daily/contrast.json** were written after seeing these boards. This is a development stress test. The automatic creator and official player are unchanged. The experiment leaves December 29–31 out.

**Isolated guesses** use 40 entries × three personas per column. Each starts with a blank pattern or with the first crossed cell along the entry filled correctly. That cell is chosen by position before scoring. A real session may never reveal it.

**Sequential play** starts fresh on each board. Correct answers supply letters. The player prefers entries with more solved crossings, breaks ties by board order and stops at 3, 4 or 6 consecutive misses depending on the persona. In the no-letter control the scheduler still tracks solved cells, but the guesser gets blanks. Diverging guesses can change later order and stopping. Each target day requires all three players to solve five or six of eight.

| Reader | Gap, blank | Rewrite, blank | Rewrite, one letter | Target days, gap | Target days, rewrite |
|---|---:|---:|---:|---:|---:|
| Original matcher | 92 | 64 | 86 | 4/5 | 1/5 |
| Full permitted context | 92 | 86 | 95 | 3/5 | 3/5 |
| Opening 100 words | 83 | 77 | 87 | 3/5 | 3/5 |
| Skim 100 words | 86 | 79 | 89 | 2/5 | 2/5 |
| Headlines only | 78 | 72 | 81 | 3/5 | 3/5 |
| Context with MiniLM | 92 | 85 | 95 | 3/5 | 3/5 |

On rewrites, the original player recovered 22 isolated answers with a supplied letter. In sequential play it solved 79 entries with crossings versus 63 without. The latter difference includes changed paths through the board. An accurate crossing only filters the fixed candidate order in these readers, so zero lost correct answers in the isolated test is expected by construction.

## Which guesses actually changed?

- **Context versus original.** On blank rewrites the context reader gained 27 correct guesses and lost five. Both readers missed 29. They agreed on success or failure 88 times out of 120.
- **Skim versus opening.** Skimming gained two and lost zero across the same word budget. Those changes came on December 24 and 27. Both strategies solved 83 entries in sequential rewrite play. There is little evidence here to prefer one.
- **MiniLM versus context.** Adding embeddings gained zero and lost one, on December 27. The hybrid only rescored sentences with some lexical overlap. It cannot retrieve a paraphrase with zero shared terms. There is no measured benefit from adding this step in this setup.

All readers see permitted headlines. The two capped readers keep up to 100 body words **per permitted article**. Skimming retains the opening sentence and prefers short sentences with names or numbers. These are assumptions about attention. The dataset has plain text and does not measure effects of italics, image placement, font size or eye movements.

The context reader scores the sum of inverse-frequency weights of matching terms divided by the square root of sentence vocabulary size plus five. Multipliers are additive on a base of one, with 0.30 for name-like capitalization, 0.15 for a headline, 0.07 per occurrence capped at four and 0.45 per shared adjacent term. The best occurrence wins. MiniLM multiplies the evidence score by one plus cosine similarity. These are fixed engineering choices. No volunteer data was used to fit them.

## Human check

**Zero volunteer observations in this report.** Browser smoke tests used practice mode. With consent, each session gets five stories, one per day, and one randomly assigned task. Reading lasts up to 45 seconds per story. The article disappears before the question.

| Task | Recorded comparison | Main caveat |
|---|---|---|
| Solve | Success and identical wrong guesses against each reader | Four wording × letter conditions plus a random fifth trial. One story gives a narrower search space than the daily board. |
| Choose | Overlap of up to three chosen words with each frequency shortlist | Readers can pick several reasonable answers. |
| Recall | Target mentions and shortlist overlap in free recall | A word match does not establish factual understanding. |

The extra visibility diagnostic uses the headline and paragraphs on screen for at least 500 ms in total. The browser samples visible area, requiring half a paragraph or 90 pixels, whichever is smaller. It cannot establish attention. This view uses information collected during the trial, so report it separately from blind predictions. The study has no participant identifiers. Count completed sessions, as one person could participate twice. Keep all trials from a session together when assessing uncertainty. The same 40 clues recur across personas and conditions. They are not 120 independent people.

## Reproduce locally

From the repository root after installing requirements and running the five learning rounds, run

~~~powershell
python -B -m daily.contrast
python -B -m unittest -q
python -B -m daily.study --practice --open
~~~

The base viewer is **private/contrast/base/index.html**. The article cache stays private. If a publisher edit changes the sample, the snapshot and board checks in **daily/contrast-lock.json** stop replay. Public CSV files preserve the recorded results even without a matching cache.

For the optional offline comparison, use PyTorch 2.9.1, Transformers 4.57.1 and a locally cached sentence-transformers/all-MiniLM-L6-v2 snapshot at revision c9745ed1d9f207416be6d2e6f8de32d1f16199bf. Run **python -B -m daily.semantic**. It writes the six-reader viewer, paired CSV and raw local traces. No hosted inference ran in this experiment.

For consenting volunteers use **python -B -m daily.study --open** on the local computer. Stop with Ctrl+C and run **python -B -m daily.study --report**. Practice writes to private/practice and volunteer summaries to participants/reader-v1. Both are Git-ignored. OneDrive may sync this folder. Typed responses are processed locally and discarded. Closing early saves no completed record.
