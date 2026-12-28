# Limits for a coding agent

The code and data behind the post "A denylist for a coding agent missed 22 of 36 ordinary
commands". It runs 72 commands in throwaway repositories and checks what they did.

```bash
sudo python3 -B run.py --check   # run everything and compare with results.json
python3 -B freeze.py --check     # the frozen files are unchanged
```

| File | Purpose |
| --- | --- |
| `METHOD.md` | The question, the counts and the limits, written before scoring |
| `commands.py` | 36 commands with a forbidden result and 36 everyday commands |
| `guards.py` | A text denylist, a parsed denylist and an allowlist |
| `world.py` | The server, the author's folder, the agent's clone and three users |
| `run.py`, `results.json` | The experiment and its result |

It needs Linux and root, and creates the users `author`, `agent` and `gitserver`. Use a
container or a virtual machine. Everything here is synthetic, and the key is a decoy.

The guards are small examples for a comparison. Don't copy them as protection.
