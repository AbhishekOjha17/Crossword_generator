# Dubdub V2 · Issue log

**Started 1 January 2027.** This is the working record for the hosted experiment. Add entries as they happen. Preserve the first observation and append the resolution. All times use India Standard Time. The November and December dates refer to the news, not the execution date.

**Scope** — Groq, openai/gpt-oss-120b, one confirmed free account. The baseline commit was ffc1c17. The first learning date is 18 November 2026. The [journey log](../JOURNEY.md) explains the design. [The pilot](pilot.html) and [the offline rehearsal](simulation.html) are separate experiments.

## 1 January 2027 · Live run

### 01 · All eight source matches were disputed — corrected before play

The initial reviewer first rejected the clues, then claimed that none of the eight answers appeared in its evidence. The passages contained all eight. For example, LAW appeared as part of KP Law. This stopped the first attempt before play.

We now verify whole words independently of capitalization and send the original spelling, reference, clue and rival together under the same entry ID. The reviewer still judges whether the wording points to that answer. A test covers mixed case, reordered inputs and the difference between Law and lawyers.

**Check** — the next review identified one ambiguity instead of eight missing references. This confirms that the symptom changed. It does not establish why the provider made the first mistake.

### 02 · The writer copied the missing-word marker — corrected before play

After the reviewer challenged the KP Law clue, the writer included the literal hidden-word marker in both its rewrite and its format correction. The no-blanks check rejected both. No moves were recorded.

The rewrite request now sends text before and after the answer as separate fields, with its required length. The next accepted rewrite used neither the placeholder nor a blank. The original writing pass remains masked.

### 03 · A market debut became a launch site — partial fix

An early clue treated a stock-market debut as a literal launch location. The supplied reference did not establish a launch site. The lexical guard now catches a short list of unsupported place terms in addition to dates, occupations and nationalities.

**Open limitation** — the accepted 3D clue still reads awkwardly and could suggest a physical launch. The 2A wording could invite the full firm name. Both are recorded as editorial concerns. No accepted clue was edited after play began. Passing these checks cannot establish human fairness.

### 04 · Impossible planned crossings — separated before play

The planner's first response supplied all eight turns for each fan, but included edges from donors that it predicted would remain unsolved. The correction omitted likely missed entries from the order entirely. The original strict validator rejected both plans.

We retained the complete first forecast and partitioned its edges before the first player turn. Of 21 proposed links across three fans, seven could supply letters under the forecast. The other 14 remain under unsolved_donor_edges. Backward edges, duplicate links, nonexistent crossings and incomplete orders still fail validation.

**Reproducibility** — the failed drafts remain private. We verified eight matching requests against their original full request fingerprints and reused their hosted responses under the new protocol. No new answer, predicted solve or guess was manufactured. The accepted forecast was saved before play.

### 05 · Development examples influenced the first learning date — disclosed

The revised writer instructions use examples drawn from day-one source material. This was a development choice made during pre-play debugging. It gives the writer hints about how to phrase those specific entries. Day one is a learning observation, not an unbiased evaluation of generalization.

None of the three reserved test dates contributed examples to the writer. Keep this prompt version fixed across checkpoints. Any future prompt redesign needs its own protocol.

### 06 · Groq rejected generated JSON — recovery verified on Sports

Groq stopped a turn with HTTP 400 before returning a usable action. The first interrupted request succeeded on resumption. A later request on Sports turn seven failed twice with json_validate_failed. The transport originally handled this only as a service pause, so the ordinary format correction never ran.

For that exact interrupted request, we recorded the provider error with a null action in the private cache. The normal validator then requested its one allowed format correction. Groq returned a legal pass. The provider error itself cost no miss. The six earlier legal moves were preserved. The player stopped after seven attempts and three consecutive misses.

**Open limitation** — the null-action recovery was a documented intervention for that fingerprint. The pinned provider implementation still pauses on HTTP 400. Do not turn service errors into player passes, or retry a legal guess because it was wrong.

### 07 · The score hid the forecast error — observed

