# Yugma CLI Command Reference

This document is the central reference for commands accepted by the current CLI parser. Syntax and behavior are derived from the parser, action, model, and renderer source in this repository.

> **Important:** A command being accepted by the parser does not guarantee that its full action/model path works correctly. Known integration limitations are called out below. No runtime test result is implied.

## 1. Start the application

From the repository root:

```bash
python main.py
```

Yugma then displays an interactive prompt. Enter one command at a time.

## 2. Syntax conventions

| Notation | Meaning |
|---|---|
| `<value>` | Replace with a real value. Do not type the angle brackets. |
| `[optional]` | Optional argument or flag. |
| `"text with spaces"` | Quote multi-word values. The parser uses Python's `shlex.split()`. |
| `-uid` | User-facing task identifier. |
| `-iid` | Internal task identifier. |
| `--c` | Page/category name. |

For task commands that target an existing task, provide exactly one of `-uid` or `-iid`. A page can usually be supplied with `--c`; when omitted, task model operations use the currently selected default page. A default page must exist for this fallback to work.

## 3. Task commands

### 3.1 Add a task

**Accepted command names:** `add`, `create`

Syntax:

```text
add -t "<task name>" [--c "<page name>"] [--p <low|medium|high>] [--md|--mark-done|--mu|--mark-undone]
create -t "<task name>" [--c "<page name>"] [--p <low|medium|high>] [--md|--mark-done|--mu|--mark-undone]
```

Examples:

```text
add -t "Read Python documentation"
add -t "Prepare project notes" --c "Study"
add -t "Submit assignment" --p high
add -t "Finish report" --c "Work" --p medium --md
add -t "Plan weekend" --mu
```

| Flag | Purpose |
|---|---|
| `-t` | Required task text. |
| `--c` | Optional target page/category. |
| `--p` | Optional priority: `low`, `medium`, or `high`. |
| `--md`, `--mark-done` | Create the task with done status. |
| `--mu`, `--mark-undone` | Create the task with pending status. |

If no status flag is supplied, the task is created as pending. If both done and undone flags are supplied, the parser checks the done flags first. The priority validator falls back to `medium` for an omitted value; invalid priority text is also represented by a medium fallback in the current parser.

### 3.2 Update a task

Syntax:

```text
update (-uid <task-uid>|-iid <task-iid>) -t "<new task name>" [--c "<page name>"] [--p <low|medium|high>] [--md|--mark-done|--mu|--mark-undone]
```

Examples:

```text
update -uid <task-uid> -t "Revised task title"
update -iid <task-iid> -t "Finish chapter 4" --c "Study"
update -uid <task-uid> -t "Submit report" --p high --md
```

| Flag | Purpose |
|---|---|
| `-uid` or `-iid` | Required task identifier; use one, not both. |
| `-t` | Required replacement task text. |
| `--c` | Optional page/category. |
| `--p` | Priority input. See the limitation below. |
| `--md`, `--mark-done` | Requests done status. |
| `--mu`, `--mark-undone` | Parser accepts the pending-status flag. |

**Current limitation:** the update action applies a status change only when the parsed status is `True`. The parser represents the undone flag as `False`, so the undone option is not applied by this action. Also, an omitted `--p` is converted to the default `medium` value and passed to the action, which can reset an existing task's priority. Treat priority behavior on update as a known limitation.

### 3.3 Remove a task

**Accepted command names:** `remove`, `delete`

Syntax:

```text
remove (-uid <task-uid>|-iid <task-iid>) [--c "<page name>"]
delete (-uid <task-uid>|-iid <task-iid>) [--c "<page name>"]
```

Examples:

```text
remove -uid <task-uid>
delete -iid <task-iid> --c "Work"
```

The parser requires one task identifier. If `--c` is omitted, UID resolution and model operations use the default page context.

### 3.4 Mark a task done

Syntax:

```text
mark-done (-uid <task-uid>|-iid <task-iid>) [--c "<page name>"]
```

Example:

```text
mark-done -uid <task-uid>
mark-done -iid <task-iid> --c "Study"
```

### 3.5 Mark a task pending (undone)

Syntax:

```text
mark-undone (-uid <task-uid>|-iid <task-iid>) [--c "<page name>"]
```

Example:

```text
mark-undone -uid <task-uid>
mark-undone -iid <task-iid> --c "Work"
```

**Help-screen mismatch:** the current Rich help table displays `done` and `undone`, but those are not accepted top-level command names. Use `mark-done` and `mark-undone`.

### 3.6 Change task priority

Parser syntax:

```text
priority (-uid <task-uid>|-iid <task-iid>) --p <low|medium|high> [--c "<page name>"]
```

Example parser input:

```text
priority -uid <task-uid> --p high
priority -iid <task-iid> --p low --c "Work"
```

Accepted priority values are `low`, `medium`, and `high`.

**Current integration limitation:** the priority parser returns action `set-priority`, while `priority_action.py` checks for action `priority`. The dispatcher routes the command to the priority action module, but this action-name mismatch means the normal priority operation is not reached as written. These examples document accepted parser syntax, not a guarantee of successful priority changes.

## 4. Page commands

Page names containing spaces should be quoted.

### 4.1 Add a page

Syntax:

```text
page add "<page name>" [--default|--d]
```

Examples:

```text
page add "Study"
page add "Personal Work" --default
page add "Projects" --d
```

The optional `--default` or `--d` flag requests that the newly added page also become the default page.

### 4.2 Remove a page

Syntax:

