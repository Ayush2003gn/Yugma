# Renderer Layer

The `core/renderer` package contains output/presentation code. Its responsibility is to turn results produced by the application logic into output for a user. It is kept separate from the action and model layers so that command processing and result presentation are not the same responsibility.

The current implementation contains a CLI renderer.

## 1. Responsibilities and boundaries

The renderer is responsible for:

- Presenting successful action messages.
- Displaying task-list output and analysis output.
- Displaying errors.
- Showing the CLI welcome, help, and exit messages.
- Using Rich components to format terminal output.

The renderer does not parse raw user commands, decide how task operations modify the model, or persist task data. Those responsibilities belong to the UI/parser, action/model, and storage layers respectively.

## 2. Package structure

```text
core/renderer/
├── __init__.py
├── README.md
└── cli/
    ├── __init__.py
    ├── README.md
    └── renderer_cli.py
```

| Path | Responsibility |
|---|---|
| `__init__.py` | Package marker. |
| `cli/` | Terminal-specific rendering implementation. |
| `cli/renderer_cli.py` | Selects and prints the appropriate terminal presentation for an action result. |
| `cli/README.md` | Detailed documentation for the CLI renderer. |

## 3. Position in the application

The CLI loop receives a command, passes it through parsing and action handling, and then gives the action name and returned result to `decision_renderer()`. The renderer chooses which display function to call.

```mermaid
flowchart LR
    A[User command] --> B[CLI loop]
    B --> C[Parser]
    C --> D[Action manager]
    D --> E[Action and model]
    E --> F[OperationResult]
    F --> G[CLI renderer]
    G --> H[Terminal output]
```

The renderer consumes the result; it does not repeat the action or independently retrieve task data.

## 4. Renderer input contract

The main routing function receives two arguments:

| Argument | Role |
|---|---|
| `action` | Action name used to select the presentation path. |
| `result` | An operation-result object whose fields are read by the renderer. |

The current implementation reads `result.success`, `result.data`, `result.message`, and `result.error.error_boolean` / `result.error.error_message`. The selected display function then expects a particular shape for `result.data`.

This means the action/model layer and renderer must agree on result shapes. A successful result alone does not guarantee that its data matches the renderer's expectations.

## 5. Result-routing overview

```mermaid
flowchart TD
    A([decision_renderer action, result]) --> B{result.success is True?}
    B -- Yes --> C{Does action contain display?}
    C -- Yes --> D{Does action contain analysis?}
    D -- Yes --> E[display_analysis result.data]
    D -- No --> F[display_task_list result.data]
    C -- No --> G{Does action contain help?}
    G -- Yes --> H[display_help]
    G -- No --> I[display_message result.message]
    B -- No --> J[Skip success presentation]
    E --> K[Inspect result.error]
    F --> K
    H --> K
    I --> K
    J --> K
    K --> L{error_boolean is True?}
    L -- Yes --> M[Log and display error]
    L -- No --> N[Log result message]
```

The error check is a separate step after the success branch. It is not an `else` paired with the initial success check.

## 6. Separation of responsibilities

| Layer | Responsibility |
|---|---|
| `core/ui/cli` | Reads terminal input and coordinates the CLI loop. |
| `core/ui/cli/parser` | Interprets the command and its arguments. |
| `core/action` | Routes the requested operation and coordinates application behavior. |
| `core/models` | Holds page/task state and performs model operations. |
| `core/storage` | Loads and saves page data. |
| `core/renderer/cli` | Presents the result in the terminal. |

This separation makes the renderer a presentation boundary: it should display the result it receives rather than own the business rules that produced it.

## 7. Renderer responsibility in pseudocode

```text
function render_action_result(action_name, operation_result):
    receive the result produced by the action layer

    if operation_result represents success:
        choose the matching CLI display function
        pass the relevant message or data to that function

    inspect the result's error information
    if an error is present:
        log and display the error
    otherwise:
        log the result message
```

This is a responsibility-level summary of the package boundary. The exact branch conditions and data accesses are documented in [CLI Renderer](cli/README.md).

## 8. Current implementation scope and limitations

Only the CLI renderer is present in this package structure. There is no web or desktop GUI renderer in the inspected package. The current implementation also relies on the action result and its data matching the shapes expected by the CLI renderer; the concrete analysis-data and error-field issues are documented in [CLI Renderer](cli/README.md).

For function-level behavior, Rich imports, data expectations, and known renderer/model inconsistencies, see [CLI Renderer](cli/README.md).

## 8. Related modules

- `core/ui/cli/loop.py` — invokes the renderer after action processing.
- `core/action/` — produces operation results for presentation.
- `core/contracts/operation_result.py` — defines the result contract.
- `core/renderer/cli/renderer_cli.py` — implements the current terminal renderer.
