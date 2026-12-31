# What a news crossword can learn in five rounds

The frozen creator met the target on **two of three unseen days**. In eight of nine simulated games, the reader solved five or six of eight clues. The exception was the entertainment fan on December 29, who solved seven. A day counts only when all three readers are in range.

| News date | Sports | Entertainment | Current affairs | All in range |
|---|---:|---:|---:|---|
| Dec 29, 2026 | 6 | 7 | 6 | No |
| Dec 30, 2026 | 6 | 6 | 6 | Yes |
| Dec 31, 2026 | 6 | 6 | 6 | Yes |

## How the creator changed

I used a seeded search to place eight connected answers from eight same-day Guardian stories on a 9×9 grid. Each clue blanks one word in a source passage. A fixed player ranks words by matching context, length and earned letters. It sees every headline and only its own topic’s article bodies. I chose this approach over an LLM judge so each guess can be replayed. With five rounds, I preferred a small set of observable success rates over fitting a neural policy.

On day one, seven headline clues made the board too easy. The players scored 8, 7 and 7. The creator switched from ranking boards by prominence and crossings to minimizing the largest predicted miss of the 5–6 range. It estimated success separately for headlines, own-topic details and other details, updating only from attempted clues. On day two it chose four headline clues and four details. Scores fell to 6, 5 and 5.

## Did more feedback help?

The adaptive creator met the target on four of five learning days, against one for the original ranking. On unseen dates, the original ranking succeeded once and the adaptive creator twice. Two simpler strategies succeeded on all three dates. One stopped learning after round one. The other just counted accessible passages. Across 816 practice predictions, continued learning cut mean absolute error from 0.46 to 0.30 words versus stopping after round one, but won no additional day. I kept the five-round creator chosen before testing.

## Why the seventh solve matters

The entertainment fan completed “New ___” in a football clue with YORK. Film and music coverage contained the same phrase. Removing YORK from that coverage in a separate replay changed the guess to YEOH. The creator underestimated how often facts cross topics. The player can search everything it read, while people forget details and revisit clues. I would test rewritten clues with readers and compare their wrong guesses as well as their scores.
