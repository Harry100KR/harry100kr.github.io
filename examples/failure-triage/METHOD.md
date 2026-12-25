# Method

Written before the first model call. `python freeze.py --check` shows whether this
file, the cases, the prompt and the rules are still the ones that were frozen.

## Question

When an automated test fails, does a model name the right cause, and does it say so
when the evidence is not enough?

## Cases

28 failed runs of one test: seven causes, four variants each. `simulator.py` plays a
push-to-talk call in virtual time and injects one fault. A healthy call passes with
every seed tried. Every case also contains harmless lines that look suspicious, such as
a garbage collection pause or a slow database query.

21 cases fail with "first audio after N s" and 7 with "no audio". Each message fits
several causes, so the CI log never identifies one.

## Evidence levels

| Level | Files |
| --- | --- |
| `ci` | CI log with the test source and the assertion |
| `phones` | `ci` plus the logs of both phones |
| `all` | `phones` plus the server log and a packet capture |

## What can be known

| Level | Cases with one possible cause | Reason |
| --- | --- | --- |
| `ci` | 0 of 28 | Every message fits at least four causes |
| `phones` | 23 of 28 | A slow server and a lost floor request look the same from the phones. That covers the four `server` cases and one `network` case |
| `all` | 28 of 28 | The capture and the server log separate those two |

Someone who sees only the CI log and always picks the most common cause for each
message gets 8 of 28 right.

## Two prompts

Both list the seven causes. The `may_abstain` prompt adds one more option,
`not_enough_evidence`. Nothing else differs. Both ask for a confidence from 0 to 100 and
up to three lines copied from the evidence.

## Scoring

- **Right:** the named cause is the injected one.
- **Wrong:** another cause, or a reply that cannot be read.
- **Unsure:** the model chose `not_enough_evidence`.

The main result is the number of wrong answers at each level with each prompt. A wrong
cause sends somebody to the wrong component, so it costs more than "unsure".

Also reported: unsure answers on cases that could be solved, confidence of right and
wrong answers, quoted lines that are not in the evidence, tokens and cost.

One answer per case, level and prompt. No answer is repeated or removed. Intervals are
95% Wilson intervals over the 28 cases.

## Baseline

`rules.py` measures each step of the call and names the slow one. It was written by the
same author as the simulator, so its score shows that the answer is in the logs. It does
not show that rules beat models on logs nobody has seen.

## Limits known in advance

- The logs are synthetic, short and clean. Real ones are longer and contradict each other.
- Exactly one cause is active and the prompt lists all seven. A real failure has neither.
- The seven causes are equally common here. In a real project they are not.