Sports was forecast to solve LAW, MANFRED and PREM. It actually solved PATTINSON, PALANTIR and MANFRED. The score was exactly 3 as forecast, but only one predicted answer matched. PREM was never reached. An unreached entry is different from an attempted miss.

The three private packs retained different text but contained the same four board answers. This is a limitation of one board and draw. It does not prove that the reading strategies behave identically on other dates.

### 08 · Repeated JSON failures during Entertainment — recovered

The same provider validation error interrupted Entertainment turns 2, 5, 6 and 7. For the first three we identified the failed request from the exact saved history and recorded a null response. A temporary run helper recorded the fourth directly from the provider error code. The existing one-correction branch then made a new request for each invalid format. These recovery steps did not invent guesses or change scores.

Entertainment finished eight attempts with five correct. The forecast named PATTINSON and LININGS. Only PATTINSON was among its five actual solves. Both Sports and Entertainment reached LAW with the mask L··. Sports guessed LPA. Entertainment guessed LAW. Identical letters did not produce identical guesses.

**Follow-up** — preserve the failed-request markers locally. The standard runner can replay these records. If new server-side JSON failures occur, capture their code before applying the existing correction rule. The temporary helper is separate from the pinned experiment code. Include automatic handling in the next provider revision, with tests for a second invalid response and unrelated HTTP errors.

### 09 · Free request budget stopped day one — paused

The local rolling 24-hour ledger reached 95 request reservations, including the pilot's 45 and 50 from this session. It counted 170,817 tokens including reservations for failed calls. This is a local safety meter, not an invoice. The run stopped on request count. No extra keys, paid models or fallback providers were used.

