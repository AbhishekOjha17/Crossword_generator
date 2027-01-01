# Dubdub • How we went from matching words to designing a game

**Video journal 02 · V1 through commit 48a6ba0 · V2 pilot and offline tests**

**Latest update** — [Hosted day one](v2/live.html) is in progress. See [the issue log](v2/ISSUES.md) and section 9. Sections 1–7 preserve the earlier design review and its original predictions.

**Opening line** — “We hit the target after one update. Then a rule that never learned beat us. That made me question what we were measuring.”

The challenge is to give three different fans the **same** eight-entry crossword. Each should solve five or six. Seven is too easy. Four is too hard. One average can hide both problems.

**At the design review** — V1 played five learning dates and three frozen dates. V2 has design decisions, a proposed experiment and a screen preview. There are zero V2 games and zero recorded human play sessions in this evidence.

This log reconstructs the decisions from our conversation, saved reports, Git history and round records. It is a decision history, not a verbatim transcript. Keep adding dated entries at the bottom. The old proposal in Dubdub-V2-design.md remains historical. The five controls below supersede its fifteen.

## 1 · The first screen for the video

Open **Dubdub-comparison.html** alongside this file. The first view shows the entire curve. Pick a round to see every attempt. All dates below are in December 2026.

Read triples in **Sports / Entertainment / Current affairs** order. The gap is the sum of each fan’s distance from 5–6. Lower is better. For 8/7/7 the gap is 2 + 1 + 1 = 4.

| Round | Day | V1 predicted before play | V1 played | V1 gap | Old editorial rule, same day | V2 prediction → play |
|---|---|---|---|---:|---|---|
| 1 | 22 | No forecast | **8 / 7 / 7** | 4 | 8 / 7 / 7 | Unplayed |
| 2 | 23 | 5.66 / 5.24 / 5.24 | **6 / 5 / 5** | 0 | 7 / 7 / 6 | Unplayed |
| 3 | 24 | 5.88 / 5.88 / 5.88 | **6 / 6 / 6** | 0 | 7 / 8 / 7 | Unplayed |
| 4 | 27 | 5.91 / 5.91 / 5.91 | **6 / 6 / 6** | 0 | 6 / 5 / 5 | Unplayed |
| 5 | 28 | 5.93 / 5.93 / 5.93 | **6 / 6 / 6** | 0 | 8 / 8 / 8 | Unplayed |

| What we want to know | V1 measured | V2 status or test |
|---|---|---|
| How soon did everyone reach 5–6? | Round 2, after one update | Pending. Use the same rule. |
| Did it last? | Second consecutive hit at R3. Four straight hits through R5. | Report first hit, first consecutive pair and last three rounds. |
| How often did it work? | 4/5 learning days, 12/15 fans. Frozen 2/3 days, 8/9 fans. | Report counts on a common test set. |
| What learned? | A board selection rule and three estimates of answerability. | Proposed reviewer changes the creator’s decisions. LLM weights stay fixed. |
| Did people enjoy it more? | Unknown. We have solver outcomes only. | A blind human comparison is required. |
| Did 30 days help? | No 30-day V1 run. | Compare two saved V2 policies on identical future dates. |

The five dates contain different news. The curve mixes learning and difficulty. Compare creators on **the same date** before attributing a change to learning.

### What changed each evening

H means the source was a headline. B means the fan could read the source body. O means it was another topic’s body. Each fraction is cumulative correct / attempted **after** that round. Access does not guarantee knowledge.

| Round | Available layouts | H / B / O outcomes | Board that day | Decision carried forward |
|---|---:|---|---|---|
| R1 | 103 | 21/21 · 1/1 · 0/2 | 7 headlines + 1 details | Replace prominence with a rule protecting the fan furthest from target. |
| R2 | 89 | 33/33 · 5/5 · 0/10 | 4 headlines + 4 details | Refresh estimates. The extra sports detail gave Sports six. |
| R3 | 114 | 48/48 · 8/8 · 0/16 | 5 headlines + 3 details | Keep the rule. One detail per topic worked. |
| R4 | 16 | 63/63 · 11/11 · 0/22 | 5 headlines + 3 details | Update counts despite only 16 legal options. |
| R5 | 53 | 78/78 · 14/14 · 0/28 | 5 headlines + 3 details | Save the estimates and freeze. No learning on the next three dates. |

**Round 1 → 2, the concrete change.** V1 started by favoring prominent answers and crossings. Almost everybody could solve the first board from headlines. The creator added one imaginary hit and one miss per group to avoid absolute certainty from small counts.

That gave H = 22/23, B = 2/3 and O = 1/4. It scored each legal board using those rates and minimized the worst predicted distance from the range among the three fans.

Round 2 chose four headlines, two sports details and one detail in each other topic. For Sports that predicts 4 × 22/23 + 2 × 2/3 + 2 × 1/4 = **5.66**. The old rule scored 7/7/6 that day. The new one scored 6/5/5.

**Rounds 3–5.** The creator kept changing its estimates. The common forecast moved from 5.88 to 5.91 to 5.93. It picked different boards from the one-update version on all three days. Both versions still won all three days.

**The honest surprise.** Across 272 eligible boards on dates 2–5, the average prediction error fell from 0.457 solves with one update to 0.298 with continued learning. A fixed rule counting visible evidence got 0.087. The 816 predictions share four dates. They are not 816 independent tests.

