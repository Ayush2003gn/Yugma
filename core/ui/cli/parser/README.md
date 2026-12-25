# CLI Parser — `core/ui/cli/parser`

## 1. Purpose and boundary

The parser converts a raw command-line string into a structured `CommandResult`. It identifies the command, separates arguments, reads flags, validates selected values, and stores the result in contract objects.

The parser does not execute task operations, mutate `Task` objects, or save JSON files. Those responsibilities belong to the action, model, and storage layers.

## 2. Position in the application

```mermaid
flowchart TD
    A[Raw terminal text] --> B[parse_command]
    B --> C[shlex.split]
    C --> D[command_handler]
    D --> E{First token}
    E -->|page| P[cmd_page]
    E -->|add / create| AD[cmd_add]
    E -->|update| U[cmd_update]
    E -->|remove / delete| RM[cmd_remove]
    E -->|priority| PR[cmd_priority]
    E -->|mark-done| MD[cmd_mark_done]
    E -->|mark-undone| MU[cmd_mark_undone]
    E -->|display| DS[cmd_display]
    E -->|help| HP[cmd_help]
    E -->|exit / bye| EX[cmd_exit]
    E -->|other| IV[cmd_invalid]
    P --> CR[CommandResult]
    AD --> CR
    U --> CR
    RM --> CR
    PR --> CR
    MD --> CR
    MU --> CR
    DS --> CR
    HP --> CR
    EX --> CR
    IV --> CR
```

## 3. File-by-file reference

| File | Main function(s) | Responsibility |
|---|---|---|
| `cli_parser.py` | `parse_command()`, `command_handler()` | Tokenises input and selects a command parser. |
| `helpers.py` | `safe_get_value()`, `safe_get_date()`, `validate_priority()`, `validate_status()`, `validate_default()` | Reads argument values and validates common flag values. |
| `page_parser.py` | `cmd_page()` | Parses page add, remove, and set-default requests. |
| `add_parser.py` | `cmd_add()` | Parses task creation details and optional flags. |
| `update_parser.py` | `cmd_update()` | Parses task identifier, replacement text, page, and flags. |
| `remove_parser.py` | `cmd_remove()` | Parses a task identifier and optional page. |
| `mark_done_parser.py` | `cmd_mark_done()` | Parses a completion request. |
| `mark_undone_parser.py` | `cmd_mark_undone()` | Parses a pending/reopen request. |
| `priority__parser.py` | `cmd_priority()` | Parses task identifier and priority. |
| `display_parser.py` | `cmd_display()`, `cmd_help()`, `cmd_exit()`, `cmd_none()`, `cmd_invalid()` | Parses display filters and creates help/exit/error command results. |

The filename `priority__parser.py` contains two underscores before `parser`; imports must use that exact module name unless the source file is renamed.

## 4. Imports and dependencies

### Shared contracts

Command parsers import some or all of:

- `CommandResult`: the common parser output object.
- `ErrorData`: structured parser error details.
- `FlagsData`: priority, status, and default-page flags.
- `DateData`: date values for display filters.
- `ValidationResult` and `DateValidationResult`: helper return types.

### Standard library

- `shlex` in `cli_parser.py`: splits command text using shell-like quoting rules, allowing a quoted task or page name to remain one argument.
- `logging`: records parser routing and validation events.

### Helper imports

Several parser modules use `from core.ui.cli.parser.helpers import *`. This imports helper names into the parser module's namespace. It is concise, but it makes dependencies less explicit and can make it harder to see which functions a module uses. Explicit imports would improve maintainability.

## 5. Entry point: `parse_command()`

The current implementation:

1. Calls `command.strip()`.
2. Passes the result to `shlex.split()`.
3. If no tokens remain, logs a warning and returns `(None, [])`.
4. Converts the first token to lowercase.
5. Passes the remaining tokens to `command_handler()`.

The normal successful path returns the command-specific parser result, generally a `CommandResult`.

### Why `shlex.split()`?

Basic `str.split()` separates at every whitespace character. `shlex.split()` recognises quoted segments, so a command such as:

```text
add -t "Read the Python guide" --c "Personal Tasks"
```

can be tokenised with the task text and page name each preserved as one argument value.

Pseudocode:

```text
function parse_command(text):
    tokens = shell_split(trim(text))
    if tokens is empty:
        return (None, [])

    command = lowercase(tokens[0])
    arguments = tokens after first token
    return command_handler(command, arguments)
```

