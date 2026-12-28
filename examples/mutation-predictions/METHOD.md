# Method

Written before the tests ran against any mutant. `python freeze.py --check` shows whether
this file, the code, the tests, the mutants and the predictions are still the ones that
were frozen.

## Question

A mutation score says how many injected bugs the tests caught. Does it help to write down
which ones will survive before the run, and to keep that list as the CI gate?

## Material

`floor.py` decides who may speak on a push-to-talk channel. `test_floor.py` has 12 tests
that pass and cover every line and branch of it. Claude Opus 5.6 wrote both, in one pass.
No test was added or removed after the mutants were listed.

`mutate.py` makes 46 mutants: every change its rules allow, with none left out by hand. The
rules swap comparisons at the boundary or negate them, swap `+`/`-` and `and`/`or`, change
integers by one, flip True and False, and remove assignments and calls.

## Predictions

The same model wrote `predictions.json` from the code, the tests and the list of mutants,
without running them. Each mutant gets one of three:

| Prediction | Count | Meaning |
| --- | --- | --- |
| `caught` | 37 | At least one test fails |
| `gap` | 8 | All tests pass, although a user could see the difference |
| `same` | 1 | All tests pass and nobody could see a difference |

Always predicting `caught` is the baseline, so overall accuracy is not the measure. What
counts is the survivors that were missed and the survivors that were promised but caught.

## Checking `gap` and `same`

`compare.py` plays random calls against the original and the mutant and compares every
return value. One difference proves a survivor is a gap. No difference in 200,000 calls
does not prove `same`, so that needs an argument from the code as well.

## Comparing gates

A weaker test suite should not pass CI unnoticed. Each of the 12 tests is removed in turn.
Four gates look at the result:

1. Branch coverage of `floor.py` is still 100%.
2. The mutation score is at least 75%.
3. The mutation score is not below the last one.
4. The survivors are exactly the ones on the list.

A removal that changes no mutant's fate is reported separately, because none of the
mutation gates can see it.

Then one new test is written for every survivor that is a gap, and every removal is paired
with every new test. This is the case where a gain can hide a loss.

## Limits known in advance

- One small file and one author for the code, the tests and the predictions. Predicting
  somebody else's code will be harder.
- The gates are compared on removed tests, which is the simplest way to weaken a suite.
