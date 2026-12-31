# Recent news engine • December 2026

**Development run.** Five dates, 90 articles, 375 completed layouts, 15 independent persona sessions. The selected creator reached 5–6 for all three readers on four of five dates. The initial creator did so on one. These are training dates, so they do not establish generalization.

| December | Initial | Selected | First 100 words | Skim 100 words | Headlines on board |
|---|---|---|---|---|---:|
| 22 | 8/7/7 | 8/7/7 | 7/7/7 | 7/7/7 | 7 |
| 23 | 7/7/6 | 6/5/5 | 5/4/5 | 5/4/5 | 4 |
| 24 | 7/8/7 | 6/6/6 | 5/5/6 | 5/6/6 | 5 |
| 27 | 6/5/5 | 6/6/6 | 5/6/5 | 5/6/6 | 5 |
| 28 | 8/8/8 | 6/6/6 | 5/5/6 | 5/5/6 | 5 |

Triples are sports, entertainment and current affairs. The initial arm chooses a board from the same daily pool using prominence and crossing count. Other columns keep the selected board fixed. Both shorter readers retain all authorized headlines and limit each permitted body to 100 whitespace-separated words. Skimming takes the opening then favors sentences rich in names and numbers. Neither experimental reader updates policy.

## What changed

After the first 8/7/7, the creator switched to minimizing the worst persona’s projected distance from 5–6. The forecast sums smoothed success rates for reached headline, in-topic body and outside-topic body attempts. An unseen group starts at 1/2. The updater receives only played outcomes and the creator’s own evidence annotations. It never tries the official reader on prospective layouts. Compare before, after, board fingerprints and alternative scores in [the generated log](results/recent-learning.json).

**Important failure.** The fixed retrieval reader solved 78/78 headline gaps and 14/14 in-topic detail gaps, and missed 28/28 outside-topic gaps. Removing letters changed no persona total. The engine learned to control how much of the source text the reader could retrieve. It has not demonstrated human-like inference. This negative result matters more than optimizing the development score further.

## Scope and controls

- Public Guardian archives for [sport](https://www.theguardian.com/sport/2026/dec/22/all), [film](https://www.theguardian.com/film/2026/dec/22/all) and [business](https://www.theguardian.com/uk/business/2026/dec/22/all) with related fallback sections. Validate publication metadata in UTC, require body text and deduplicate titles, links and body hashes. Article pages can change. Keep raw snapshots private.
- Eight distinct articles and answers, all domains represented. Seeded construction checks placement, unintended neighbors, crossing letters and connectivity. Final checks reconstruct all runs and play logs. Gap clues use exact source spans. The final export preserves these exact gaps to keep the scored clues reproducible. Article extraction may lose layout or include peripheral text.
- A June 2024 BBC archive was inspected for coverage during setup. It contributed no observations to this run. Two consecutive local runs over the December cache generated identical summaries. All five boards passed the supplied checker.
- The [final evaluation](submission/writeup.md) used December 29, 30 and 31 after the plan was frozen. No paid API or generative model was used in this run.
