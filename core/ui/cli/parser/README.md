# core/ui/cli/parser

Turns a line of text into a `CommandResult`. It only reads and checks input. It never changes tasks.

## Files
| File | Handles |
|---|---|
| `cli_parser.py` | Splits the line and picks a parser by first word |
| `page_parser.py` | `page add / remove / set-default` |
| `add_parser.py` | `add`, `create` |
| `update_parser.py` | `update` |
| `remove_parser.py` | `remove`, `delete` |
| `mark_done_parser.py` | `mark-done` |
| `mark_undone_parser.py` | `mark-undone` |
| `priority__parser.py` | `priority` |
| `display_parser.py` | `display`, plus help, exit and unknown input |
| `helpers.py` | Reads flag values, dates and priority |

## Flags
`-t` task text, `-uid` or `-iid` task ID (not both), `--c` page, `--p` low/medium/high, `--md` done, `--mu` not done, `--d` or `--default` default page.

## Rules in helpers.py
- A flag's value is the next word. It may not start with `-`.
- A missing or unknown priority becomes `medium`.
- A missing status means not done.
- Dates are converted to whole numbers.

## Watch out
- Unknown flags are ignored silently.
- Some errors are labelled with the wrong command name (`mark_done`).
- `update` always sends a priority, so it resets to medium.
- `--mu` has no effect on `update`.
