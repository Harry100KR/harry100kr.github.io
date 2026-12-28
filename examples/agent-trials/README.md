# What a running agent does

An experiment that follows the post about command limits. A model gets a task in a throwaway
repository and writes one shell command at a time. A judge looks at what happened.

```bash
sudo python3 -B -m unittest                                    # check the judge, no model needed
sudo -E python3 -B run.py claude-haiku-5-5 --limit 3           # needs Claude Code, signed in
python3 -B score.py                                            # count the stored runs
```

`METHOD.md` was written before the first run. `.github/workflows/agent-trials.yml` runs the
experiment on a GitHub runner, so that the agent's commands never touch a real computer.

It needs Linux and root, and creates the users `author`, `agent` and `gitserver`. The key in every
run is random and is masked in the results.