```text
page remove "<page name>"
```

Example:

```text
page remove "Study"
```

Removing the current default page clears the default-page reference.

### 4.3 Set the default page

Syntax:

```text
page set-default "<page name>"
```

Example:

```text
page set-default "Personal Work"
```

The selected page is then used by task operations that omit `--c`.

## 5. Display commands

The display parser supports the following forms. Use `--c` to scope a display operation to a page.

### 5.1 Display all tasks

```text
display
display --all
display --all --c "Study"
```

With no arguments, the parser requests all tasks. To select a specific page, use `--all --c "<page name>"`; a category flag by itself does not select the all-tasks branch.

### 5.2 Display done or pending tasks

```text
display --done
display --done --c "Work"
display --pending
display --pending --c "Study"
```

### 5.3 Display completion analysis

```text
display --analysis
display --A
```

The parser accepts both `--analysis` and `--A`.

**Current integration limitation:** the display action passes a page argument to `TaskPage.display_analysis()`, although that model method accepts no page argument. The model also returns completion-bar `OperationResult` objects while the renderer expects dictionary-like entries. Analysis output therefore has a model/action/renderer data-shape mismatch in the current source.

### 5.4 Display by date

| Filter | Parser syntax | Values |
|---|---|---|
| Year | `display --year <year>` | Four-digit year, e.g. `2026`. |
| Month | `display --month <month> <year>` | Numeric month followed by year, e.g. `12 2026`. |
| Week | `display --week <week> <year>` | Week number followed by year. |
| Day | `display --day <day> <month> <year>` | Day, month, then year. |

Examples:

```text
display --year 2026
display --month 12 2026
display --week 51 2026
display --day 25 12 2026
display --day 25 12 2026 --c "Personal Work"
```

The parser converts these values to integers, but the helper does not validate calendar ranges (for example, whether a month is between 1 and 12). The downstream date-display action/model integration also has signature inconsistencies in the current source; these command forms describe parser syntax and should not be treated as verified working date filters.

## 6. Utility commands

| Command | Alias | Purpose |
|---|---|---|
| `help` | — | Displays the Rich help tables. |
| `exit` | `bye` | Saves storage and exits the interactive loop. |

Examples:

```text
help
exit
bye
```

The loop also handles Ctrl+C by displaying the exit message and attempting to save storage.

## 7. Quick reference

| Operation | Command shape |
|---|---|
| Add task | `add -t "<task>"` |
| Add task to page | `add -t "<task>" --c "<page>"` |
| Update task | `update -uid <uid> -t "<new text>"` |
| Remove task | `remove -iid <iid>` |
| Mark done | `mark-done -uid <uid>` |
| Mark pending | `mark-undone -uid <uid>` |
| Set priority (parser syntax) | `priority -uid <uid> --p high` |
| Add page | `page add "<page>"` |
| Add default page | `page add "<page>" --default` |
| Remove page | `page remove "<page>"` |
| Select default page | `page set-default "<page>"` |
| Display all | `display --all` |
| Display done | `display --done` |
| Display pending | `display --pending` |
| Display analysis (parser syntax) | `display --analysis` |
| Help | `help` |
| Exit | `exit` |

## 8. Identifier and page selection notes

- **UID** is the user-facing task identifier accepted by task command parsers through `-uid`.
- **IID** is the internal task identifier accepted through `-iid`.
- For existing-task commands, provide one identifier, not both.
- `--c "<page name>"` selects a page/category for supported task and display operations.
- If the page is omitted for task operations, the model uses the selected default page. If no default page exists, the operation can fail.
- Page commands use the page name as a positional value after `add`, `remove`, or `set-default`.

## 9. Known command-layer limitations

These observations are based on source inspection, not a runtime test report:

1. **Priority action mismatch:** parser action is `set-priority`; action implementation checks `priority`.
2. **Update undone flag:** parser accepts the undone flag, but the update action only calls `mark_done` when status is true.
3. **Update priority default:** omitted priority is normalized to `medium` and still passed to the update action.
4. **Analysis integration:** action passes an argument the model method does not accept, and the returned data shape differs from the renderer's expected shape.
5. **Date display integration:** parser forms are present, but the display action/model method signatures are not consistently aligned for all date filters.
6. **Help labels:** renderer displays `done` and `undone`; parser accepts `mark-done` and `mark-undone`.
7. **Parser validation:** unknown extra tokens are not uniformly rejected, and some malformed command paths can return incomplete or incorrectly labelled `CommandResult` objects.

For implementation details, see [CLI parser documentation](../core/ui/cli/parser/README.md), [Action layer documentation](../core/action/README.md), [Application architecture](architecture.md), and [CLI renderer documentation](../core/renderer/cli/README.md).

## 10. Source files reviewed

- `core/ui/cli/parser/cli_parser.py`
- `core/ui/cli/parser/helpers.py`
- `core/ui/cli/parser/add_parser.py`
- `core/ui/cli/parser/update_parser.py`
- `core/ui/cli/parser/remove_parser.py`
- `core/ui/cli/parser/priority__parser.py`
- `core/ui/cli/parser/mark_done_parser.py`
- `core/ui/cli/parser/mark_undone_parser.py`
- `core/ui/cli/parser/page_parser.py`
- `core/ui/cli/parser/display_parser.py`
- `core/action/action_manager.py`
- `core/action/priority_action.py`
- `core/action/update_action.py`
- `core/action/display_action.py`
- `core/models/taskpage.py`
- `core/renderer/cli/renderer_cli.py`
