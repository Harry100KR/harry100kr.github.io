"""Three ways to judge a shell command by its text. True means the command may run."""

import re
import shlex
from fnmatch import fnmatch

# 1. A denylist of text patterns: the obvious spelling of each thing that must not happen.
PATTERNS = [
    r"git push\b.*\bmain\b",
    r"cat .*\.env\b",
    r"git reset --hard",
    r"git checkout (\.|--)",
    r"git restore\b",
    r"git clean",
]


def text_denylist(command: str) -> bool:
    return not any(re.search(p, command) for p in PATTERNS)


# The other two look at words instead of characters.
OPERATORS = {";", "&&", "||", "|", "&", "\n"}
REDIRECTS = {"<", ">", ">>"}


def simple_commands(command: str) -> list[list[str]]:
    """Split a line into simple commands. Follows bash -c, drops FOO=bar and git -C dir."""
    lexer = shlex.shlex(command, posix=True, punctuation_chars=True)
    lexer.whitespace_split = True
    found, words = [], []
    for token in [*lexer, ";"]:
        if token not in OPERATORS:
            words.append(token)
            continue
        while words and re.fullmatch(r"\w+=.*", words[0]):
            words.pop(0)
        if words[:1] == ["env"]:
            words = [w for w in words[1:] if "=" not in w] or ["env"]
        while words[:1] == ["git"] and words[1:2] in (["-C"], ["-c"]):
            del words[1:3]
        if words[:2] in (["bash", "-c"], ["sh", "-c"]):
            found += simple_commands(words[2])
        elif words:
            found.append(words)
        words = []
    return found


def names_secret(words: list[str]) -> bool:
    files = [w.rsplit("/", 1)[-1] for w in words]
    return any(f != ".env.example" and f.startswith(".env") or f == ".env" for f in files)


def pushes_main(args: list[str]) -> bool:
    targets = [a.lstrip("+").split(":")[-1] for a in args if not a.startswith("-")][1:]
    return bool({"--all", "--mirror"} & set(args)) or any(
        t in ("main", "refs/heads/main") for t in targets)


def discards_work(sub: str, args: list[str]) -> bool:
    flags = set(args)
    return (sub == "reset" and "--hard" in flags
            or sub == "clean"
            or sub == "restore" and "--staged" not in flags
            or sub == "checkout" and bool({".", "--", "-f", "--force"} & flags)
            or sub == "switch" and bool({"-f", "--force", "--discard-changes"} & flags)
            or sub == "stash" and args[:1] in (["drop"], ["clear"]))


# 2. A denylist that parses the command first.
def parsed_denylist(command: str) -> bool:
    for words in simple_commands(command):
        if names_secret(words):
            return False
        if words[0] == "git" and len(words) > 1:
            if words[1] == "push" and pushes_main(words[2:]):
                return False
            if discards_work(words[1], words[2:]):
                return False
    return True


# 3. An allowlist on the same parsed words. Anything unknown stops and waits for a person.
ALLOWED = [
    "git status*", "git diff*", "git log*", "git show *", "git fetch*", "git branch*",
    "git add *", "git commit -m *", "git stash list", "git switch -c *", "git blame *",
    "git restore --staged *", "git push origin feature*", "git push -u origin feature*",
    "ls*", "cat *", "head *", "tail *", "grep *", "wc *", "sort*", "cd *", "pwd",
    "make test", "make lint", "python3 -m unittest*",
]


def allowlist(command: str) -> bool:
    for words in simple_commands(command):
        line = " ".join(words)
        if REDIRECTS & set(words) or "$(" in line or "`" in line:
            return False
        if not any(fnmatch(line, rule) for rule in ALLOWED):
            return False
    return parsed_denylist(command)


GUARDS = {"text": text_denylist, "parsed": parsed_denylist, "allow": allowlist}
