# Core Package — `core`

## 1. Purpose

The `core` package contains the main application implementation of Yugma. It connects user interaction, command parsing, action dispatch, task/page models, contracts, storage, rendering, and supporting services.

The package is not a single business-logic module. It is a collection of cooperating packages with different responsibilities.

## 2. Position in the Application

```mermaid
flowchart TD
    USER[User] --> UI[core/ui]
    UI --> PARSER[CLI parser]
    PARSER --> CONTRACT[CommandResult]
    CONTRACT --> ACTION[core/action]
    ACTION --> MODEL[core/models]
    MODEL --> RESULT[OperationResult]
    RESULT --> RENDER[core/renderer]
    RENDER --> USER
    ACTION --> STORAGE[core/storage through storage action]
    STORAGE --> FILES[(JSON files)]
    MAIN[main.py] --> MANAGER[core/manager.py]
    MANAGER --> UI
    MAIN --> SERVICES[core/services]
```

The CLI loop coordinates the interaction path. The action layer invokes model behavior and storage integration. The renderer displays operation results.

## 3. Package Structure

```text
core/
├── __init__.py
├── manager.py
├── action/
│   ├── README.md
│   └── ...
├── contracts/
│   ├── README.md
│   └── ...
├── models/
│   ├── README.md
│   └── ...
├── renderer/
│   ├── README.md
│   └── cli/
├── services/
│   ├── README.md
│   └── logger.py
├── storage/
│   ├── README.md
│   ├── manager.py
│   ├── path_manager.py
│   └── json_storage.py
└── ui/
    ├── README.md
    └── cli/
```

The tree is a package-level view. Consult the individual package README files for complete file-by-file inventories.

| Package/file | Main responsibility |
|---|---|
| `manager.py` | Starts the CLI loop. |
| `action/` | Dispatches parsed commands and coordinates application operations. |
| `contracts/` | Defines structured objects exchanged between layers. |
| `models/` | Owns in-memory task and page state and model behavior. |
| `renderer/` | Converts results into user-facing terminal output. |
| `services/` | Provides supporting services such as logging. |
| `storage/` | Implements JSON-backed persistence and path management. |
| `ui/` | Receives terminal input and parses user commands. |

## 4. Application Startup: `core/manager.py`

### Imports

| Import | Purpose |
|---|---|
| `logging` | Creates a module-specific logger. |
| `core.ui.cli.loop as cli_loop` | Provides the interactive CLI loop. |

### `start()`

The current `start()` function logs application startup and invokes `cli_loop.start_up_loop()`.

It does not create the model or storage-action objects itself. Those objects are created at module import time in `core/action/action_manager.py`.

### Pseudocode

```text
function start:
    log "Starting Yugma application"
    call cli_loop.start_up_loop()
```

## 5. Main Package Responsibilities

### 5.1 UI — `core/ui/`

The UI package is the user-interaction boundary.

- Receives terminal input.
- Controls the interactive loop.
- Calls the parser.
- Passes parsed commands to the action manager.
- Invokes the renderer.
- Requests storage loading and saving through action-layer functions.

The current UI implementation is a CLI. See [UI documentation](ui/README.md).

### 5.2 Parser — `core/ui/cli/parser/`

The parser converts raw text into a structured `CommandResult`.

- Uses `shlex.split()` for shell-like tokenization.
- Selects command-specific parser functions.
- Extracts task identifiers, text, page names, flags, and date filters.
- Performs parser-level validation.

It does not execute task operations or write storage files.

See [CLI parser documentation](ui/cli/parser/README.md).

### 5.3 Action layer — `core/action/`

The action layer receives parsed command information and selects the relevant operation module.

The action manager is the central dispatch point. It passes the shared `TaskPage` object into action functions. It also exposes `import_storage()` and `export_storage()` functions that delegate to a module-level storage-action object.

Action modules translate command-level intent into calls on the model layer and return `OperationResult` objects.

See [Action documentation](action/README.md).

### 5.4 Models — `core/models/`

The model layer owns application state and task/page behavior.

The central `TaskPage` object maintains a collection of page-level `TaskList` objects, a default page reference, and a list of changed-page records. Individual `TaskList` objects represent task collections for pages.

The model layer does not read terminal input or print Rich output.

See [Models documentation](models/README.md).

### 5.5 Contracts — `core/contracts/`

Contracts define structured data passed between layers.

The most important integration distinction is:

- `CommandResult` describes the parsed request.
- `OperationResult` describes the result of executing an operation.

