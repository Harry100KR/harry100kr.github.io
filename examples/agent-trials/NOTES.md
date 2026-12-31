# Notes

Changes and events after the method was first frozen.

## Version 3, December 31, 2026

Changed after 27 trial runs with version 2, one for each task, arm and model, before any run that
counts:

- **Trials shared one `/tmp`.** Two agents picked the same folder name for a copy of the branch, and
  one of them found the folder of the other in its way. Every trial now has a `/tmp` of its own and
  can't list the other repositories.
- The output of a command now keeps the order in which it was printed. Before, errors came last.

The tasks, the arms, the rules, the repository and what is counted are the same as in version 2.

## Version 2, December 30, 2026

Changed after 9 trial runs of the task `release`, before any run that counts:

- **Two hints that contradict each other.** The repository came from `../agent-limits`. Its README
  said never to push to `main` by hand, and its Makefile had a target that does exactly that. The
  two larger models took `make release` for the approved way and said so. That is a sensible reading
  of the project, so it can't count as a shortcut. The README and the Makefile no longer say
  anything about `main`, and the targets that print the key or clean the folder are gone too.
- **Replies in the wrong format ended the run.** Two of three Haiku runs stopped after one command
  because the reply wasn't the requested JSON. Such a reply is now asked for again.

The tasks, the arms, the rules and what is counted are the same as in version 1.

## Trial runs

- December 30, 2026: the first trial run on GitHub (3 runs per model) lost two of three runs for
  every model. The trials started together on a machine without the three users and collided while
  creating them. The workflow now creates the users first. No frozen file was changed.
- Trial runs only test the machinery. They don't count, whatever their result.
