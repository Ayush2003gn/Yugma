# User Interface Layer — `core/ui`

## 1. Purpose

The UI layer is the boundary through which a person interacts with Yugma. It accepts user input, turns that input into structured commands, and coordinates with the action layer to execute requests. It also hands operation results to a renderer for terminal presentation.

The current implementation contains a command-line interface in `cli/`. The UI layer is kept separate from task-management rules so that input and presentation concerns do not need to live inside the models.

## 2. Place in the application

```mermaid
flowchart TD
    U[User] --> UI[User interface]
    UI --> CLI[core/ui/cli]
    CLI --> P[Parser]
    P --> CR[CommandResult]
    CR --> A[Action layer]
    A --> M[Models]
    M --> OR[OperationResult]
    OR --> R[CLI renderer]
    R --> T[Terminal output]
```

The parser does not add, update, or remove tasks. It describes the requested operation using a `CommandResult`. The action layer performs the operation through the model. The renderer presents the resulting `OperationResult`.

## 3. Current structure

| Path | Responsibility |
|---|---|
| `cli/` | Runs the interactive terminal session. |
| `cli/loop.py` | Loads storage, reads commands, routes actions, renders results, and saves changes. |
| `cli/parser/` | Converts raw text into `CommandResult` objects. |

The renderer is implemented separately under `core/renderer/cli/`; it is not part of this UI directory.

## 4. Layer boundaries

### UI / CLI

- Reads terminal input.
- Decides when the application loop continues or exits.
- Calls the parser, action manager, and renderer.
- Initiates storage loading and saving through the action layer.

### Parser

- Splits and interprets command text.
- Extracts flags, identifiers, page names, and date arguments.
- Produces a `CommandResult` or a parser error result.
- Does not mutate task data or write storage.

### Action layer

- Dispatches a parsed command to the relevant action module.
- Applies application-level orchestration.
- Calls the model and returns an operation result.

### Models

- Own in-memory tasks and pages.
- Implement task creation, updates, deletion, status, priority, filtering, and serialization.

### Renderer

- Converts results and messages into terminal output.
- Does not decide how task data is stored or mutated.

## 5. End-to-end input lifecycle

1. The CLI loop displays a prompt.
2. The user enters a command.
3. The parser uses shell-like tokenisation and routes the command to a command-specific parser.
4. The command parser validates required arguments and builds a `CommandResult`.
5. The CLI loop passes the result to the action manager.
6. The action layer invokes the relevant model operation.
7. The renderer displays the action result.
8. The CLI loop asks the action layer to persist pending changes.

Pseudocode:

```text
load application data
while application is running:
    read terminal input
    if input is blank:
        continue

    command_result = parse input
    if command_result represents exit:
        save pending changes
        stop loop

    operation_result = execute command_result
    render operation_result
    save pending changes
```

This is a conceptual summary of the current CLI loop. The detailed exception and return-value behaviour is documented in `cli/README.md`.

## 6. Imports and dependency direction

The UI code depends on lower-level application interfaces:

- `core.ui.cli.parser.cli_parser`: parser entry point.
- `core.action.action_manager`: command execution and storage entry points.
- `core.renderer.cli.renderer_cli`: terminal presentation.

The CLI loop imports these modules and coordinates them. It does not import individual task model classes to implement task behaviour. This keeps UI orchestration separate from business logic.

## 7. Adding another interface

A future graphical, web, or full-screen terminal interface could live beside `cli/` and reuse the same action/model layer. Such an interface would need its own input adapter and presentation code, but it should produce equivalent command data or call an appropriate application service.

This is an architectural extension point, not a claim that those interfaces currently exist.

## 8. Current limitations

- Only the CLI interface is present in this folder.
- The CLI loop catches `KeyboardInterrupt`, but does not catch `EOFError` from end-of-file input.
- Parser exceptions such as an unclosed quote from `shlex.split` are not caught by the loop's current exception handler.
- The parser's whitespace-only direct-call return shape is inconsistent with the normal `CommandResult` contract. The interactive loop avoids this path by skipping blank input before parsing.

## 9. Related documentation

- [CLI application](cli/README.md) — interactive loop and lifecycle.
- [CLI parser](cli/parser/README.md) — tokenisation, command routing, helpers, and flags.
- [Action layer](../action/README.md) — execution of parsed commands.
- [Contracts](../contracts/README.md) — `CommandResult` and `OperationResult`.
- [Renderer](../renderer/README.md) — terminal output responsibilities.
