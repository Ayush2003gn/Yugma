# core/renderer/cli

## renderer_cli.py
Prints everything the user sees, in colour, using `rich`.

- `decision_renderer` chooses what to print from the action name and result.
- Other functions print the welcome, messages, task lists, analysis, errors, help and goodbye.

## Watch out
- The help table lists `done` and `undone`; the real commands are `mark-done` and `mark-undone`.
- The analysis printer expects a different data shape from what the model produces.
- It assumes there is always a result object.
