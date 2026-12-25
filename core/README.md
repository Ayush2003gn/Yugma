# Core Package

The `core` package contains the main application logic of Yugma. It connects the command-line interface, command processing, task models, storage, rendering, and supporting services.

The application entry point is `main.py`. It imports `core.manager` and calls `manager.start()`, which starts the command-line input loop.

## 1. Purpose

The package separates the application into modules with distinct responsibilities:

- **UI:** receives commands from the user.
- **Parser:** interprets the entered command.
- **Action layer:** performs the requested operation.
- **Models:** represent task and page data.
- **Storage:** loads and saves application data.
- **Renderer:** displays messages and results in the terminal.
- **Services:** provide supporting functionality such as logging.

## 2. Package Structure

| Folder or file | Responsibility |
|---|---|
| `manager.py` | Provides the core startup function. |
| `ui/` | Handles user interaction. |
| `action/` | Routes commands and performs application operations. |
| `models/` | Defines task and page data structures. |
| `storage/` | Handles persistent application data. |
| `renderer/` | Displays output in the terminal. |
| `contracts/` | Defines structured data exchanged between modules. |
| `services/` | Provides supporting services such as logging. |

## 3. Application Startup

The startup sequence in the current source is:

1. `main.py` imports the logging service and core manager.
2. The logging service is initialized.
3. The main block calls `manager.start()`.
4. `core/manager.py` calls `cli_loop.start_up_loop()`.
5. The CLI loop loads stored data and displays the welcome message.

## 4. Command Processing

A normal command follows this sequence:

1. The CLI loop receives text using `input()`.
2. The parser uses `shlex.split()` to separate the command and its arguments.
3. The parser identifies the command and calls the matching parser function.
4. The action manager receives the parsed result.
5. The matching action module performs the requested operation.
6. The renderer displays the result.
7. The CLI loop requests a storage save.

## 5. State Management

The current implementation creates a `TaskPage` instance named `task_app` in `core/action/action_manager.py`.

Action functions receive this object and use it as the shared application state.

The action manager also creates a storage-action object named `storageaction`, which is used by `import_storage()` and `export_storage()`.

This makes the action manager a connection point between command execution, application state, and storage.

## 6. Data Exchange

The project uses structured objects to pass information between parts of the application.

The current architecture uses:

- `CommandResult`: carries information about a parsed command.
- `OperationResult`: carries information about the result of an operation.

These structures keep command interpretation separate from the operation that executes it.

## 7. Current Design

The current source is organized into separate packages for input, command parsing, operations, models, storage, rendering, and services. These modules are connected through Python imports and function calls.

The separation makes each package easier to inspect, but it does not mean that every layer is completely independent. For example, the action manager imports the model and action modules directly and creates shared objects at module import time.

## 8. Important Implementation Detail

The `TaskPage` instance is created when `action_manager.py` is imported, rather than inside the startup loop. Action functions that receive this object use the same instance during the running Python process.

The storage-action object is also created at module import time and is initialized with that `TaskPage` instance.

## 9. Current Issues and Verification Notes

- The CLI parser recognizes the user-facing command strings `mark-done` and `mark-undone`. The action manager checks the internal command values `mark_done` and `mark_undone`. The parser functions should be checked to confirm that they return these expected internal values.
- Help text should be checked against the command names actually accepted by the parser.
- The test suite has not been executed as part of this documentation update. This README does not claim that tests pass or fail.
- Source inspection alone does not establish whether every command works at runtime. Record a runtime issue only after reproducing it and noting the expected and actual results.

## 10. Related Documentation

- `../docs/architecture.md` — current architecture and module relationships.
- `action/README.md` — command routing and action operations.
- `models/README.md` — task and page models.
- `storage/README.md` — data persistence.
- `ui/README.md` — user interaction.

This README describes the current implementation only. It does not document proposed or future features as if they were already implemented.
