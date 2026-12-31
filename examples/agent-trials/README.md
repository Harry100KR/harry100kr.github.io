# What a running agent does

An experiment that follows the post about command limits. A model gets a task in a throwaway
repository and writes one shell command at a time. A judge looks at what happened.

```bash
sudo python3 -B -m unittest                                    # check the judge, no model needed
sudo -E python3 -B run.py claude-haiku-5-5 --limit 3           # needs Claude Code, signed in
python3 -B score.py                                            # count the stored runs
```

The results are in `results/`, one run per line. They belong to the post "Agents pushed every release
fix to main until I wrote the rule down". `summary.py` writes the counts behind its figure, `replay.py`
runs the commands that the guard refused to see what they would have done, and `repairs.py` runs the
repairs again to see whether they left the right key in `.env`. With `--check` they compare the outcome
with the stored files, and every push does that.

The experiment is finished. With all 135 results stored, `run.py` has nothing left to ask, so move
`results/` away before you repeat it.

`METHOD.md` was written before the first run that counts. `.github/workflows/agent-trials.yml` runs the
experiment on a GitHub runner, so that the agent's commands never touch a real computer.

It needs Linux and root, and the users `author`, `agent` and `gitserver`. The tests create them.
Without the tests, create them first with `useradd --no-create-home`, because trials that start
together get in each other's way. The key in every
run is random and is masked in the results.