## 6. Command routing

`command_handler(cmd, argument)` uses Python's `match/case` statement.

| First token | Parser |
|---|---|
| `page` | `cmd_page` |
| `add`, `create` | `cmd_add` |
| `delete`, `remove` | `cmd_remove` |
| `priority` | `cmd_priority` |
| `mark-done` | `cmd_mark_done` |
| `mark-undone` | `cmd_mark_undone` |
| `display` | `cmd_display` |
| `update` | `cmd_update` |
| `help` | `cmd_help` |
| `exit`, `bye` | `cmd_exit` |
| unmatched token | `cmd_invalid` |

Command matching is case-insensitive because the first token is lowercased. Argument values are not all normalised in the same way.

## 7. Shared helper functions

### `safe_get_value(argument, flag)`

Returns a `ValidationResult`.

- If the flag is absent, returns an invalid result with a missing-flag error.
- If the flag has no following token, returns a missing-value error.
- If the next token begins with `-`, it is treated as another flag and the value is considered missing.
- Otherwise returns the next token as a valid value.

The helper reads the first occurrence of a flag using `argument.index(flag)`.

### `safe_get_date(argument, date_type)`

Returns a `DateValidationResult` for supported date selectors:

| Selector | Values read after selector |
|---|---|
| `--year` | year |
| `--month` | month, year |
| `--week` | week, year |
| `--day` | day, month, year |

The values are converted with `int()`. Conversion and missing-index errors are caught and returned as invalid date results. The helper does not check calendar ranges such as month 1–12 or day validity for a particular month.

### `validate_priority(priority)`

- Missing priority returns valid `"medium"` with `used_default=True`.
- `low`, `medium`, and `high` are accepted after lowercasing.
- An unknown value returns `"medium"` with `is_valid=False` and `used_default=True`.

Callers do not all treat the invalid/default combination identically; inspect each parser's handling before assuming an invalid priority blocks the command.

### `validate_status(status)`

- Missing status defaults to `False` (not done).
- `--md` and `--mark-done` map to `True`.
- `--mu` and `--mark-undone` map to `False`.
- Other values return an invalid result.

### `validate_default(default)`

- Missing value defaults to `False`.
- `--d` and `--default` map to `True`.
- Other values are invalid.

The current `page_parser.py` checks the presence of these tokens directly rather than calling `validate_default()`.

## 8. Command-specific behaviour

### Page commands

`cmd_page()` recognises:

- `page add <name>`
- `page remove <name>`
- `page set-default <name>`

For add, it also checks `--default` and `--d`. The page name is read as the token immediately after the subcommand. If no recognised subcommand is found, the function currently reaches its end without an explicit return.

### Add task

`cmd_add()` requires `-t <task text>`. It optionally reads `--c <category>`, `--p <priority>`, and completion flags `--md` / `--mark-done` or `--mu` / `--mark-undone`.

When no category is supplied, it creates a command result without `page_name`, allowing the action/model layer to use the default page. If `--c` is present but has no value, the parser returns a command result carrying an error and a message that says it will use the default page; consumers should inspect the error rather than assume the category was supplied.

### Update task

`cmd_update()` requires exactly one of `-uid` or `-iid`, plus `-t <replacement text>`. It optionally reads category and status/priority flags.

The parser always constructs `FlagsData` with `priority=priority.value`. Because a missing `--p` is converted to the default `"medium"`, the action layer receives a medium priority even when the user did not specify one.

### Remove task

`cmd_remove()` requires one task identifier: `-uid` or `-iid`. It optionally reads `--c <category>`.

### Mark done / undone

The respective parsers require one task identifier and optionally accept `--c <category>`. They produce action values `mark-done` and `mark-undone`, while the top-level command fields are `mark_done` and `mark_undone`.

### Priority

`cmd_priority()` requires a task identifier and a valid priority value supplied with `--p`. It optionally accepts a category and returns a `FlagsData` object containing the selected priority.

### Display

`cmd_display()` recognises these modes:

| Argument | Result action | Date fields |
|---|---|---|
| no arguments | `display-all` | none |
| `--all` | `display-all` | none |
| `--analysis` or `--A` | `display-analysis` | none |
| `--year N` | `display-by-year` | year |
| `--month M Y` | `display-by-month` | month, year |
| `--week W Y` | `display-by-week` | week, year |
| `--day D M Y` | `display-by-day` | day, month, year |
| `--done` | `display-done` | none |
| `--pending` | `display-pending` | none |

