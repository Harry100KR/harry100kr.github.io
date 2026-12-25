# Method, second study

Written after the first study and before any call of the second one.
`python freeze.py --check` covers this file and its code too.

The first study left four objections open. Each one gets a test.

## 1. Would the answers change if you asked again?

The 28 cases, all three levels and both prompts are asked two more times. Reported: the
range of right and wrong answers over the three runs, and the number of questions where
all three answers name the same cause.

## 2. Is "not enough evidence" the best way to ask?

A third prompt, `flag`, asks for the most likely cause and, separately, whether the
evidence settles it. Two runs. If it works, it keeps the right answers that `may_abstain`
threw away and still marks the guesses.

Counted per level: right and wrong causes, split by settled and not settled. A wrong cause
marked as settled is the harmful result.

## 3. Do the results survive long logs?

Level `long` is level `all` with 200 unrelated lines mixed into each of the four logs:
other calls, other users, their floor requests, slow queries, retries. No original line
changes. One run with `must_choose` and one with `may_abstain`.

## 4. Was the answer key right?

`NOTES.md` found by reading that the key claimed too much. Reading is not proof, so
`ambiguity.py` searches 48,000 simulated failures for a different fault that leaves the
same lines in both phone logs, each within 60 ms. Where it finds one, the phone logs do not
settle the cause. Where it finds none, the cause counts as settled.

The corrected key for `phones` is 18 settled and 10 not settled. The first study said 23
and 5. The two `network` cases that lose or delay audio stay settled, because the prompt
limits `server` to the floor request. `ci` stays 0 of 28 and `all` stays 28 of 28.

Scores of the first study are not recomputed. The corrected key is reported next to them.

## Models

Haiku 5.5 and Sonnet 5.6 for all of the above. Opus 5.6 answers the questions of the first
study once, if the usage limit of the plan allows it. If it does not, the post says so.

## Limits

The author wrote the cases, the noise and the corrected key. All models come from one
company. Logs are still synthetic, and a cause list is still given.