| Creator with the original V1 players | Learning wins | Frozen wins |
|---|---:|---:|
| Editorial, no updates | 1/5 | 1/3 |
| Count accessible headlines and own-topic details | **5/5** | **3/3** |
| Freeze after the first update | 4/5 | **3/3** |
| Keep updating through five rounds | 4/5 | 2/3 |

We designed the visibility rule after inspecting development behavior. It is a strong comparison. It also reveals how closely V1 players followed the source text. On the same five dates, switching to a 100-word skim reduced its wins from five to two.

### The frozen test and the best failure to show on camera

Dec 29 gave **6/7/6**. Dec 30 and 31 both gave **6/6/6**. All three puzzles passed the structural checker. Legal grids and good gameplay are separate results.

The unexpected seventh Entertainment solve on Dec 29 was **YORK**. Its clue came from sports. The name also appeared in entertainment coverage. Removing its crossing Y alone still left YORK. Hiding YORK from the accessible entertainment bodies while restoring Y produced YEOH.

That is why we should track the other places where an answer appeared. “Outside the source topic” was a bad shortcut for “unavailable.” CROSS also recurred on Dec 29 and 31. Flag repeated answers across games separately from repeated facts while reading.

**Evidence trail** — CREATOR.md, results/creator-choices.csv, results/creator-forecasts.csv, results/final-comparison.json, submission/ and the local private/december/learn audit records. The screen contains only derived play records. Keep full news snapshots and keys private.

## 2 · The decisions that got us here

| Stage | Who wanted what | Decision and evidence | Alternative and reason |
|---|---|---|---|
| Original idea | You wanted more than two models scoring each other. | Separate what a reader can see, what they solve and how the creator adapts. | A second tunable judge could move the goalposts while the creator learns. |
| Learning method | You raised actor–critic, direct search and credit for single changes. | V1 enumerates legal alternatives and chooses using estimated scores. Replay one intervention at a time for credit. | No neural critic was trained. Five days give little evidence for fitting a value function. Revisit if longer games produce enough independent trajectories. |
| What readers value | You asked about headlines, type, images and repetition. | We first measured word selection against reader keyphrases. Then we simulated reading limits. | Human keyphrases cannot tell us which paragraphs people actually looked at. |
| Models and cost | You wanted hosted models, free only, and model comparisons. | V1 has a small local selection experiment. Early free hosted attempts failed authentication. Later Groq model access was checked separately. | No paid fallback. No claim that a successful key check proves generation or play. |
| Assignment dates | You asked for recent news and gave Jan 1, 2027 as submission. | Use five December dates for learning, then three reserved dates including Dec 31. | Keep historical DUC for word selection only. |
| V1 engine | I implemented deterministic clues, players and updates. | Easy to replay, audit and freeze. It exposed the visibility shortcut. | This missed your intent for real LLM decisions and enjoyable clues. Preserve it as the control. |
| Clue and crossing tests | We tried rewrites, semantic matching and different openings. | Wording and order changed play. The best starting move depended on the fan. | A high solve count alone cannot establish fun. |
| V2 direction | You specified LLM players, clue writing, review and discovery planning. | Keep hard checks in Python. Use the proposed Groq-hosted openai/gpt-oss-120b for decisions, subject to free availability. | A model’s age alone cannot rule out guessable names or prior knowledge. |
| Memory | You selected exact Python excerpts before play. | Keep intact, budgeted spans with source IDs and qualifiers. | Drop the LLM summarizer. It could introduce facts or accidentally hint at answers. |
| Editability | You selected approved strategies during learning and separate tests for new code. | A reviewer proposes an auditable change. A separate sandbox can evaluate a new technique later. | No live self-editing during the comparison. |
| Scope | I proposed eight role groups and fifteen controls. You asked to simplify. | I now propose three prompt roles and five controls. The final selection is still yours. | Fewer moving parts make a failure explainable. |
| Video | You chose the five-round curve first, plus expected vs actual features. | The offline preview opens on all five rounds and lets you inspect each play. | Keep unplayed V2 cells empty until we have real runs. |
| Ownership | You own design approval and GitHub pushes. | Keep V1 intact. Add documentation separately. | No keys, private news or raw provider logs in Git. |

### Where the data comes from

