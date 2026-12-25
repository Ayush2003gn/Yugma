# Yugma — Current Application Architecture

## 1. Introduction

Yugma is a command-line task-management application written in Python. Its source code is divided into packages for user interaction, command parsing, task operations, data models, storage, terminal output, and supporting services.

This document describes the implementation currently present in the repository. It does not describe proposed or future architecture.

## 2. Main Components

| Component | Main responsibility |
|---|---|
| Entry point | Initializes logging and starts the application. |
| Core manager | Starts the CLI input loop. |
| CLI loop | Controls the application's interaction cycle. |
| Parser | Converts command text into structured command information. |
| Action manager | Selects the action module for a command. |
| Action modules | Perform individual application operations. |
| Models | Represent tasks and pages. |
| Storage | Loads and saves application data. |
| Renderer | Displays messages and operation results. |
| Services | Provides supporting functionality such as logging. |

## 3. High-Level Architecture

```mermaid
flowchart TD
    A["main.py"] --> B["core/manager.py"]
    B --> C["CLI Input Loop"]
    C --> D["Command Parser"]
    D --> E["Action Manager"]
    E --> F["Action Modules"]
    F --> G["Models and Application State"]
    F --> H["Storage Actions"]
    H --> I["JSON Storage"]
    C --> J["Renderer"]
    F --> J
    A --> K["Logging Service"]
    C --> K
    E --> K
```

This is a simplified conceptual view of the main components, not a complete diagram of every import.

## 4. Application Startup

The startup sequence in the current source is:

1. `main.py` imports the logging service and core manager.
2. It initializes logging using `core.services.logger.start_up()`.
3. When executed directly, it logs startup and calls `manager.start()`.
4. `core/manager.py` calls `cli_loop.start_up_loop()`.
5. The CLI loop loads stored data and displays the welcome message.

### Startup pseudocode

```text
BEGIN
    Import logging service
    Import core manager
    Initialize logging

    IF this file is executed directly:
        Log application startup
        Start core manager
        Log application termination
END
```

## 5. Command Execution Flow

The CLI loop receives user input, passes it to the parser, handles special cases, calls the action manager, displays the result, and requests storage saving.

```mermaid
flowchart TD
    A["Start CLI loop"] --> B["Load stored data"]
    B --> C["Display welcome message"]
    C --> D["Read user command"]
    D --> E{"Input empty?"}
    E -- Yes --> D
    E -- No --> F["Parse command"]
    F --> G{"Parsed result valid?"}
    G -- No --> H["Display parsing error"]
    H --> D
    G -- Yes --> I{"Exit command?"}
    I -- Yes --> J["Save storage"]
    J --> K["Display exit message"]
    I -- No --> L["Call action manager"]
    L --> M["Execute selected action"]
    M --> N["Render operation result"]
    N --> O["Save storage"]
    O --> D
```

The source also handles `KeyboardInterrupt`: it displays the exit message, attempts to save storage, and leaves the loop.

### Simplified command-loop pseudocode

```text
FUNCTION start_up_loop
    Load stored data
    Set running = True
    Display welcome message

    WHILE running:
        Read command input

        IF input is blank:
            Continue loop

        Parse command

        IF parsing failed:
            Display error
            Continue loop

        IF command is invalid:
            Display error
            Continue loop

        IF command is exit:
            Set running = False
            Save data
            Display exit message
            Continue loop

        Execute command through action manager
        Display operation result
        Save data
    END WHILE
END FUNCTION
```

This pseudocode is simplified. The actual function also checks storage-operation results and handles keyboard interruption.

## 6. CLI Loop

**Source:** `core/ui/cli/loop.py`

The `start_up_loop()` function controls the main interaction cycle. It:

- Loads storage before accepting commands.
- Displays the welcome message.
- Reads terminal input.
- Ignores blank input.
- Calls the parser.
- Handles missing or invalid parsed results.
- Handles the exit command.
- Calls the action manager for ordinary commands.
- Displays operation results through the renderer.
- Requests storage saving after operations.
- Handles keyboard interruption.

## 7. Command Parser

**Source:** `core/ui/cli/parser/cli_parser.py`

The parser converts the user's text into a structured command result.

It uses Python's `shlex.split()` to split the input into tokens while respecting quoted text. For example:

```text
add "Complete mathematics assignment"
```

The quoted task text is treated as one argument.

### `parse_command(command)`

- Strips surrounding whitespace.
- Splits the command using `shlex.split()`.
- Extracts the command name.
- Separates the remaining arguments.
- Passes the command and arguments to `command_handler()`.

### `command_handler(cmd, argument)`

