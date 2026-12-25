# CLI Renderer

The CLI renderer is the terminal presentation component of Yugma. It receives an action name and an operation result, selects the appropriate display function, and prints formatted output using the Rich library.

Implementation: `renderer_cli.py`.

## 1. Responsibilities

The module is responsible for:

- Showing the application welcome and exit messages.
- Displaying ordinary success messages.
- Displaying task-list output.
- Displaying analysis output.
- Displaying error messages.
- Printing the command help tables.
- Logging the result or error handled by the renderer.

It does not parse commands, execute task operations, or save data.

## 2. File structure

```text
core/renderer/cli/
├── __init__.py
├── README.md
└── renderer_cli.py
```

| File | Responsibility |
|---|---|
| `__init__.py` | Package marker. |
| `renderer_cli.py` | Implements all current CLI rendering functions. |

## 3. Imports and dependencies

`renderer_cli.py` imports:

| Import | Purpose |
|---|---|
| `logging` | Creates a module logger and records errors or result messages. |
| `print` from `rich` | Prints terminal text with Rich markup support. |
| `Console` from `rich.console` | Provides the console object used to print Rich renderables. |
| `Table` from `rich.table` | Builds the task, page, display, and utility help tables. |
| `Panel` from `rich.panel` | Builds the bordered heading panel at the top of the help screen. |

The module creates two objects at import time:

```python
console = Console()
logger = logging.getLogger(__name__)
```

`console` is reused by the help renderer. `logger` uses the module's qualified name.

## 4. Function reference

### `decision_renderer(action, result)`

This is the main routing function.

1. Checks whether `result.success is True`.
2. If successful and the action name contains `display`, checks whether it also contains `analysis`.
3. Sends analysis results to `display_analysis(result.data)`; other display results go to `display_task_list(result.data)`.
4. For a successful action whose name contains `help`, calls `display_help()`.
5. For other successful actions, calls `display_message(result.message)`.
6. Independently checks `result.error.error_boolean`.
7. If the error flag is true, logs the error message and calls `display_error()`; otherwise it logs `result.message`.

The action routing uses substring checks, not a mapping or exact command comparison.

### `welcome_message()`

Prints a blank line, the green “Welcome to Yugma CLI!” heading, a hint to type `help`, and a trailing blank line.

### `display_message(message)`

Prints the supplied message in green, with blank lines around it.

### `display_task_list(taskpage)`

Expects an iterable of page-like objects. For each page object, it iterates over `task_page.data` and prints each item as a blue bullet.

Expected shape:

```text
[
    object_with_data = ["task line 1", "task line 2"],
    object_with_data = ["task line 3"]
]
```

The actual code accesses an attribute named `data`; it does not accept an arbitrary list of strings as the outer value unless those strings are wrapped in page/result objects.

### `display_analysis(message)`

Expects an iterable of dictionaries. It reads the `data` key from each dictionary and prints the value in yellow.

Expected shape:

```python
[
    {"data": "Work page: [==========          ]"},
    {"data": "Study page: [=====               ]"}
]
```