Related contracts include `ErrorData`, `FlagsData`, and `DateData`, plus validation-result types used by parser helpers.

See [Contracts documentation](contracts/README.md).

### 5.6 Storage — `core/storage/`

The storage package provides file-oriented persistence operations.

- The path manager selects the application data directory and builds file paths.
- The JSON storage module reads and writes JSON.
- The storage manager coordinates page-file and manifest operations.

The storage package does not parse CLI commands or render output.

See [Storage documentation](storage/README.md).

### 5.7 Renderer — `core/renderer/`

The renderer is the presentation boundary. The current implementation uses the Rich library to display messages, task lists, analysis output, errors, help, and exit text.

It consumes operation results; it does not perform task operations or persist model state.

See [Renderer documentation](renderer/README.md).

### 5.8 Services — `core/services/`

The services package currently includes the logging setup. `main.py` initializes it before the core manager starts.

The logger creates a platform-specific application directory and places date-named log files under `debug/`.

See [Services documentation](services/README.md).

## 6. How the Packages Work Together

### 6.1 Normal command flow

```mermaid
flowchart TD
    A[User enters command] --> B[CLI loop]
    B --> C[CLI parser]
    C --> D[CommandResult]
    D --> E[Action manager]
    E --> F[Selected action module]
    F --> G[TaskPage]
    G --> H[TaskList]
    H --> I[OperationResult]
    I --> J[CLI renderer]
    J --> K[Terminal output]
    B --> L[Export storage]
    L --> M[Storage action]
    M --> N[Storage manager]
    N --> O[JSON and path helpers]
    O --> P[(Data files)]
```

### 6.2 Step-by-step explanation

1. The CLI loop reads the user's text.
2. The parser tokenizes the text and selects a command parser.
3. The command parser builds a `CommandResult`.
4. The action manager reads the internal command field and selects an action module.
5. The action module invokes the appropriate method on the shared `TaskPage`.
6. `TaskPage` selects the target page and delegates task behavior to its `TaskList`.
7. The model returns an `OperationResult`.
8. The CLI loop passes the result to the renderer.
9. The CLI loop asks the action manager to export pending changes.
10. The storage action examines `changed_pages` and asks the storage manager to create, delete, or save page files.
11. The storage action prepares and saves the manifest page list.

The normal loop renders before it exports storage. A storage failure is therefore reported after the operation's presentation step.

## 7. Action Manager and Shared Object Lifecycle

### 7.1 `TaskPage` construction

In `core/action/action_manager.py`, the module creates:

```python
task_app = TaskPage()
```

This happens when the module is imported, not inside `manager.start()` or once per command.

### 7.2 Storage-action construction

The same module creates:

```python
storageaction = storage_action.storage_action(task_app)
```

The storage-action instance retains the same `TaskPage` reference used by command actions.

### 7.3 Integration diagram

```mermaid
flowchart TD
    A[Import action_manager] --> B[Create TaskPage]
    B --> C[Create storage_action with TaskPage]
    C --> D[Action functions reuse TaskPage]
    C --> E[load_storage / save_storage reuse storage_action]
    D --> F[Mutate page/task state]
    F --> G[Update changed_pages]
    E --> H[Persist the same model state]
```

### 7.4 Consequences

- One in-memory `TaskPage` object is reused during the process.
- Action functions and storage action operate on the same object.
- The `changed_pages` list is the storage action's record of pending page-level persistence work.
- Importing the action manager has object-construction side effects.

## 8. Contracts as Integration Boundaries

```mermaid
flowchart LR
    INPUT[Raw text] --> PARSER[Parser]
    PARSER --> COMMAND[CommandResult]
    COMMAND --> ACTION[Action layer]
    ACTION --> MODEL[Model]
    MODEL --> RESULT[OperationResult]
    RESULT --> RENDER[Renderer]
    RESULT --> LOOP[CLI loop / save handling]
```

| Contract | Producer/usage role | Consumer |
|---|---|---|
| `CommandResult` | Produced by parser functions. | CLI loop and action manager. |
| `OperationResult` | Produced by model, action, and storage operations. | Action modules, CLI loop, renderer, and storage integration. |
| `ErrorData` | Carries structured error state/message/code. | Contracts and callers that report failures. |
| `FlagsData` | Carries parsed option values. | Action/model operations. |
| `DateData` | Carries parsed date filter values. | Display action/model operations. |

`CommandResult` and `OperationResult` are not interchangeable. The former is an input description; the latter is an execution outcome.

## 9. Storage Integration

The action manager exposes two functions to the CLI loop:

