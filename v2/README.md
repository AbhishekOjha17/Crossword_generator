# Dubdub V2 · A crossword that predicts how it will be solved

**Try the [pilot dashboard](pilot.html)** or start with the [video journal](../JOURNEY.md).

Open the [30-date offline simulation](simulation.html) to inspect the first five rounds and switch to thirty. These scores come from the test double. The hosted five-day versus thirty-day comparison is pending. The pilot was excluded from training and used an earlier prompt revision.

The hosted pilot scored 3 / 3 / 3 on 24 attempts. The forecast identified only one actual solve for each fan. Everyone saw HARRY in a retained excerpt, yet all three chose DIRTY. Everyone solved BRENT despite its absence from their excerpts. A stored mention cannot guarantee a correct response. Its absence cannot rule one out either.

V1 stays in daily/. This package reuses its dated article parser, candidate extraction, connected 9×9 search, scoring rules and fixed V1 reader for the matched comparison. All V2 gameplay decisions come from fresh model calls in hosted mode. No neural weights are updated.

## The shortest tour

1. **sources.py** reads Guardian section archives and checks the article publication timestamp in UTC. The collector seeks six unique stories per topic, requires four or more, stores a structural HTML subset and freezes 33 eligible dates. Duplicates across dates and topics are removed. The last three dates are reserved.
2. **memory.py** gives each fan all headline opportunities and only its own topic bodies. It samples whole blocks, applies duplicate fatigue and fits intact excerpts in one daily token budget. Each draw is logged. A player never sees URLs, other packs, answer keys or forecasts.
3. **creator.py** ranks the legal grid pool, then asks the Creator to select a board and explain its choice over two alternatives when available. A separate writing pass sees masked evidence. A blind reviewer searches for rivals and a fact reviewer checks the original evidence. A failed check permits one rewrite. Unresolved failures invalidate the trial.
4. **game.py** saves the sealed forecasts, source fingerprints, proposed dependencies and memory before any move. **play.py** asks each isolated player to choose the next clue, make a legal guess or pass, and cite evidence for specific facts. It reveals only correct letters. The miss limits are 3, 4 and 6 for Sports, Entertainment and Current affairs.
5. **audit.py** independently checks grid geometry, exact source mapping, plays and stopping rules. The supplied assignment checker can also check each puzzle file. **policy.py** accepts a hold or a single approved change. No generated code runs.
6. **experiment.py** freezes versions and resumes completed rounds. **dashboard.py** renders a local HTML file with no external assets. The comparison shows the historical V1 reference separately from the matched test.
7. **replay.py** compares the same forced target with and without visible crossings or news. Both branches omit previous answer strings. The probe cannot affect training.
8. **attention_study.py** measures answer availability in old V1 news. See [measured results](ATTENTION.md). Those are text measurements. **simulator.py** is a test double for plumbing only.

## Run from the repository root in PowerShell

Install once in your Python environment.

```powershell
python -m pip install -r v2/requirements.txt
python -B -m unittest discover -s v2 -t .
```

The tests need no credentials, no network and no private news. For an offline smoke game using the cached Dec 23 V1 news, run the following. A fresh clone needs the dated snapshot first. The live archive can change, so do not overwrite historical evidence.

```powershell
python -B -m v2.experiment pilot
python -B -m v2.replay private/v2/smoke/pilot-weighted-0.12 sports_fan 2 no-news
```

For fresh dates, the following command writes under private/v2/news. It resumes partial collection and verifies an existing manifest. If source dates become unavailable, a new collection might differ. The original development dates Dec 22–31 are excluded.

```powershell
python -B -m v2.sources fetch
```

### Hosted mode and the free account

Use a **confirmed free Groq organization**. The existing variable name is GROK_API_KEY in the local .env or environment. Only Groq model openai/gpt-oss-120b is used. No xAI, paid fallback, third-party tools or automatic provider changes. The script cannot detect account billing status.

Only public news excerpts and game data go into the model inputs. Treat provider responses, memory and raw news as private. Do not publish .env or the private/ and data/ folders.

```powershell
python -B -m v2.experiment pilot --groq-free
python -B -m v2.experiment five --groq-free
python -B -m v2.experiment thirty --groq-free
python -B -m v2.experiment test --groq-free
```