Uses Python's `match` statement to select a parser function.

| User command | Parser function |
|---|---|
| `page` | `cmd_page()` |
| `add`, `create` | `cmd_add()` |
| `delete`, `remove` | `cmd_remove()` |
| `priority` | `cmd_priority()` |
| `mark-done` | `cmd_mark_done()` |
| `mark-undone` | `cmd_mark_undone()` |
| `display` | `cmd_display()` |
| `update` | `cmd_update()` |
| `help` | `cmd_help()` |
| `exit`, `bye` | `cmd_exit()` |

The detailed argument handling is delegated to the individual parser modules.

## 8. Action Manager

**Source:** `core/action/action_manager.py`

The action manager connects parsed commands to the modules that perform operations. It checks the parsed command value and calls the corresponding action function.

Examples include:

- `add` → `add_action.add_action()`
- `update` → `update_action.update_action()`
- `remove` → `remove_action.remove_action()`
- `priority` → `priority_action.priority_action()`
- `display` → `display_action.display_action()`

The selected action receives the parsed command information and the shared `task_app` object.

### Shared application state

The module creates this object at import time:

```python
task_app = TaskPage()
```

Action functions receive and use this same object during the running process.

The module also creates a storage-action object:

```python
storageaction = storage_action.storage_action(task_app)
```

The functions `import_storage()` and `export_storage()` call its `load_storage()` and `save_storage()` methods.

## 9. Models and Application Data

The `core/models/` package contains the application's task and page data structures. The `TaskPage` object is especially important because it is the shared state object passed to action modules.

For exact attributes and methods, refer to the corresponding model source files and the `core/models/README.md` documentation.

## 10. Storage and Persistence

The CLI loop requests storage loading at startup and saving after normal command execution and during exit handling.

The action manager provides `import_storage()` and `export_storage()` as the connection between the CLI loop and the storage action. The detailed storage implementation is described in `core/storage/README.md`.

## 11. Rendering

The CLI loop imports `core.renderer.cli.renderer_cli`.

The renderer presents welcome messages, errors, exit messages, and operation results. For ordinary operations, the loop calls:

```python
renderer.decision_renderer(action_name, action_result)
```

This separates terminal presentation from the operation logic.

## 12. Logging

The entry point initializes logging using:

```python
core.services.logger.start_up()
```

Other modules obtain module-specific loggers using `logging.getLogger(__name__)`. The source records events such as startup, received commands, action results, errors, and shutdown.

## 13. Main Import Relationships

The following is a simplified view of the imports in the inspected source files:

```text
main.py
 ├── core.services.logger
 └── core.manager
      └── core.ui.cli.loop
           ├── core.action.action_manager
           ├── core.ui.cli.parser.cli_parser
           └── core.renderer.cli.renderer_cli

core.action.action_manager
 ├── core.models.taskpage
 ├── core.action.page_action
 ├── core.action.add_action
 ├── core.action.update_action
 ├── core.action.remove_action
 ├── core.action.priority_action
 ├── core.action.mark_done_action
 ├── core.action.mark_undone_action
 ├── core.action.display_action
 └── core.action.storage_action
```

This is not an exhaustive dependency graph. Individual action modules import their own dependencies.

## 14. Error Handling Visible in the CLI Loop

The current CLI loop contains handling for these situations:

- Blank input is ignored.
- A missing parsed result causes an error message and another loop iteration.
- An invalid command is displayed as an error.
- Failed storage operations are logged and displayed.
- A keyboard interruption triggers an exit message and a storage-save attempt.

Individual parser, action, and storage modules may contain additional validation and error handling.

## 15. Current Issues and Verification Status

This section records observations from source inspection. It does not claim that the application has been run or that a test has failed.

### Command naming across layers

The CLI parser recognizes the user-facing strings `mark-done` and `mark-undone`. The action manager checks the internal parsed command values `mark_done` and `mark_undone`.

These may be intentional separate representations. The parser functions should be checked to confirm that they return the expected internal values. Help output should also be checked against the accepted command names.

### Test status

The test suite has not been executed as part of this documentation update. Therefore, no claim is made here that tests pass or fail.

To establish the current test status, run the project's test suite in its intended Python environment and record the actual output.

### Runtime status

Source inspection alone does not establish whether the application starts successfully or whether every command works correctly. Any runtime issue should be documented only after reproducing it and recording the relevant command, expected result, and actual result.

## 16. Summary

The current Yugma application starts through `main.py`, which initializes logging and starts the core manager. The core manager starts the CLI loop. The loop receives commands, the parser interprets them, the action manager routes them to action modules, and the renderer displays results. The storage layer is called to load and save application data.
