# Command-Line Interface — `core/ui/cli`

## 1. Purpose

The CLI package runs Yugma as an interactive terminal application. Its main responsibility is orchestration: it loads saved data, prompts for input, invokes the parser, sends parsed commands to the action layer, renders results, and persists changes.

The CLI loop does not implement task creation or task-management rules itself.

## 2. Main file

### `loop.py`

The file defines `start_up_loop()` and imports three application boundaries:

| Import | Why it is used |
|---|---|
| `logging` | Records input, parsed commands, action results, and interruption events. |
| `core.action.action_manager as action` | Loads/saves storage, builds the prompt path, and dispatches commands. |
| `core.ui.cli.parser.cli_parser as cli_token` | Converts typed text into a structured `CommandResult`. |
| `core.renderer.cli.renderer_cli as renderer` | Displays the welcome, errors, operation output, and exit message. |

The module creates a logger with `logging.getLogger(__name__)`. The imported modules are aliased to shorter names for use in the loop.

## 3. Startup sequence

When `start_up_loop()` begins:

1. Calls `action.import_storage()` and stores the returned result in `STORAGE`.
2. Sets `running = True`.
3. Calls `renderer.welcome_message()`.
4. If storage loading failed, logs and displays the error.
5. Enters the input loop.

A storage-load failure is displayed, but the current code does not immediately stop the application loop.

## 4. Main command lifecycle

```mermaid
flowchart TD
    A[start_up_loop] --> B[import_storage]
    B --> C[welcome_message]
    C --> D[Build prompt with command_paths]
    D --> E[input]
    E --> F{Blank after strip?}
    F -->|Yes| D
    F -->|No| G[parse_command]
    G --> H{Invalid command result?}
    H -->|Yes| I[display_error]
    I --> D
    H -->|No| J{exit command?}
    J -->|Yes| K[export_storage]
    K --> L[display_exit]
    L --> M[Stop loop]
    J -->|No| N[action_manager]
    N --> O[decision_renderer]
    O --> P[export_storage]
    P --> Q{Save failed?}
    Q -->|Yes| R[display_error]
    Q -->|No| D
    R --> D
```

### Step-by-step

1. **Prompt:** reads `action.command_paths()` and displays the prompt with ` > `.
2. **Input:** calls Python's `input()`.
3. **Blank input:** uses `strip()`; blank lines are ignored without parsing.
4. **Parsing:** calls `cli_token.parse_command(command_input)`.
5. **Parse result checks:** checks for `None` and for `command == "Invalid"`.
6. **Exit:** when both `command` and `action` equal `"exit"`, sets `running = False`, saves, displays the exit message, and continues to the loop condition.
7. **Execution:** other results go to `action.action_manager(parsed_result)`.
8. **Rendering:** calls `renderer.decision_renderer(parsed_result.action, action_result)`.
9. **Persistence:** calls `action.export_storage()` after the command and displays a save error if necessary.

## 5. Pseudocode

```text
function start_up_loop:
    storage_result = import_storage()
    running = true
    show_welcome()

    if storage_result failed:
        show_storage_error()

    while running:
        try:
            prompt = command_paths()
            input_text = read_input(prompt)

            if input_text is blank:
                continue

            parsed = parse_command(input_text)

            if parsed is None:
                show_parse_error()
                continue

            if parsed.command is "Invalid":
                show parsed.error
                continue

            if parsed.command is "exit" and parsed.action is "exit":
                running = false
                save_storage()
                show_exit()
                continue

            result = action_manager(parsed)
            render(parsed.action, result)
            save_storage()

        except KeyboardInterrupt:
            show_exit()
            save_storage()
            stop loop
```

This pseudocode describes the sequence; the Python implementation is the source of truth for exact control flow.

## 6. Storage integration

The CLI does not read or write JSON files directly.

- Startup uses `action.import_storage()`.
- After a normal command, it uses `action.export_storage()`.
- Exit also triggers `action.export_storage()`.
- A keyboard interrupt triggers a save attempt before leaving.

The action/storage layer decides which pages need creation, deletion, or rewriting. See [Action layer](../../action/README.md) and [Storage](../../storage/README.md).

## 7. Error and interruption handling

### Storage errors

Both load and save results are checked through `success`. When false, the loop logs `STORAGE.error.error_message` and calls `renderer.display_error()`.

### Invalid commands

A parser result with `command == "Invalid"` is displayed as an error and the loop continues. It is not passed to the action manager.

### Parse result is `None`

The loop has a defensive `parsed_result is None` check. It displays a generic parse error and continues.

### Keyboard interrupt

The `except KeyboardInterrupt` block logs a critical event, displays the exit message, attempts to save, reports a save error if necessary, and breaks out of the loop.

### Unhandled end-of-file and tokenisation errors

The current loop catches only `KeyboardInterrupt`. An `EOFError` from terminal end-of-file input is not caught. Likewise, `shlex.split()` can raise `ValueError` for malformed quoting; this is not caught here.

## 8. Important parser/loop contract edge case

In `cli_parser.py`, whitespace-only input reaches `if not parts` and returns `(None, [])`, a tuple. The loop expects parser output to have attributes such as `.command`, so direct use of that parser path would fail.

The interactive loop currently prevents this particular case by checking `if not command_input.strip(): continue` before calling the parser. The parser should nevertheless return one consistent contract type for all inputs.

## 9. Related documentation

- [UI layer](../README.md) — overall interface boundary.
- [Parser](parser/README.md) — tokenisation and command-specific parsing.
- [Action layer](../../action/README.md) — dispatch and execution.
- [CLI renderer](../../renderer/cli/README.md) — terminal presentation.
- [Storage](../../storage/README.md) — persistence implementation.