Each stage extends the previous one. A pilot is always outside the experiment. The original engineering pilot used an earlier prompt revision. Running the current pilot creates a separate result. Reprocessing a prior official experiment requires the same code and frozen inputs.

The optional --calls argument limits new provider requests for this invocation. A single local process tracks conservative rolling limits of 9 requests and 7,900 tokens per minute, and 95 requests and 190,000 tokens per 24 hours. Actual capacity is set by the account. See [Groq rate limits](https://console.groq.com/docs/rate-limits). One full study needs multiple daily windows. Only run one process against a given ledger at a time.

Valid responses are cached using a fingerprint of the model, role, settings, input, protocol and policy. The cache stores actions and usage, never model reasoning. Repeating the same command resumes after a budget pause. A quota error, oversized request or unavailable service stops the run. A malformed action gets one correction. A second invalid action stops the trial. Never keep rerunning until a valid wrong guess turns into a right one.

The selected tokenizer is tiktoken o200k_harmony. Its first use can download the public vocabulary under private/tokenizer. The budget applies to intact excerpt text joined by newlines. IDs, public clues and the prompt are outside that cap and count toward provider limits. Offline smoke mode uses a labeled UTF-8 byte estimate by default. Add --exact for the real tokenizer before starting a new offline series.

### Read the saved state

- private/v2/groq/experiment-weighted-0.12/protocol.json pins the inputs, code, model, split, memory settings and starting controls.
- learn/DATE/memory.json records each fan’s excerpts, draw probabilities and post-cap retention. preplay.json records the board decision and expected routes.
- Each fan’s JSON contains the actual order, mask, guessed word, competing guesses, citations and consecutive misses. puzzle.json contains the assignment-shaped game. round.json adds scores, comparisons and the reviewer’s decision.
- frozen/ holds initial, one-update, five-day, thirty-day, recent-five and matched V1 states. The first five chronological updates are shared. A fresh recent-five run learns only from dates 26–30.
- test-*/ folders hold immutable evaluation games. All policies play the same later dates under the same memory draws. Identical state and inputs can reuse the same cached action, so equal policies are not independent replications.
- report.json and dashboard.html refresh after completed rounds. metrics.json summarizes the completed comparison. Receipts reject modified round or puzzle contents when resuming.

### What can change

| Creator setting | Allowed change | Actual use |
|---|---|---|
| Headline count | ±1 within 2–6 | Rank headline versus detail mix |
| Direct clues | ±1 within 1–4 | Assign explicit direct versus indirect writing briefs |
| Topic support | Balanced ↔ one fan topic | Prioritize details for that fan |
| Useful links | ±1 within 0–3 | Rank potential headline-to-detail links and inspect the blind rival each letter can eliminate |
| Discovery strategy | Balanced, topic-first or bridge | Prefer topic entry points or cross-topic links and set the Creator brief |

These are soft targets. A legal board may miss them. An assigned writing style cannot prove that a person found a clue direct. A letter visible before a guess is different from one that eliminates a rival. An isolated replay tests whether removing the letter changes the outcome.

### Measurements and limits

- **Attention** uses 95% headline, 90% heading, 70% first paragraph, 45% next two and 25% later. Emphasis, captions and adjacent figures use 75%. These are experimental starting points. They are not measured human attention. Only semantic HTML survives, not rendered font sizes or real scroll positions.
- **Repetition** uses case- and whitespace-normalized duplicate blocks. Another occurrence gives another chance to notice. A recognized duplicate can end reading of that article with an experimental 15% probability. Paraphrases and repeated names in different events are not treated as identical blocks.
- **Reading comparisons** use --mode weighted, lead, uniform, none or full and --fraction 0.06, 0.12 or 0.24. Full and none override the cap. Large full-context requests may exceed the free minute allowance. Such runs stop without silently shrinking the prompt.
- **Evidence** is checked through exact spans, answer membership, clue length, blocked leaks, lexical anchors, numeric checks, a limited list of ungrounded roles and model review. Free-form semantic entailment and prior knowledge remain imperfect. Inspect ambiguous clues before using them in a portfolio.
- **Quality** needs blinded human judgments. No engagement or human-memory improvement can be inferred from this pilot. One day is one experimental unit, even if three fans make 24 guesses.

