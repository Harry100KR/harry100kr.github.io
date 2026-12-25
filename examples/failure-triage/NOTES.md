# Notes after the run

Written on 2026-12-25 after reading the replies. The method and the scores stay as they
were frozen.

## The answer key was too generous

`METHOD.md` says that the phone logs identify 23 of 28 causes. Sonnet 5.6 answered
`not_enough_evidence` on 12 of those 23. Reading them again:

| Cases | Could the phone logs settle it? |
| --- | --- |
| `listener_app`, 4 cases | No. The listener logs only the first audio packet. If the network held back the packets after it, the player would also stay in `BUFFERING`. |
| `network`, 1 case with a late grant | Doubtful. The listener hears about the grant early, but the server may have told the listener first and the talker late. |
| `network`, 2 cases with late or missing audio | Only by elimination, because the prompt limits `server` to the floor request. |
| `media_config`, 4 cases | Yes. The two `INVITE` lines show different settings. |
| `talker_app`, 1 case | Yes. Recording never starts. |

This table was a reading, so the second study replaced it with a search. `ambiguity.py`
simulates 48,000 failures and looks for a different fault that leaves the same lines in both
phone logs, each within 60 ms. It finds one for 10 of the 28 cases: four `listener_app`, four
`server` and two `network`. The phone logs therefore settle 18 cases, not 23.

Against the corrected key, Sonnet 5.6 was right to decline 10 of its 17 and too cautious on
the other 7. `rules.py` names a cause in 23 cases, so it also claims too much on five.

## Quoted lines

The scorer first compared quoted lines with the evidence only. The prompt says "copied
exactly from above", which includes the background text, so the scorer now accepts any
line of the prompt. This changed no right, wrong or unsure count.

## Not planned

`explore.py` holds the analyses of the first study that were added after seeing its results.
In the second study, two counts were added afterwards: how often a cause marked as settled was
right over all levels together, and how often the `missing` field names the server log or the
packet capture. `explore2.py` prints these and every other number in the post that the method did
not plan.
