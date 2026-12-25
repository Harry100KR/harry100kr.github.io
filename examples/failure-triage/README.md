# Failure triage experiment

The code and data behind the post "I gave AI 28 failed tests with known causes". It asks a model
why a simulated push-to-talk test failed, with three amounts of evidence.

```bash
python make_cases.py --check   # the stored cases match the simulator
python -m pytest -q            # needs pytest, nothing else
python score.py                # count the answers of the first study
python score2.py               # count the answers of the second study
python explore2.py             # costs, confidence and other counts used in the post
python ambiguity.py            # which causes the phone logs can settle
```

To ask a model yourself you need [Claude Code](https://code.claude.com/docs), signed in.
Move or delete the files in `results/` first, because finished answers are kept.

```bash
python run.py claude-haiku-5-5                       # first study, 168 questions
python run2.py claude-haiku-5-5 repeat flag long     # second study, 560 questions
```

| File | Purpose |
| --- | --- |
| `METHOD.md` | Cases, prompts and scoring, written before the first model call |
| `simulator.py` | The call, the seven faults and the misleading log lines |
| `cases/` | 28 failures, with the answers in `truth.json` |
| `prompt.py` | The exact text a model sees |
| `METHOD-2.md` | The second study: four objections and a test for each |
| `prompt2.py`, `run2.py`, `score2.py` | The second study |
| `ambiguity.py` | Searches for a different fault behind the same phone logs |
| `rules.py` | Triage without a model |
| `results/` | Every reply, unedited, with tokens and cost |
| `explore.py` | Analyses added after seeing the results |
| `NOTES.md` | What turned out to be wrong with the method |
| `freeze.py` | Shows whether the method changed after the run |

Python 3.12 or later. Everything here is synthetic. No product code and no real call logs.