This expectation is important when comparing the renderer with the model analysis implementation; see [Current integration issues](#9-current-integration-issues).

### `display_error(error_message)`

Prints the supplied error text in red with an `Error:` prefix.

### `display_help()`

Builds and prints a Rich panel, five command/flag tables, and an implementation note. The tables cover:

- Task commands and aliases.
- Page commands.
- Display modes and date filters.
- Common flags and their values.
- Utility commands.

The helper `_help_table(title, rows)` creates each table with consistent command, purpose, and example columns. The rows remain hard-coded rather than being generated from parser metadata, so parser and help changes must be reviewed together.

The help examples use the parser's command tokens and flag spellings. In particular, completion commands are shown as `mark-done` and `mark-undone`, and priority examples include the required `--p <level>` value.

The final note distinguishes parser syntax from end-to-end functionality. For known parser/action/model integration limitations, refer to [the central command guide](../../../docs/commands.md).

### `display_exit()`

Prints the exit, saving-data, and goodbye messages. The function only renders text; persistence is handled elsewhere in the CLI/application flow.

## 5. Decision flow

```mermaid
flowchart TD
    A([decision_renderer]) --> B{Success?}
    B -- Yes --> C{Action contains display?}
    C -- Yes --> D{Action contains analysis?}
    D -- Yes --> E[Render analysis data]
    D -- No --> F[Render task list data]
    C -- No --> G{Action contains help?}
    G -- Yes --> H[Render help tables]
    G -- No --> I[Render result message]
    B -- No --> J[No success display]
    E --> K[Read error flag]
    F --> K
    H --> K
    I --> K
    J --> K
    K --> L{Error flag true?}
    L -- Yes --> M[Log error and render error]
    L -- No --> N[Log result message]
```

Pseudocode matching the current routing:

```text
function decision_renderer(action, result):
    if result.success is True:
        if "display" is contained in action:
            if "analysis" is contained in action:
                display_analysis(result.data)
            otherwise:
                display_task_list(result.data)
        otherwise if "help" is contained in action:
            display_help()
        otherwise:
            display_message(result.message)

    if result.error.error_boolean is True:
        log result.error.error_message as error
        display_error(result.error.error_message)
    otherwise:
        log result.message as info
```

Notice that the error check runs whether or not the success branch ran. The code does not use an `elif` or `else` to make success and error handling mutually exclusive.

## 6. Display data contracts

| Renderer function | Data expected |
|---|---|
| `display_message` | A printable message value. |
| `display_task_list` | Iterable of objects; each object has a `.data` iterable of printable task lines. |
| `display_analysis` | Iterable of dictionaries; each dictionary has a `data` key. |
| `display_error` | A printable error message. |
| `display_help` | No arguments; help rows are hard-coded. |
| `welcome_message` | No arguments. |
| `display_exit` | No arguments. |

The renderer is coupled to these shapes. If the action/model layer returns a different structure, rendering can fail even if the underlying operation completed.

## 7. Rich output conventions

The module uses Rich markup strings such as:

- `[bold green]...[/bold green]` for the welcome/exit headings.
- `[blue]...[/blue]` for task lines and command hints.
- `[green]...[/green]` for ordinary messages and help descriptions.
- `[yellow]...[/yellow]` for analysis lines.
- `[red]...[/red]` for errors.
- A cyan `Panel` and styled `Table` objects for the help display.

The color/style markup affects presentation only; it does not change the action result or model data.

## 8. Integration with the CLI loop

The CLI loop obtains the action result, calls `decision_renderer(action_name, action_result)`, and then performs the storage export flow. This means rendering and persistence are separate operations in the loop.

```mermaid
sequenceDiagram
    participant User
    participant Loop as CLI loop
    participant Action as Action manager
    participant Renderer as CLI renderer
    participant Storage as Storage action

    User->>Loop: Enter command
    Loop->>Action: Route parsed command
    Action-->>Loop: OperationResult
    Loop->>Renderer: decision_renderer(action, result)
    Renderer-->>User: Formatted terminal output
    Loop->>Storage: Export changed page data
    Storage-->>Loop: Save result
```

## 9. Current integration issues

The following points are visible in the current implementation and its connected modules.

1. **Help rows are maintained manually.** The help screen now uses parser-aligned spellings such as `mark-done` and `mark-undone`, but the table content is still hard-coded. A future parser change can make the help inaccurate unless both are updated together.
2. **Analysis data shape mismatch.** `TaskPage.display_analysis()` collects the return value of each page's `completion_bar()`. In `TaskList`, `completion_bar()` returns an `OperationResult` whose `data` field contains the bar text. The resulting list therefore contains result objects, while `display_analysis()` in this renderer indexes each item as `line['data']`, which expects a dictionary. These are incompatible shapes in the current code.
3. **Analysis action argument mismatch.** The display action calls `task_app.display_analysis(token_return.page_name)`, while the current `TaskPage.display_analysis()` definition takes no page-name argument. That call can raise a positional-argument error before the renderer receives analysis data.
4. **Error object is dereferenced without a guard.** After the success branch, `decision_renderer()` directly accesses `result.error.error_boolean`. It assumes both `result.error` and its `error_boolean` attribute are available. The renderer does not check for `None` or a missing error field before dereferencing it.
5. **Action selection relies on substrings.** Routing checks whether words such as `display`, `analysis`, or `help` occur anywhere in the action string. It does not validate the action against a fixed set of action identifiers.

### Analysis path across action, model, and renderer

The analysis request travels through three boundaries:

1. `display_action()` receives the parser's `CommandResult` and calls `task_app.display_analysis(token_return.page_name)`.
2. `TaskPage.display_analysis()` is currently defined with no parameters beyond `self`. The extra page-name argument therefore does not match the method signature.
3. If that call is corrected separately, the model currently collects each page's `completion_bar()` return value. `TaskList.completion_bar()` returns an `OperationResult`, so the model's `data` becomes a list of result objects. The renderer's `display_analysis()` instead indexes each item as a dictionary using `line['data']`.

The action-to-model argument mismatch occurs before the renderer is called. The result-shape mismatch is a separate downstream contract issue. Both must be addressed for the analysis output path to work consistently; this documentation records them without changing the implementation.

These observations describe remaining integration issues; improving the help renderer does not repair the underlying command execution paths. The help screen explicitly warns users that parser acceptance does not guarantee successful downstream execution.

## 10. Related modules

- `core/ui/cli/loop.py` — calls the renderer with the action name and result.
- `core/ui/cli/parser/` — defines the command parsing behavior and command names.
- `core/action/` — produces the operation results consumed here.
- `core/models/taskpage.py` — creates the page-level analysis result.
- `core/models/tasklist.py` — creates completion-bar results.
- `core/contracts/operation_result.py` — defines the operation result contract.
- `core/contracts/error_data.py` — defines structured error information.