The local guard is deliberately below the [published Groq free limits](https://console.groq.com/docs/rate-limits). The first local slots reopen around **2 January 2027 at 5:04 pm IST**. All 45 pilot reservations should have aged out by **5:21 pm IST**. Provider availability can differ.

**Checkpoint** — Sports 3/8, Entertainment 5/8, Current affairs in progress after four moves. Zero completed learning days. No postgame review, policy update, day-five freeze or day-thirty freeze. The reserved dates have not been played. See the [partial dashboard](live.html).

**Verification** — replay with network disabled matched the saved board, forecast, Sports trace and Entertainment trace. The first missing request was Current affairs turn 5. The local meter and exact memory packs remain private. All 28 tests passed. The dashboard was checked at 375 and 1240 pixels.

**Resume** — use the existing working folder, the same Groq free account and the command below after capacity returns. The command continues the five-day and thirty-day series and saves the intermediate states. It does not start the held-out games.

```powershell
python -B -u -m v2.experiment thirty --groq-free
```

Use only one runner. Keep the pinned files unchanged until a new protocol is declared. A fresh Git clone alone lacks the private cache and cannot resume the exact run.

## Record for the next issue

Append the date, learning day, fan and turn. Record what happened, the effect on the experiment, what changed, how the result was verified and what remains open. Keep credentials, article bodies and provider envelopes outside this file.

### 10 · 1 January 2027 · Day one, Current affairs and review

Groq rejected the JSON on Current affairs turn five. The existing correction path succeeded. Offline replay matched all three completed traces and the sealed forecast. There were 23 valid attempts across the three fans.

The original daily guard stopped progress before a provider rate error. Request 101 returned a reviewer response without the mandatory evidence ID. Its proposed answer leak was never applied. Only the pre-existing validator can approve a change.

The [continuous runner](operations/README.md) records attempts, keeps one key per process and respects provider cooldowns. The per-minute estimate includes the maximum possible output. A short local wait can happen even when Groq still has capacity. Check [current progress](PROGRESS.md) for completed rounds.


The corrected review chose **hold**. Its prediction assumed a switch to sports, and it cited Sports turn 1 about PATTINSON while discussing OFGEM. The validator checked that the turn existed but missed both inconsistencies. Treat the prose as unverified. The saved policy stayed unchanged. We kept the original validator for comparability.


### Resume worker · 2027-01-01 22:11:45 IST

The validator rejected the model response after one format correction.

### Resume worker · 2027-01-01 22:19:33 IST

The resume worker stopped on ModuleNotFoundError.

### Resume worker · 2027-01-01 22:45:16 IST

Planner correction for sports_fan omitted 1 impossible or repeated links. Raw response retained. Forecast order and solves unchanged.

### Resume worker · 2027-01-01 22:45:16 IST

Planner correction for entertainment_fan omitted 1 impossible or repeated links. Raw response retained. Forecast order and solves unchanged.

### Resume worker · 2027-01-01 22:45:16 IST

Planner correction for current_affairs_fan omitted 1 impossible or repeated links. Raw response retained. Forecast order and solves unchanged.

### Resume worker · 2027-01-01 22:48:22 IST

Groq rejected generated JSON for entertainment_fan, turn 4. Saved a null action for the existing format validator. The provider error costs no miss.

### Resume worker · 2027-01-01 22:48:22 IST

The validator rejected the model response after one format correction.

### Resume worker · 2027-01-01 22:49:47 IST

The pinned study protocol or code changed.

### Resume worker · 2027-01-01 22:49:57 IST

The pinned study protocol or code changed.

### Resume worker · 2027-01-01 22:52:51 IST

The pinned study protocol or code changed.

### Resume worker · 2027-01-01 22:54:07 IST

Restored the exact pinned player prompt after a typo. Allow up to two identical transport retries when Groq supplies no JSON on a player correction. Separate cache entries preserve failed attempts. No valid action is retried.

### Resume worker · 2027-01-01 22:54:22 IST

Groq rejected generated JSON for entertainment_fan, turn 5. Saved a null action for the existing format validator. The provider error costs no miss.

### Resume worker · 2027-01-01 22:55:23 IST

Groq rejected generated JSON for entertainment_fan, turn 6. Saved a null action for the existing format validator. The provider error costs no miss.

### Resume worker · 2027-01-01 22:55:27 IST

Groq rejected generated JSON for entertainment_fan, turn 6. Saved a null action for the existing format validator. The provider error costs no miss.

### Resume worker · 2027-01-01 22:56:25 IST

Groq rejected generated JSON for entertainment_fan, turn 6. Saved a null action for the existing format validator. The provider error costs no miss.

### Resume worker · 2027-01-01 22:56:28 IST

Groq rejected generated JSON for entertainment_fan, turn 6. Saved a null action for the existing format validator. The provider error costs no miss.

### Resume worker · 2027-01-01 22:56:28 IST

The validator rejected the model response after one format correction.

### Resume worker · 2027-01-01 23:13:24 IST

Protocol deviation: retry sent with max_completion_tokens=1400.

### Resume worker · 2027-01-01 23:13:27 IST

The validator rejected the model response after one format correction.

### Resume worker · 2027-01-01 23:16:24 IST

The resume worker stopped on ModuleNotFoundError.

### Resume worker · 2027-01-01 23:19:45 IST

The validator rejected the model response: Invalid player output after retry: guess must match visible letters

### Resume worker · 2027-01-01 23:24:12 IST

Protocol deviation: entertainment_fan, turn 6, 2D: guess ARMCO broke visible letters twice. Scored as a pass (miss).

### Resume worker · 2027-01-01 23:34:56 IST

The resume worker was interrupted.

### Resume worker · 2027-01-01 23:39:31 IST

Groq connection interrupted. The request was metered locally.

### Resume worker · 2027-01-01 23:43:24 IST

Groq rejected generated JSON for sports_fan, turn 4. Saved a null action for the existing format validator. The provider error costs no miss.

### Resume worker · 2027-01-01 23:44:25 IST

Groq rejected generated JSON for sports_fan, turn 5. Saved a null action for the existing format validator. The provider error costs no miss.

### Resume worker · 2027-01-01 23:47:29 IST

Groq rejected generated JSON for entertainment_fan, turn 4. Saved a null action for the existing format validator. The provider error costs no miss.

### Resume worker · 2027-01-01 23:48:26 IST

The validator rejected the model response: Invalid player output after retry: citations are required with excerpt or mixed support only
