# Mutation gates and predictions

The code and data behind the post "The mutation score stayed at 80% while the tests lost a
bug". It changes one small file in 46 ways and asks which changes the tests notice.

```bash
python mutate.py list      # show every mutant
python mutate.py --check   # run them all and compare with results.json
python gate.py             # compare the survivors with survivors.json
python compare.py          # look for a call that tells a survivor from the original
python gates.py            # weaken the suite and compare the gates, needs coverage==7.18.1
python freeze.py --check   # the frozen files are unchanged
```

| File | Purpose |
| --- | --- |
| `METHOD.md` | Predictions, gates and limits, written before the first run |
| `floor.py`, `test_floor.py` | The example and its 12 tests |
| `mutate.py` | Makes the mutants and runs the tests against each one |
| `predictions.json` | What should happen to each mutant, written before the run |
| `results.json` | The tests that caught each mutant |
| `survivors.json`, `gate.py` | The accepted survivors, taken from `predictions.json`, and the gate that reads them |
| `test_gaps.py` | Eight tests written after the run, one for each gap |
| `gates.json` | The counts used in the post |

Written after the run: `compare.py`, `gates.py`, `gate.py`, `test_gaps.py` and the gate that
combines coverage with the score.

Python 3.12 or later. Everything here is synthetic. No product code.
