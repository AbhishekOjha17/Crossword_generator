# Historical attention diagnostic

Five V1 training boards, three persona permissions and eight matched seeds per date and persona. The same seeded source-block draws are used across conditions. Exact, case-insensitive whole-word answer mentions are counted once per entry and pack. Eligibility means the answer appeared somewhere in the full permitted snapshot for that persona.

| Condition | Answer mentions / all | Mentions / eligible | Mean retained / eligible tokens | Headline blocks retained | Body blocks retained |
|---|---:|---:|---:|---:|---:|
| weighted 06 | 631/960 (65.7%) | 631/768 (82.2%) | 384.9 / 6,566.4 | 1989/2160 (92.1%) | 190/10984 (1.7%) |
| weighted 12 | 680/960 (70.8%) | 680/768 (88.5%) | 777.4 / 6,566.4 | 2059/2160 (95.3%) | 903/10984 (8.2%) |
| weighted 24 | 698/960 (72.7%) | 698/768 (90.9%) | 1,556.5 / 6,566.4 | 2059/2160 (95.3%) | 2253/10984 (20.5%) |
| lead 12 | 696/960 (72.5%) | 696/768 (90.6%) | 676.8 / 6,566.4 | 2160/2160 (100.0%) | 680/10984 (6.2%) |
| uniform 12 | 466/960 (48.5%) | 466/768 (60.7%) | 778.1 / 6,566.4 | 1047/2160 (48.5%) | 1186/10984 (10.8%) |
| full | 768/960 (80.0%) | 768/768 (100.0%) | 6,566.4 / 6,566.4 | 2160/2160 (100.0%) | 10984/10984 (100.0%) |
| none | 0/960 (0.0%) | 0/768 (0.0%) | 0.0 / 6,566.4 | 0/2160 (0.0%) | 0/10984 (0.0%) |

Flat historical snapshots lack image, emphasis and layout cues. The retained fractions reflect the exact token budget, selection and intact-block packing. No players participated. These counts measure text availability. Recall and solve behavior require player evidence.

The repeated seeds share dates, text and boards. Counts are descriptive and serve as a diagnostic independent of V2 learning and evaluation.