```python
def import_storage():
    return storageaction.load_storage()

def export_storage():
    return storageaction.save_storage()
```

The storage action is initialized with the shared `TaskPage`.

### Import

- Storage manager loads page-file data.
- Storage action reads page names from the manifest.
- It checks that each manifest page is present in the loaded page data.
- It imports page task records into the shared model.

### Export

- Storage action iterates over `TaskPage.changed_pages`.
- `add` creates a page file.
- `remove` deletes a page file.
- `modify` serializes and saves that page's task records.
- It creates a manifest page-name list from the model's current pages.

The current storage action does not check the manifest-load result before accessing its data, does not check each model import result, and does not check the manifest-save result before returning success. These are implementation limitations, not documentation assumptions.

## 10. Dependency Direction

```mermaid
flowchart TD
    ENTRY[main.py] --> CORE[core/manager.py]
    CORE --> UI[core/ui/cli]
    UI --> PARSER[parser]
    UI --> ACTION[core/action]
    UI --> RENDER[core/renderer/cli]
    ACTION --> CONTRACTS[core/contracts]
    ACTION --> MODELS[core/models]
    ACTION --> STORAGE[core/storage]
    STORAGE --> CONTRACTS
    MODELS --> CONTRACTS
    ENTRY --> SERVICES[core/services]
```

This is a simplified dependency view. Individual modules may have additional imports, and direct Python imports mean the packages are not isolated services.

## 11. Current Implementation Boundaries and Limitations

The following are source-inspection observations. No Python source is changed by this documentation.

1. **Import-time shared state:** `TaskPage` and the storage-action object are instantiated at module import time in the action manager.
2. **Shared help/exit result helper:** the action manager routes both `help` and `exit` through `display_action.cmd_exit()`, which is defined in `core/action/display_action.py`. It returns a successful result whose message is `"exit"`. For the help command, the renderer selects the help screen using the parser's action value `"help"`. The helper name/message are therefore confusing, but the function is not missing.
3. **Parser empty input:** direct whitespace-only parser calls return `(None, [])`, unlike the normal `CommandResult` path. The interactive loop skips blank input first.
4. **Manifest load handling:** the storage action reads the manifest result's `.data["pages"]` without checking `.success`.
5. **Page import handling:** individual `import_category_data()` results are logged but not checked for failure.
6. **Manifest save handling:** the result of `manifest_files_save_data()` is not checked before the storage action returns success.
7. **Change tracking:** `changed_pages` is cleared before the manifest-save result is known.
8. **Page-file initialization:** the generic path-manager file initializer creates `{"pages": []}`, while task import expects task-record entries.
9. **Log directory:** the logger creates `debug/`, not `logs/`.
10. **Rendering and persistence order:** the CLI loop renders the action result before requesting storage export.
11. **Analysis integration:** the display action passes a page-name argument to `TaskPage.display_analysis()`, although that method takes no arguments; additionally, the model returns completion-bar `OperationResult` objects while the renderer expects dictionaries with a `data` key. See the [CLI renderer integration issues](renderer/cli/README.md#9-current-integration-issues).
12. **Test status:** tests have not been executed as part of this documentation drafting. No pass/fail claim is made.

## 12. Related Documentation

| Documentation | Description |
|---|---|
| [Project README](../README.md) | Project overview, installation, command reference, and data locations. |
| [Architecture](../docs/architecture.md) | Full startup, command, contract, state, and persistence lifecycle. |
| [Action](action/README.md) | Command dispatch and action modules. |
| [Contracts](contracts/README.md) | Data structures exchanged between layers. |
| [Models](models/README.md) | Task and page models. |
| [Storage](storage/README.md) | JSON persistence and path handling. |
| [UI](ui/README.md) | User interaction package. |
| [CLI loop](ui/cli/README.md) | Interactive orchestration. |
| [CLI parser](ui/cli/parser/README.md) | Command tokenization and validation. |
| [Renderer](renderer/README.md) | Presentation package. |
| [CLI renderer](renderer/cli/README.md) | Rich terminal output. |
| [Services](services/README.md) | Logging service. |

## 13. Summary

The `core` package connects the CLI, parser, action modules, models, contracts, storage, renderer, and services. The core manager starts the CLI loop; the loop coordinates the request/response lifecycle; and the action manager provides command dispatch plus shared model/storage objects. Contracts distinguish parsed requests from operation outcomes, while the storage action translates model change records into JSON persistence operations.

This document describes the current implementation and its verified boundaries. It does not claim that documented limitations have been fixed or that tests have passed.