**Keyword research.** The [preprocessed DUC-2001 collection](https://github.com/boudinfl/duc-2001-pre/tree/50d432bc3e02e65500fe0ff78a1025e39a43c9a7) includes reader keyphrases. We grouped similar articles and split 308 stories into 193 training, 48 development and 67 test stories. The largest training set had 29,246 candidate rows with 2,292 positives. These are our internal splits.

**Daily game.** V1 requested Guardian pages, parsed article HTML with BeautifulSoup, checked UTC publication dates, removed duplicates and saved fixed snapshots. Six stories per topic × three topics × eight dates = 144 story slots. Flat text lost the typography and image positions V2 needs.

**Creator.** V1 finds eligible 3–9 letter capitalized terms, blanks them in their source and searches a limited set of legal connected 9×9 grids with eight entries from distinct stories. The creator cannot see future plays.

**Player.** Each fixed fan sees all headlines plus full articles only in their own topic. The matcher uses textual overlap, nearby words and letters. It starts in printed order, then prioritizes filled letters. A pass counts as a miss. Sports, Entertainment and Current affairs stop after 3, 4 and 6 consecutive misses respectively. Unreached entries stay separate.

### Experiments worth showing, in Git order

| Evidence | What we tried | What happened |
|---|---|---|
| 4cf625e · REPORT.md | Frequency, logistic regression and Extra Trees on full text | 68.2%, 70.1%, 74.6% precision among three picks. |
| Same study | Logistic on opening, simulated skim, full | 57.7%, 55.2%, 70.1%. The skim did not clearly beat the opening. |
| Same study | 48, 96, 193 training stories | Full logistic scored 69.7%, 70.6%, 70.1%. More data did not guarantee progress. |
| be145a4 · results/llm_summary.json | 36 Ollama calls across six stories and three views | Strict full-text matches were 4/18 Gemma 3 4B and 2/18 Qwen 2.5 Coder 7B. Reinterpreting the same outputs with a repair rule gave 4 and 8. Scoring changed the ranking. |
| crossing_lab.py · synthetic | Change the crossing in a fictional PUNE puzzle | 18,360 of 40,320 Sports orders reached the band after the change, up from zero. Reversing the headline order removed the effect. |
| b8c7a33 · RECENT.md | Start a five-day engine with real news | The adaptive creator hit the band on four days. The editorial rule hit once. |
| e1c6321 · CLUE_LAB.md | Rewrite 40 clues and test six readers | Across 120 isolated attempts the original matcher fell from 92 to 64 correct. Full-context matching got 86 on rewrites, MiniLM 85. The original matcher’s winning boards fell from four to one. |
| ad259a2 · OPENINGS.md | Try 1,440 opening paths and matched runs hiding letters | One path gave DUNNE → U → SOUTH → S → INGLIS. A six-versus-four result became four each without the letters. This was a replay, not the official turn order. |
| b53b1ad · CREATOR.md | Compare no learning, one update and continual updates | Prediction improved. More practice wins did not follow. |
| 48a6ba0 · submission/ | Lock the creator and run three previously reserved dates | Two days hit. All three grids passed validation. |

**Folder guide** — daily/ runs the dated engine. data/ supports word research. results/ holds measurements. design/ holds visual explanations. private/ holds local evidence. submission/ is the frozen handoff. Root test files protect the rules. Read REPORT.md for methods, CLUE_LAB.md for wording, OPENINGS.md for paths and CREATOR.md for learning.

## 3 · V2 proposal for your review

### Three LLM jobs, five separate actors

**Creator · essential, one actor**  
Reads the dated evidence, picks facts, writes interesting 3–10 word clues and chooses a legal board.  
Commits a predicted path for each fan before play, without seeing the actual memory draws.

**Player · essential, three isolated actors**  
Sports, Entertainment and Current affairs each get a private memory, public puzzle and their own earned letters.  
Each chooses the next clue and guesses or passes. No answer key, feedback from other fans or expected path.

**Reviewer · essential, one role with fresh contexts**  
Checks for rival answers blind, then verifies facts with evidence in a separate pass.  
After play, reads the audit, explains a mismatch and proposes one approved change or holds.

**Merge** the news editor, clue writer and board architect into the Creator. Merge blind review, fact review and gameplay analysis into separate passes of the Reviewer. Never reuse an answer-aware conversation for a blind task.

**Skip for now** a summarizer, learned critic, live coding agent and second judge. A second reviewer is useful later to measure disagreement on ambiguous clues. Five actors does not mean five API calls.

**Python enforces the game.** It captures sources, samples exact memory, enumerates legal layouts, verifies actions, reveals letters, records logs and freezes state. It cannot choose a fan’s move or approve a creative clue on its own.

### The fixed reference rule

> Use supplied references for every specific claim. General vocabulary, grammar, spelling, common word senses and deductions from visible letters are allowed. Supply an eligible evidence ID for a dated fact. If the evidence is insufficient, label a wordplay guess or pass. Never invent an event, identity, score, quote, location or relationship.

- The Creator and fact Reviewer must link the answer and each factual part of a clue to an exact dated span. Preserve negation and uncertainty. Reject unsupported clues before play.
- “Cross” can mean angry. Saying who beat Greaves needs a source. A draft such as “Greaves’ darts conqueror, or just angry?” needs that check before use.
- The Player can cite only IDs in its own locked pack. Record a general-language or letter-only guess as such. No web, code tools, future dates, hidden titles or source URLs that reveal the answer.
- Check IDs and quoted text mechanically. Have the Reviewer check meaning. Log questionable cases for human inspection. These checks cannot prove which facts the model had memorized.
- A malformed response gets one format-only retry with the same inputs. A second failure invalidates that trial. Never convert a service failure into a player miss or retry a legal wrong answer.
- Run a separate no-news control with identical clues and letters. A correct answer there is evidence of a possible shortcut, not proof of prior knowledge.

### Exactly five controls the Reviewer can change

These are **proposed design bounds**, not estimated human constants. Each target concerns one eight-entry board. Save requested and achieved counts independently. Hard legality and evidence checks always win.

| Control | Start and permitted moves | What it changes | Evidence to watch next |
|---|---|---|---|
| 1 · Context depth | Start at 4 headline facts. Move by one within 2–6. | Remaining facts come from article details. Never enlarge player memory. | Are shared facts making all fans overshoot? |
| 2 · Clue directness | Start at 3 direct clues. Move by one within 1–4. | A direct clue states a defining anchor. An indirect clue uses a second meaning or inference. | Do fans with the right excerpt still pass or pick the same rival? |
| 3 · Topic support | Balanced → favor one named topic → balanced. | Give the chosen topic first claim on one flexible detail slot at the same depth. | Does the underserved fan get a usable early solve? |
| 4 · Useful crossings | Start at 2 links. Move by one within 0–3. | Prefer a crossing that eliminates a recorded rival and has an earlier plausible source. | How many planned letters arrive before the target attempt and change its result? |
| 5 · Discovery strategy | Start balanced. Switch to topic-first or cross-topic bridge, or back. | Rank layouts by independent starts, early own-topic solves or links from one topic to another. | Which entry is actually opened, and which later solves depend on it? |

Control 3 changes **which stories enter**. Control 5 changes **how the chosen stories connect**. If an identical candidate set cannot realize a strategy, log the conflict and hold.

Keep the other ten ideas as checks or measurements. Log news dependence, retrieval location, predicted exposure, wordplay, clue length, specificity, proper names, cross-topic links, path depth and alternate starts. Do not tune them independently.

### Exactly what the Reviewer may do

1. **Before play**, flag rivals blind. Then accept, reject or request one source-backed rewrite. Revalidate the replacement. If still invalid, exclude that entry before board selection.
2. **After play**, inspect only completed learning rounds. Identify the first useful mismatch per fan, cite turn IDs, and give a competing explanation.
3. Request a separate paired replay hiding one earned letter, swapping a clue version or comparing a legal alternative layout. Preserve the official outcome. Mark replay-only knowledge.
4. **Hold or change one control** by one permitted step. Include old value, new value, affected fan, expected feature change, possible harm and a result that would show the diagnosis was wrong.
5. Save a suggestion for new code separately. It needs isolated tests and your approval for a future experiment. No new strategy enters an active series.

**Never** edit evidence, player prompts, attention rules, stopping thresholds, objective, validation, saved turns, provider, model or test split. No hidden prompt rewrites or free-form memory acting as a sixth control. Only the five approved settings affect the next Creator. Log review notes for audit.

**E2B key now? No.** There is no generated code to run in this design. Later, a sandbox is sensible for untrusted experiments. Limit time and resources, disable outbound access and give it only approved fixtures. Keep credentials and the project directory out. See [E2B isolation guidance](https://e2b.dev/resources/run-ai-generated-code-safely).

## 4 · What we expected, what happened and what changed

A **tag** describes one feature of one entry for one fan. A **path** describes the order in which opportunities appear. A **dependency graph** connects an earlier solve to a later opportunity. The physical grid can contain cycles. Time-ordered edges cannot point backward.

### Save three records with a shared run, date, round, fan and entry ID

| When | Save | What the screen should show |
|---|---|---|
| Before any player acts | Locked board and policy ID, predicted score and solve, expected first attempt, turn window, source access, likely support, expected rival, predecessor and letter | “We expect Sports to open with A and unlock B using N.” |
| At each turn | Player’s choice, order, mask, donors, guess or pass, cited IDs, support type, optional rival, confidence band, correctness and miss streak | The move the player actually made. Distinguish unattempted, pass and wrong. |
| After the round | Actual excerpt availability, other mentions, missing or unexpected edges, controlled replay, diagnosis, before/after control, next prediction, observed next result | Which prediction failed and whether the next change helped. |

**Feature vocabulary.** Keep access (headline / own body / other body), retained evidence (present / absent), clue (direct / indirect), route (opener / bridge / independent), support (excerpt / wordplay / letters / mixed / unknown) and outcome separate. Several can be true together.

The Creator sees aggregate exposure estimates. Python seals the actual memory before showing clues to players. The Reviewer can compare the two after play. Do not let expected tags steer the Player. Record concise evidence and alternatives, never require private reasoning.

**Two separate alternative logs.** The Creator records which supported answer or layout was selected over which rival and why. The Player records a legal guess and any voluntarily reported rival in the same response. Do not supply the creator’s candidates to the player. Mark inferred rivals as analyst hypotheses.

**A letter was visible** if it had arrived before the attempt. **A letter was useful** if it ruled out a documented rival. **A solve depended on it in replay** if hiding it with the same history changed success. These are three different claims. For multiple letters, replay subsets of earlier earned letters only and report shared credit separately.

### A real trace from each round

These are **reconstructed availability tags** on one detail per date. V1’s recorded guesses are real. V1 saved no per-entry route forecasts and had no LLM players. The preview contains all 40 entries × three fans.

| Round | Detail | Fan with source access | Sports guess | Entertainment guess | Current affairs guess |
|---|---|---|---|---|---|
| 1 | 5A · VAN | sports | VAN | Pass | Pass |
| 2 | 5D · AVENUE | current affairs | CHANCE | MOVIES | AVENUE |
| 3 | 5D · HOLMES | entertainment | ROUNDS | HOLMES | Pass |
| 4 | 8A · ALRIGHT | entertainment | BROUGHT | ALRIGHT | Pass |
| 5 | 4D · IRISHMAN | sports | IRISHMAN | REGISTER | HEINEKEN |

Take **AVENUE**. Sports offered CHANCE. Entertainment offered MOVIES. Current affairs solved it. Those were wrong attempts by different players. We have no evidence any single player considered all three.

The preview also compares a hypothetical topic-first opener with the recorded first attempt. For each fan, take the first own-topic detail in printed order, falling back to an own-topic headline if necessary. This rule was added after the games to illustrate how to read the screen. V1 always started in printed order. The comparison cannot tell us whether an LLM would prefer its own topic.

### PUNE versus PURI in the earlier fictional test

The fixture’s source designated **PUNE** as correct in both layouts. The creator changed the crossing. It never switched the ground truth to PURI.

The Sports reader saw PURI first in a headline. After PANDYA, the old pattern P··· admitted both names. The alternative ··N· eliminated PURI. Swapping the headline order removed that advantage. The fixture diagnoses a first-mention shortcut.

### How the proposed V2 log would look in action

**Illustration only. No V2 player produced this.** Suppose the plan expects PANDYA before PUNE. Sports tries PUNE first and picks PURI. The predicted letter is missing because the donor came later.

Replay from that turn with the distinguishing N supplied as a diagnostic. If it changes the guess, test a layout that makes the donor easier to reach. If the guess stays wrong, investigate ambiguity or unavailable evidence instead.

The Reviewer could change **discovery strategy** from balanced to topic-first and hold all four other controls. Predict more planned donors before their targets on the next date. If the order remains unchanged, record that the prediction failed. Do not claim success because the next board happened to hit 5–6.

**Compare each round** using first-choice matches out of three fans, predicted vs actual solve outcomes, planned edges realized before attempt / planned edges, and unplanned edges. Report missing and unreached cases. Compare only tags with matching definitions. Keep unknowns out of success counts.

## 5 · Model reading without inventing human weights

**Access → attention → retained excerpt → answer.** A reader can scroll past a passage, read and forget it, remember a name without its story, or infer an answer without reading it. One probability cannot represent all four steps.

1. Save ordered blocks and exact span IDs before flattening HTML. Preserve headings, paragraphs, emphasis, captions and neighboring figures. A rendered view is needed for actual size and screen position. Mark missing layout data unknown.
2. Filter eligibility first. All headlines are permitted. Only own-topic bodies, captions and inline details are eligible. Keep the other topics’ hidden metadata out of the prompt.
3. Draw attention over blocks in order, using a saved random seed. Track reaching a block separately from noticing a fact in it. Log repeated facts across articles. A repeated name attached to a different event is a new fact.
4. Before revealing any clues, Python packs exact intact excerpts under a token cap. Keep qualifiers, deduplicate facts, distribute space across stories and retain natural order. Never splice a new statement from two fragments.
5. Lock the pack and its fingerprint. The player receives only that pack, the public board and its own prior actions. All benchmark arms use matched draws when their memory condition is the same.

### Why a repeated sentence can help and hurt

If a person reaches two mentions and notices each independently with a hypothetical 25% chance, the chance of seeing it at least once is 1 − 0.75² = **43.75%**. Three mentions give **57.8%**. This is an arithmetic example. Real reading is correlated and some people leave early.

Track **another chance to notice** separately from **continuing to the next block**. After a recognized duplicate, test a lower chance of continuing. If the reader leaves, no later block in that article gets sampled. Do not award extra memory slots for duplicates.

**Test your hypothesis directly.** Randomize a same-length middle paragraph between a repeated fact and fresh content. Keep the following new fact identical. Compare recall of the first fact, reach and dwell on the next paragraph, recall of the new fact, and reported interest. Looking longer alone cannot tell us the reader enjoyed it.

Run four matched variants with neither effect, extra exposure only, fatigue only and both. Keep the neutral variant as the reference until real reader data supports a penalty. A mechanism can improve one outcome and hurt the other.

### What the numbers actually measure

| Question | Evidence from the source | Decision for Dubdub |
|---|---|---|
| How much do people remember? | [Roediger and Karpicke, experiment 1](https://www.weber.edu/wsuimages/psychology/Testing%20Improves%20Memory.pdf#page=2) used 256- and 275-word passages. The first seven-minute recall test averaged 20.9 of 30 idea units, about 70%. | Do not copy 70% of the words into memory. We need exact-name recall after a realistic delay. |
| Does skimming preserve details? | [Duggan and Payne](https://pubmed.ncbi.nlm.nih.gov/19751073/) ran three experiments with half the usual reading time. In the first, skimming helped important ideas without the same benefit for details. | Test headline and detail recall separately. |
| Should the opening get priority? | Our own full logistic model gave +1.03 log odds to first-sentence membership. [Ofcom’s article attention study, p. 28](https://www.ofcom.org.uk/siteassets/resources/documents/research-and-data/multi-sector/media-plurality/2024/annex-1-attention-to-news-on-social-media.pdf?v=356798#page=28) reported at least 20 seconds on 17% of desktop and 14% of mobile article visits in its setting. | Keyphrase importance and visit duration cannot set a probability for a headline or paragraph four. Measure position and device. |
| Does emphasis slow reading? | [Fraundorf and colleagues](https://pmc.ncbi.nlm.nih.gov/articles/PMC3763865/) reported 462 ms for emphasized words versus 414 ms for plain words, pooling capitals and italics. The effect was stronger for capitals. | Keep emphasis as a feature. Do not translate milliseconds into recall or treat this as an italics-only effect. |
| Do images help nearby words? | [News photography study, table 1](https://informationr.net/ir/20-1/paper660.html) tracked 24 users. Mean time to first fixation on a post was 3.23 s with a large image, 4.85 s with a medium one and 4.94 s without. | Faster attraction to a post does not establish longer reading of its adjacent sentence. Test that separately. |
| Does repetition reduce interest? | [Gurr and Metag, table 2](https://ijoc.org/index.php/ijoc/article/download/18856/4152/73292#page=11) reported an association between repetition and issue fatigue, b = 0.04, SE = 0.02, p < .05. [Montoya et al.](https://pubmed.ncbi.nlm.nih.gov/28263645/) synthesized 268 curves from 81 articles and found a rise then fall in liking under some conditions. | These are different outcomes. The coefficient cannot be used as a 4% scroll penalty. |
| Can a letter help? | [Thanasuan and Mueller](https://www.frontiersin.org/journals/psychology/articles/10.3389/fpsyg.2014.01018/full) discuss earlier results with three or fewer missing letters, over 80% for experts versus roughly 40–50% for novices. | Test informative letters against uninformative ones at the same mask length. Separate familiarity from crossword skill. |
| How should the screen read? | [Rello et al.](https://pielot.org/pubs/Rello2016-Fontsize.pdf) tested 104 readers with 10–26 point Arial and spacing from 0.8 to 1.8. Larger type helped readability. Spacing effects were marginal. [Dyson and Haselgrove](https://www.sciencedirect.com/science/article/pii/S1071581901904586) found the best comprehension around 55 characters per line in their experiment. | Use short sections, clear type and space between ideas. Your preference for blank lines is a presentation choice. No universal speed gain is claimed. |

**What stays uncalibrated.** Earlier headline values of 90–95%, 25% after paragraph three, 75% near images and the 12% memory allowance are hypotheses. The five creator bounds are also engineering choices. None is an established population rate.

Compare 6%, 12% and 24% of eligible **tokens** as sensitivity tests outside the learning loop. If the tokenizer counts 650 or 6,500 eligible tokens, 12% means 78 or 780 tokens respectively. Do not equate those with words remembered.

**How to get our own numbers.** With consent, record which blocks enter the viewport, dwell, interest, delayed name recall and crossword guesses on a short article and a longer reading set. Rotate conditions across readers and stories. Use disjoint people and stories to check calibration. Report denominators, uncertainty and results by topic familiarity. Until then call it simulated reading.

## 6 · The fair five-day and thirty-day experiment

**Status** — design only. No V2 policies have been trained or frozen. No new test dates have been chosen. The December V1 results are known and cannot be called unseen again.

1. **Approve the experience first.** Compare twelve short clue pairs blind. Then inspect one dated article, three exact memory packs and one pilot game outside the benchmark. Agree on the tags and what counts as fair.
2. **Register dates in advance.** Use 30 distinct eligible chronological news dates and reserve later dates for testing. Lock sources, deduplication, date exclusions, model version, memory rules, player prompts, seeds, limits, objectives and budget. Flag stories or facts shared across splits.
3. **Run once through day 5.** Save the initial state, the state after one update and the complete state immediately after the fifth review. Keep the five-day copy read-only. The round-five score itself used only four prior updates.
4. **Continue a copy to day 30.** Freeze after review 30. Save settings, reviewer decisions, prompts, code and data fingerprints, model identity, run costs and random seeds. Keep both policies out of the test loop until both are locked.
5. **Control for recency.** Train a fresh five-day version on days 26–30. It helps separate seeing more history from seeing more recent topics.
6. **Test on identical later dates.** Rebuild V1’s five-day control on the matched first five dates without changing the historical run. Evaluate that control, V2 initial, one-update, five-day, recent-five and thirty-day versions. Never update from a test result. Use the same sources, persona conditions and play limits across compatible arms.
7. **Check what improved.** Compare the original end-to-end systems, then let the same blinded players solve both sets of boards. V1’s blank matcher expects a gap, so do not use its score on V2 wordplay as a neutral verdict. Compare V2 first against a fixed V2 creator with the same LLM players.
8. **Isolate reading and model effects.** Keep boards fixed. Compare no news, equal-budget uniform, opening and layout-aware memory, then full permitted text. Separately swap the player model only. For judging, present identical anonymized clues to two eligible reviewers in randomized order and report disagreements. If no free second model is available, mark this missing.
9. **Check human quality.** Randomize anonymous versions across readers. Prevent the same person seeing the same answer twice. Record enjoyment, fairness, ambiguity, whether they would play again, and actual attempts. Track unsupported factual claims separately. Compare same-answer clue pairs separately from entire boards.
10. **Report paired results.** Show each date, win/tie/loss counts, average gap, solve forecast error, tag accuracy, planned crossings realized and calls per legal puzzle. Count failures and exclusions. Use date-level paired intervals when the sample supports them. With just three dates show raw differences and avoid a broad superiority claim.

**Decision rule for the video.** Call a version faster only if it reaches the target sooner and repeat runs support the difference. Call a version better for people only if blind reader evidence supports it, with fairness, factual grounding and validation reported alongside it. A tie or inconclusive result is a result.

| Frozen comparison to fill in after the run | V1 matched | V2 day 5 | V2 recent 5 | V2 day 30 |
|---|---|---|---|---|
| First hit / first consecutive pair | Pending | Pending | Pending | Pending |
| Test dates in band / total | Pending | Pending | Pending | Pending |
| Mean gap / forecast error | Pending | Pending | Pending | Pending |
| Predeclared path accuracy | Unavailable in original V1 | Pending | Pending | Pending |
| Human preference and fairness | Pending | Pending | Pending | Pending |
| Invalid puzzles and unsupported claims | Pending | Pending | Pending | Pending |

## 7 · Video closing notes and living log

**Shot 1.** Show the curve. “One change took us from 8/7/7 to 6/5/5.”

**Shot 2.** Open round two and find AVENUE. “Three fans got three different answers. What did each one actually have access to?”

**Shot 3.** Show the frozen comparison and YORK. “A simpler rule did better. It also exposed a gap in what we were measuring.”

**Shot 4.** Show the PUNE example. “A crossing matters if it removes a real alternative and arrives in time.”

**Shot 5.** Show the blank V2 column. “Now we need to predict the path before someone plays and test whether people actually enjoy the clues.”

### What we kept and what we dropped

| Decision | Reason |
|---|---|
| Keep V1, all three fans and the 5–6 target | We need an unchanged reference. |
| Keep Python for evidence, memory, legality and scoring | These rules must be reproducible. |
| Replace blank-only clues and scripted decisions in the V2 proposal | You want short playable clues and genuine LLM choices. |
| Merge eight role groups into three proposed jobs | Keep separate contexts where information could leak. |
| Reduce fifteen controls to five | Tie one decision to the next observable result. |
| Drop the universal recall percentage and live code editing | Both would undermine the comparison. |
| Add predicted paths, rivals and duplicate fatigue | Explain a miss and test whether a change helped. |
| Leave V2 scores and human quality open | No such games have been played yet. |

### Append after each future decision

**Date / run / round / owner / status** — proposed, approved, implemented, measured or rejected.

**Observation and evidence** — link the board, turn, reference and exact feature mismatch.

**Choice and alternative** — record what you chose, what I suggested, what we declined and why.

**Before → after** — record one control or hold, expected effect by fan and what would disprove it.

**Next result** — add observed change, competing explanation, cost and whether to keep it. Never overwrite the original prediction.

## 8 · First V2 engineering checkpoint

**What changed since the proposal.** You approved the build, asked for Sol agents and confirmed the free Groq plan. Three Sol agents worked on memory and news collection, player turns and the reading diagnostic, and the dashboard. The main integration combined the creator, reviewer, audit, hosted service and experiment runner. V1 remains unchanged.

**Watch the real [hosted pilot](v2/pilot.html) and separately inspect the [offline 30-day rehearsal](v2/simulation.html).** The pilot used an earlier prompt revision. The offline run used a test double. Neither is the hosted learning comparison.

### What we built and why

- **Separate selection from writing.** The first combined call produced mismatched board IDs. The Creator now selects one legal layout. The writer receives only that layout and sees the target redacted. The source verifier still sees the answer.
- **Verify the reviewer.** A draft included a year absent from the evidence. A later attempt copied the target into the clue. We added mechanical checks for numbers, anchors, length and answer leakage alongside blind and factual review. Failed drafts earned no game scores.
- **Control the experiment.** Give each player a separate exact excerpt pack before play. Store predicted order, expected solves and planned crossing dependencies. Score actual moves and confirmed letters in Python. The reviewer can hold or take one approved step. No live code editing.
- **Give V2 its own inputs.** We retained structured HTML for all 590 Guardian articles across 33 dates. The breakdown was 198 Sports, 195 Entertainment and 197 Current affairs stories. At least four distinct articles per topic were required, with a target of six. Dec 12 had too few distinct entertainment articles.
- **Date split.** The first five dates were Nov 18–22, 2026. The full learning period ended Dec 18. The recent-five comparison used Dec 14–18. Dec 19, 20 and 21 remain reserved. We selected the latest 33 eligible dates before the old development window so these games cannot reuse the known Dec 22–31 V1 results.
- **Avoid a hidden confound.** The recent-five control compares recent information with longer history. The day-five checkpoint is a copy after the fifth review. Continue learning from that state to day 30. Use identical later test days for every frozen version.

### What happened in the hosted development pilot

We ran GPT-OSS 120B via Groq on the existing Dec 23 snapshot and used a 12% memory budget. This was a development game with flat source text. The hosted integration work used 45 recorded requests including failed drafts and corrections. The local meter counted 88,817 tokens including reservations. Responses and keys stay out of Git.

| Fan | Excerpt tokens / allowed | Predicted solves | Actual solves | Shared answers |
|---|---:|---|---|---|
| Sports | 1,140 / 1,146 | BUD, STOKESY, KING | BUD, BRENT, SAM | BUD |
| Entertainment | 1,204 / 1,226 | HARRY, SAM, LEE | SAM, ROYAL, BRENT | SAM |
| Current affairs | 637 / 639 | BRENT, ROYAL | BUD, BRENT, SAM | BRENT |

**Video line** — “We predicted three solves for Sports. We got three. But we only predicted one of the right words.”

There were 24 attempts. All three fans scored 3/8, below the target of 5–6. The forecast named eight fan-answer pairs. Only three appeared among the nine correct responses. The creator forecast no crossing dependencies in the accepted plan. The traces still recorded earned letters. We cannot infer that any specific letter caused a solve from availability alone.

Every memory contained HARRY. Each fan still guessed DIRTY. No retained pack contained BRENT, yet every fan solved it. The first result suggests ambiguity. The second merits a no-news replay. Neither tells us what a real person would do.

**Decision and limits.** The puzzle passed the assignment checker and independent reconstruction. A stricter later rule flagged unsupported roles or nationality in 1A, 3D and 4D. The original protocol also allowed guesses with unknown support. The revised player requires a support category on guesses.

The reviewer chose **hold** and then discussed changing topic focus in its prediction. The recorded controls did not change. A new guard rejects that pattern and requests a correction. These checks are incomplete safeguards for meaning. The pilot is excluded from learning. Its original predictions and guesses have been preserved.

### Experiments completed at this checkpoint

| Experiment | Evidence | What it establishes |
|---|---|---|
| Historical attention diagnostic | 840 packs from five V1 dates, three fans, eight matched seeds and seven conditions | Weighted 12% preserved 680/768 eligible answer mentions. Opening 12% preserved 696. Uniform 12% preserved 466. These are availability counts. |
| Offline pipeline on synthetic material | 30 learning games, five recent games, 15 frozen V2 games | All 50 V2 puzzle files passed the assignment checker. The experiment can save and compare frozen states. |
| Offline rehearsal with new real text | 30 chronological dates and a separate five-date run | All 35 puzzles passed. The deterministic test double reached the band on 16 of 30 days. This says nothing about how well the hosted reviewer learns. |
| Forced-target probe on the offline pilot | Sports turn 2 with the same target | SELIG survived removal of the S. Removing news produced a pass. Only a simulator result. |
| Hosted pilot | One development puzzle on Dec 23 and 24 attempts | The interfaces worked. The clues and reviewer still needed improvements. |
| Automated checks | 26 tests plus desktop and phone checks | Privacy boundaries, legal turns, bounded reviews, freeze/resume, data checks and dashboard behavior were exercised. |

See [the attention report](v2/ATTENTION.md) and [V2 operating instructions](v2/README.md). The simulation uses an intentionally simple deterministic player and a limited update rule. Do not present it as a trained LLM or compare its win rate directly with the V1 historical dates.

**Still pending** — hosted five-day learning, continuation to day 30, matched frozen tests, comparison with another hosted model and blinded human judgments. No winner has been established. The free account requires multiple quota windows. The checkpoint precedes those runs.

**Kept** — exact evidence, separate fans, five creator controls and V1 as the reference.

**Changed** — the model picks boards, writes clues, chooses moves and reviews outcomes. Python validates its choices.

**Removed** — answer-visible writing, unlimited reviewer edits and any assumption that the player will solve a word simply because it was present.

## 9 · 1 January 2027 · Hosted learning started

**Status** — [Day one in progress](v2/live.html). We verified commit ffc1c17 on GitHub before starting. All new failures and their resolutions go into [the issue log](v2/ISSUES.md).

We kept the same 33 dates, 12% memory setting and free GPT-OSS 120B model. Three pre-play attempts revealed weaknesses in evidence matching, placeholder handling and predicted crossing dependencies. We retained their private records. No player outcome informed those corrections.

The accepted plan preserves each forecast order and predicted solve set. It separates seven feasible links from fourteen proposed links whose donor was predicted to be unsolved. The writer examples were adapted using first-date material. Treat the first day as development.

**A useful video comparison** — Both Sports and Entertainment saw the same opening L for the LAW clue. Sports guessed LPA. Entertainment solved LAW. Their memories contained the same four board answers but different surrounding text. We have not isolated which difference caused the result.

| Fan | Predicted | Actual | Shared solves |
|---|---:|---:|---|
| Sports | 3 | 3 | MANFRED |
| Entertainment | 2 | 5 | PATTINSON |
| Current affairs | 3 | Pending | Pending |

We paused at the local free request limit. The cached first four Current affairs actions replayed successfully. The next request is turn five. There is no completed learning day or creator update yet. The hosted five-day versus thirty-day question remains open.

## 10 · 1 January 2027 · Resuming the hosted experiment

All three players finished the first board. We replayed their 23 turns with the network disabled and verified the puzzle against its sources. Sports scored 3, Entertainment 5 and Current affairs 5.

The previous command stopped at a local request count. Groq accepted request 101. The first review proposed giving away an answer in a clue and omitted the required evidence field. That suggestion could not edit the board. Only a validated decision can affect a future puzzle.

The [continuous runner](v2/operations/README.md) uses a single configured credential per process. It reuses the locked data, memory, prompts, guesses and scoring rules. The new option follows provider quota responses and paces calls per minute. The local daily guard remains the default.

[Current results](v2/PROGRESS.md) · [Inspect turns](v2/live.html) · [Issues](v2/ISSUES.md)


The corrected review chose **hold**. Its prediction assumed a switch to sports, and it cited Sports turn 1 about PATTINSON while discussing OFGEM. The validator checked that the turn existed but missed both inconsistencies. Treat the prose as unverified. The saved policy stayed unchanged. We kept the original validator for comparability.

Three of eight predicted solves matched. The overlaps were MANFRED for Sports, PATTINSON for Entertainment and PALANTIR for Current affairs.