The optional `--c <category>` is read before selecting the display mode. The parser creates `DateData` for date-based modes.

### Help, exit, empty and invalid commands

- `cmd_help()` returns command/action `help`.
- `cmd_exit()` returns command/action `exit`.
- `cmd_none()` creates a `CommandResult` with command `"None"` and an error.
- `cmd_invalid(cmd)` creates a `CommandResult` with command `"Invalid"` and an error.

## 9. Flag and argument reference

This table describes flags observed in the current parser source; it is not a guarantee that every flag is meaningful for every command.

| Token | Purpose | Used by |
|---|---|---|
| `-t` | Task text | add, update |
| `-uid` | User-facing task identifier | update, remove, mark, priority |
| `-iid` | Internal task identifier | update, remove, mark, priority |
| `--c` | Page/category | page-independent task and display parsers |
| `--p` | Priority: low, medium, high | add, update, priority |
| `--md`, `--mark-done` | Mark done | add, update |
| `--mu`, `--mark-undone` | Mark not done | add, update |
| `--d`, `--default` | Set default page | page add |
| `--all` | Display all | display |
| `--analysis`, `--A` | Display analysis | display |
| `--year`, `--month`, `--week`, `--day` | Date filters | display |
| `--done`, `--pending` | Completion filters | display |

The `safe_get_value` helper treats a next token beginning with `-` as a missing value. Consequently, a value that legitimately begins with a hyphen cannot be supplied through this helper without changing the parsing rules.

## 10. End-to-end example

Input:

```text
add -t "Read the Python guide" --c "Study" --p high --md
```

Conceptual processing:

1. `shlex.split()` separates the command and arguments while preserving quoted values.
2. `command_handler()` selects `cmd_add()`.
3. `cmd_add()` reads `-t`, `--c`, and `--p`.
4. `validate_priority()` accepts `high`.
5. `validate_status()` maps `--md` to `True`.
6. `cmd_add()` returns a `CommandResult` with command `add`, action `add-task`, task text, page name, and flags.
7. The CLI passes that result to the action layer; the parser itself has not created a task.

Pseudocode:

```text
tokens = shell_split(input)
handler = find_handler(lowercase(tokens[0]))
command_result = handler(tokens after first token)
return command_result
```

## 11. Verified limitations and edge cases

The following are observations from the current source:

1. **Whitespace-only direct call:** `parse_command()` returns `(None, [])`, not a `CommandResult`. The interactive loop skips blank input first, but other callers may not.
2. **Unclosed quotes:** `shlex.split()` may raise `ValueError`; `parse_command()` does not catch it.
3. **Unsupported page subcommand:** `cmd_page()` has no final fallback return, so an unrecognised subcommand can return `None`.
4. **Date range validation:** `safe_get_date()` converts date tokens to integers but does not validate calendar ranges.
5. **Update priority default:** `cmd_update()` always puts the validated priority into `FlagsData`; an omitted priority becomes medium and may reset an existing priority when the action executes.
6. **Update completion flags:** `cmd_update()` supports both done and undone tokens through `validate_status()`; verify the action layer's handling before assuming every flag has the intended effect.
7. **Wrong command labels in errors:** some missing/duplicate task-ID error branches in `update_parser.py`, `remove_parser.py`, and `priority__parser.py` construct `CommandResult(command="mark_done")` even though they belong to other commands.
8. **Duplicate category extraction:** `remove_parser.py` calls `safe_get_value(argument, "--c")` twice in succession; the second assignment replaces the first with an equivalent result.
9. **Wildcard imports:** several parser modules import helpers using `*`, obscuring the exact dependency list.
10. **Unknown flags:** there is no general pass that rejects every unrecognised argument; command parsers may ignore tokens they do not inspect.
11. **Priority fallback:** an unknown priority is represented as invalid with a default value of medium. Some parsers do not reject that invalid result, so callers may receive the fallback value.
12. **Page add missing category value:** `cmd_add()` returns a command result with an error when `--c` is present without a value, while its message mentions using the default page. This is a mixed signal that should be treated as an error path.

These are documentation findings only. No parser behaviour is changed by this README update.

## 12. Related documentation

- [UI layer](../../README.md) — overall UI architecture.
- [CLI loop](../README.md) — invokes the parser and handles the result.
- [Contracts](../../../contracts/README.md) — parser output and validation data classes.
- [Action layer](../../../action/README.md) — consumes parsed commands.
