# Yugma — Current Application Architecture

## 1. Purpose and Scope

This document explains how the current Yugma application is connected across its entry point, core manager, CLI loop, parser, action layer, models, contracts, renderer, storage, and logging service.

It documents the source currently present in the repository. It does not describe a proposed architecture, imply that source defects have been fixed, or claim that tests have passed.

## 2. Architectural Overview

Yugma is organized as a layered command-line application. The layers have distinct responsibilities, but they are connected through direct Python imports and function/method calls.

| Layer | Main responsibility |
|---|---|
| Entry point | Initializes logging and invokes the core manager. |
| Core manager | Starts the CLI loop. |
| CLI loop | Coordinates input, parsing, action dispatch, rendering, and persistence requests. |
| Parser | Converts terminal text into a structured `CommandResult`. |
| Action manager/actions | Dispatches the command and coordinates model operations. |
| Models | Hold in-memory page/task state and implement task behavior. |
| Contracts | Define structured data exchanged across boundaries. |
| Renderer | Converts operation results into terminal output. |
| Storage action/manager | Imports and exports model data to JSON files. |
| Services | Supplies cross-cutting facilities such as logging. |

## 3. High-Level Component Diagram

```mermaid
flowchart TD
    MAIN[main.py] --> LOG[Logging service]
    MAIN --> CORE[core/manager.py]
    CORE --> LOOP[CLI loop]
    LOOP --> PARSER[CLI parser]
    PARSER --> CMD[CommandResult]
    CMD --> AM[Action manager]
    AM --> ACT[Action modules]
    ACT --> MODEL[TaskPage / TaskList]
    MODEL --> OP[OperationResult]
    OP --> RENDER[CLI renderer]
    RENDER --> USER[Terminal user]
    LOOP --> AM
    AM --> SA[Storage action]
    SA --> SM[Storage manager]
    SM --> PATH[Path manager]
    SM --> JSON[JSON storage]
    PATH --> FILES[(Application data files)]
    JSON --> FILES
```

The diagram shows the main integration path. It omits some direct imports within individual action modules and model modules.

## 4. Application Entry Point: `main.py`

### 4.1 Imports

The current entry point imports:

| Import | Purpose |
|---|---|
| `logging` | Provides the standard logging API used by the entry point. |
| `core.services.logger` | Provides `start_up()` to configure file logging. |
| `core.manager as manager` | Provides the application startup function. |

### 4.2 Startup behavior

The logging service is initialized at module level:

```python
core.services.logger.start_up()
```

The `if __name__ == "__main__":` block then:

1. Logs that the application is starting.
2. Calls `manager.start()`.
3. Logs that the application has terminated after the manager returns.

Logging initialization therefore occurs before `manager.start()` is invoked when `main.py` is executed directly.

### 4.3 Entry-point pseudocode

```text
import logging
import logging service
import core manager

initialize logging

if this module is the program entry point:
    log startup
    call core manager start
    log termination
```

Importing `main.py` also executes the module-level logging initialization; only the manager call is guarded by the main check.

## 5. Core Manager: `core/manager.py`

The core manager is a small startup boundary rather than a full application coordinator.

### Imports

| Import | Purpose |
|---|---|
| `logging` | Creates a module logger. |
| `core.ui.cli.loop as cli_loop` | Provides the interactive application loop. |

### `start()`

The function logs that Yugma is starting and calls:

```python
cli_loop.start_up_loop()
```

It does not independently load storage, parse commands, create models, or render output. Those tasks occur in the CLI/action packages.

### Pseudocode

```text
function start:
    log application start
    start the CLI interaction loop
```

## 6. Complete Startup and Shutdown Lifecycle

### 6.1 Startup sequence

```mermaid
sequenceDiagram
    participant Runtime
    participant Main as main.py
    participant Logger as logger.start_up
    participant Manager as core.manager
    participant Loop as CLI loop
    participant Action as action_manager
    participant Storage as storage_action
    participant Renderer

    Runtime->>Main: Execute main.py
    Main->>Logger: start_up()
    Logger-->>Main: Logging configured
    Main->>Manager: start()
    Manager->>Loop: start_up_loop()
    Loop->>Action: import_storage()
    Action->>Storage: load_storage()
    Storage-->>Action: OperationResult
    Action-->>Loop: OperationResult
    Loop->>Renderer: welcome_message()
    opt Storage load failed
        Loop->>Renderer: display_error()
    end
    Loop->>Loop: Begin input loop
```

The source calls `import_storage()` before displaying the welcome message. A failed load is displayed, but the current loop does not immediately terminate.

### 6.2 Shutdown paths

The CLI loop has two explicit shutdown paths:

- Parsed exit command: sets `running = False`, calls `export_storage()`, displays the exit message, checks the save result, and continues to the loop condition.
- `KeyboardInterrupt`: logs the interruption, displays the exit message, attempts storage export, displays a save error if necessary, and breaks out of the loop.

The main entry point logs application termination after `manager.start()` returns.

### Shutdown pseudocode

```text
if parsed command is exit:
    set running to false
    export pending model changes
    display exit message
    display save error if export failed
    continue loop so its condition can terminate

if KeyboardInterrupt occurs:
    log interruption
    display exit message
    export pending model changes
    display save error if export failed
    break loop
```

The loop catches `KeyboardInterrupt`; it does not currently provide a general exception handler for every possible parser, input, rendering, or storage exception.

## 7. CLI Loop and Cross-Layer Orchestration

**Source:** `core/ui/cli/loop.py`

The CLI loop imports three main boundaries:

| Import | Role in the loop |
|---|---|
| `core.action.action_manager as action` | Loads/saves storage, builds the prompt, and dispatches parsed commands. |
| `core.ui.cli.parser.cli_parser as cli_token` | Converts terminal text into parser output. |
| `core.renderer.cli.renderer_cli as renderer` | Displays welcome, errors, operation output, and exit text. |

### 7.1 Normal command sequence

```mermaid
sequenceDiagram
    participant User
    participant Loop as CLI loop
    participant Parser
    participant Action as Action manager
    participant Model as TaskPage / TaskList
    participant Renderer
    participant Storage as Storage action

    User->>Loop: Enter command text
    Loop->>Parser: parse_command(text)
    Parser-->>Loop: CommandResult
    Loop->>Action: action_manager(CommandResult)
    Action->>Model: Invoke selected model operation
    Model-->>Action: OperationResult
    Action-->>Loop: OperationResult
    Loop->>Renderer: decision_renderer(action, result)
    Renderer-->>User: Formatted output
    Loop->>Action: export_storage()
    Action->>Storage: save_storage()
    Storage-->>Action: Save OperationResult
    Action-->>Loop: Save result
    opt Save failed
        Loop->>Renderer: display_error()
    end
```

### 7.2 Actual ordering

For an ordinary valid command, the loop performs these operations in this order:

1. Reads input using `input()`, with a prompt from `action.command_paths()`.
2. Skips input if `command_input.strip()` is empty.
3. Calls `cli_token.parse_command(command_input)`.
4. Handles a `None` parser result.
5. Handles a result whose `command` equals `"Invalid"`.
6. Handles the exit command specially.
7. Calls `action.action_manager(parsed_result)`.
8. Calls `renderer.decision_renderer(parsed_result.action, action_result)`.
9. Calls `action.export_storage()`.
10. Displays a storage error if export reports failure.

**Rendering occurs before storage export** for the normal command path. The operation result shown to the user is therefore rendered before the loop checks the subsequent save result.

### 7.3 Normal-command pseudocode

```text
function start_up_loop:
    storage_result = import_storage()
    running = true
    display welcome

    if storage_result failed:
        display storage error

    while running:
        try:
            prompt = command_paths()
            input_text = read input using prompt

            if input_text is blank after trimming:
                continue

            parsed = parse_command(input_text)

            if parsed is None:
                display parse error
                continue

            if parsed.command is Invalid:
                display parser error
                continue

            if parsed.command is exit and parsed.action is exit:
                running = false
                save storage
                display exit message
                display save error if needed
                continue

            operation_result = dispatch parsed command
            render parsed.action and operation_result
            save storage
            display save error if needed

        on KeyboardInterrupt:
            display exit message
            save storage
            display save error if needed
            break
```

## 8. Parser-to-Action Contract

The parser and action manager perform different jobs.

### 8.1 Parser responsibility

`parse_command()` in `core/ui/cli/parser/cli_parser.py`:

1. Strips the input.
2. Uses `shlex.split()` to tokenize quoted command text.
3. Returns `(None, [])` if the token list is empty.
4. Lowercases the first token.
5. Passes the command and remaining tokens to `command_handler()`.

`command_handler()` selects a command-specific parser. The parser modules produce `CommandResult` objects for normal command paths.

### 8.2 Action manager responsibility

`core/action/action_manager.py` reads `token_return.command` and dispatches to the matching action module. The action manager does not re-tokenize the original user text.

Examples of current dispatch targets include:

| Internal command value | Action call |
|---|---|
| `page` | `page_action.page_action(...)` |
| `add` | `add_action.add_action(...)` |
| `update` | `update_action.update_action(...)` |
| `remove` | `remove_action.remove_action(...)` |
| `priority` | `priority_action.priority_action(...)` |
| `mark_done` | `mark_done_action.mark_done_action(...)` |
| `mark_undone` | `mark_undone_action.mark_undone_action(...)` |
| `display` | `display_action.display_action(...)` |
| `exit` | `display_action.cmd_exit()` |

The typed command token and `CommandResult.command` are not necessarily identical. For example, the parser accepts `mark-done` and `mark-undone`; the command-specific parser is responsible for returning the internal values expected by the action manager.

### 8.3 Parser-to-action pseudocode

```text
function parse_command(text):
    tokens = shlex_split(trim(text))
    if tokens are empty:
        return empty-input result currently used by parser
    typed_command = lowercase(tokens[0])
    arguments = tokens after first token
    return command_handler(typed_command, arguments)

function action_manager(command_result):
    inspect command_result.command
    select corresponding action module
    pass command_result and shared TaskPage instance
    return action's OperationResult
```

## 9. Shared Application State and Object Lifecycle

### 9.1 `TaskPage` instance

The action manager contains:

```python
task_app = TaskPage()
```

This statement executes when `core.action.action_manager` is imported. The object is not created inside `start_up_loop()` or separately for each command.

The action manager passes this same `task_app` instance to action functions. The object owns the in-memory page collection, default page reference, and changed-page records.

### 9.2 Storage-action instance

The action manager also creates:

```python
storageaction = storage_action.storage_action(task_app)
```

This is also executed at module import time. The storage-action object retains a reference to the same `TaskPage` instance.

The module-level functions:

- `import_storage()` call `storageaction.load_storage()`.
- `export_storage()` call `storageaction.save_storage()`.

### 9.3 Lifecycle diagram

```mermaid
flowchart TD
    A[Import action_manager.py] --> B[Create TaskPage instance]
    B --> C[Create storage_action with task_app]
    C --> D[CLI loop calls import_storage]
    D --> E[Load JSON into existing TaskPage]
    E --> F[Process commands using same TaskPage]
    F --> G[Track changed_pages]
    G --> H[CLI loop calls export_storage]
    H --> I[Storage action reads same TaskPage]
    I --> J[Persist changed pages]
```

### 9.4 Lifecycle implications

- The model state is shared across command dispatches within the same Python process.
- Storage action and command actions refer to the same model instance.
- Importing the action manager creates these objects as an import-time side effect.
- Re-importing a module normally uses Python's module cache; it does not create a fresh instance on every import statement.
- A new process creates a new in-memory `TaskPage` instance and reloads persisted data through the startup storage flow.

## 10. Contracts and Data Flow

The application uses separate contracts for parsed input and executed operations.

### 10.1 `CommandResult`

**Source:** `core/contracts/command_result.py`

`CommandResult` is a dataclass representing the parsed command. Its fields include:

| Field | Role |
|---|---|
| `command` | Internal command identifier used by the action manager. |
| `action` | Action identifier used by the loop/renderer path. |
| `page_name` | Optional page/category context. |
| `task_iid` | Optional internal task identifier. |
| `task_uid` | Optional user-facing task identifier. |
| `task_name` | Optional task text. |
| `date` | `DateData` object, created with an empty/default date value. |
| `flags` | `FlagsData` object, created with default flag values. |
| `error` | `ErrorData` object, defaulting to no error. |

The parser creates this object to describe what the user requested. It is not the result of performing the task operation.

### 10.2 `OperationResult`

**Source:** `core/contracts/operation_result.py`

`OperationResult` is a dataclass used to report the result of an operation.

| Field | Role |
|---|---|
| `success` | Indicates whether the operation reports success. |
| `message` | Optional human-readable result message. |
| `data` | Optional operation output; typed as `Any`. |
| `error` | Structured `ErrorData`, defaulting to no error. |

It can carry task/page data, display data, or an error description depending on the operation.

### 10.3 Contract flow

```mermaid
flowchart LR
    TEXT[Raw CLI text] --> PARSER[Parser]
    PARSER --> CMD[CommandResult]
    CMD --> ACTION[Action manager and action]
    ACTION --> MODEL[Model operation]
    MODEL --> OP[OperationResult]
    OP --> RENDER[Renderer]
    OP --> LOOP[CLI loop save decision]
```

### 10.4 Why the contracts are separate

`CommandResult` answers: **What operation did the user request, and with which arguments?**

`OperationResult` answers: **What happened when the application attempted that operation, and what data/message/error should be returned?**

Keeping these roles distinct prevents parsed arguments from being confused with execution output.

## 11. Model Integration

The action manager creates and shares one `TaskPage` instance. Action modules call methods on that object rather than independently owning the application task collection.

`TaskPage` maintains:

- `taskpage`: collection of page-level `TaskList` objects.
- `default`: selected default page reference.
- `changed_pages`: records of page additions, removals, and modifications.

For task operations, `TaskPage` selects a target page, calls the corresponding method on its `TaskList`, and records a modification when the operation succeeds and is not a display action.

For page operations, it creates or removes `TaskList` objects and records the page-level change.

See `core/models/README.md` for model-level details.

## 12. Storage Import and Export Lifecycle

### 12.1 Import at startup

The CLI loop calls `action.import_storage()`. The action manager delegates to its module-level storage-action instance.

The current `storage_action.load_storage()` behavior is:

1. Calls `StorageManager.load_page()` to load page files.
2. If the page load fails, returns that failure.
3. Loads the manifest and reads its `pages` list.
4. Checks that every manifest page name exists in the loaded page dictionary.
5. Iterates through the loaded page dictionary and calls `task_app.import_category_data(page, data)`.
6. Returns a successful `OperationResult` if the path reaches completion.

The current implementation does not check the manifest load result's `success` field before reading `.data["pages"]`. It also does not check each `import_category_data()` result before proceeding.

### 12.2 Export after commands

The CLI loop calls `action.export_storage()` after rendering a normal command result and on explicit exit or keyboard interruption.

The storage action iterates through `task_app.changed_pages`:

| `type_change` | Storage operation |
|---|---|
| `add` | `StorageManager.create_page(page)` |
| `remove` | `StorageManager.delete_page(page)` |
| `modify` | Serialize the page and call `StorageManager.save_page(page, data)` |

After processing the changes, it:

1. Builds a list of page category names from `task_app.taskpage`.
2. Clears `task_app.changed_pages`.
3. Calls `StorageManager.manifest_files_save_data(data_list)`.
4. Returns a successful `OperationResult`.

### 12.3 Storage lifecycle diagram

```mermaid
flowchart TD
    START[CLI startup] --> IMPORT[storage_action.load_storage]
    IMPORT --> LOAD[StorageManager.load_page]
    LOAD --> MANIFEST[Load manifest page list]
    MANIFEST --> CHECK{Manifest pages exist in loaded files?}
    CHECK -- No --> ERROR[Return page-not-found error]
    CHECK -- Yes --> MODEL[Import records into TaskPage]
    MODEL --> READY[CLI accepts commands]
    READY --> CHANGE[Model records changed_pages]
    CHANGE --> EXPORT[storage_action.save_storage]
    EXPORT --> KIND{Change type}
    KIND -->|add| CREATE[Create page file]
    KIND -->|remove| DELETE[Delete page file]
    KIND -->|modify| SAVE[Serialize and save page]
    CREATE --> MANIFEST_SAVE[Save manifest page list]
    DELETE --> MANIFEST_SAVE
    SAVE --> MANIFEST_SAVE
    MANIFEST_SAVE --> DONE[Return save result]
```

### 12.4 Storage pseudocode

```text
function load_storage:
    loaded_pages = storage_manager.load_page()
    if loaded_pages failed:
        return loaded_pages

    manifest_result = load manifest
    for each page name in manifest_result.data["pages"]:
        if page name is absent from loaded_pages.data:
            return page-not-found failure

    for each page name and page data in loaded_pages:
        import page data into shared TaskPage

    return success


function save_storage:
    for each change in TaskPage.changed_pages:
        if change is add:
            create page file
        else if change is remove:
            delete page file
        else if change is modify:
            serialize page and save file
        else:
            clear change list and return failure

        if storage operation failed:
            clear change list and return failure

    page_names = categories currently in TaskPage
    clear changed_pages
    save manifest page_names
    return success
```

The pseudocode reflects the broad source flow. In particular, the current export function does not check the returned result from `manifest_files_save_data()` before returning success.

## 13. Rendering Integration

The CLI loop passes the parsed action name and the returned `OperationResult` to `renderer.decision_renderer()`.

The renderer uses the action name and result fields to choose between message, task-list, analysis, help, and error presentation.

Rendering is performed before storage export in the normal command path. A save failure is therefore reported as a separate error after the operation output has already been rendered.

The renderer does not persist data and does not execute task operations.

## 14. Logging Integration

`main.py` calls `core.services.logger.start_up()` before starting the core manager.

The logging service:

1. Selects `%APPDATA%\\Yugma` on Windows or `~/.Yugma` elsewhere.
2. Creates a `debug` subdirectory.
3. Creates a log filename using the current date (`YYYY-MM-DD.log`).
4. Calls `logging.basicConfig()` with DEBUG level and a timestamp/level/logger/message format.

Other modules create named loggers using `logging.getLogger(__name__)`.

The current source therefore uses `debug/` for log files, not `logs/`.

## 15. Dependency Direction and Imports

### 15.1 Main startup chain

```text
main.py
├── core.services.logger
└── core.manager
    └── core.ui.cli.loop
        ├── core.action.action_manager
        │   ├── core.models.taskpage
        │   └── core.action.* modules
        ├── core.ui.cli.parser.cli_parser
        └── core.renderer.cli.renderer_cli
```

### 15.2 Action/storage/model relationship

```mermaid
flowchart LR
    LOOP[CLI loop] --> AM[Action manager]
    AM --> ACTIONS[Action modules]
    AM --> TP[TaskPage]
    AM --> SA[Storage action]
    ACTIONS --> TP
    SA --> TP
    SA --> SM[Storage manager]
    SM --> PM[Path manager]
    SM --> JS[JSON storage]
```

This is a responsibility-level dependency diagram, not a claim that every action module imports every listed component.

### 15.3 Import-time object creation

`task_app` and `storageaction` are created at module scope in `action_manager.py`. This means importing that module performs object construction. The module then exposes functions that reuse those objects.

## 16. Verified Cross-Layer Observations and Limitations

The following observations are based on source inspection. They are not presented as runtime test failures unless explicitly stated.

### 16.1 Help command dispatch

The parser's `help` branch returns a `CommandResult` with `command="help"` and `action="help"`. The action manager handles `help` by calling `display_action.cmd_exit()`. This function **is defined** in `core/action/display_action.py`; it returns a successful `OperationResult` with the message `"exit"` and a non-error `ErrorData` object. The renderer still receives the parser's action value `"help"`, so its routing selects `display_help()`. The helper's name and message are semantically confusing for the help path, but this is not a missing-function dispatch failure. The interactive loop handles a normal exit command separately before ordinary action dispatch.

### 16.2 Command token versus internal command

The parser accepts `mark-done` and `mark-undone` as user-entered tokens. The action manager checks internal values `mark_done` and `mark_undone`. The parser's command-specific functions must return those internal values for dispatch to reach the intended action functions. These are different naming layers and should not be conflated.

### 16.3 Parser empty-input return shape

`parse_command()` returns `(None, [])` when called directly with whitespace-only input. The normal CLI loop skips blank input before calling the parser, so this path is avoided during ordinary interactive use. A direct parser caller may nevertheless receive a tuple rather than a `CommandResult`.

### 16.4 Manifest load result is not checked

`storage_action.load_storage()` reads `StorageManager.manifest_files_load_data().data["pages"]` without first checking whether the manifest operation succeeded. A failed manifest read may therefore cause an attribute/key access failure rather than a returned storage error.

### 16.5 Model import result is not checked

The storage action calls `task_app.import_category_data()` for each loaded page and logs the returned value, but does not stop or return a failure if an import result reports failure.

### 16.6 Manifest save result is not checked

At the end of `save_storage()`, the action calls `manifest_files_save_data(data_list)` but does not inspect its returned `OperationResult`. The function then returns `success=True`. Consequently, the returned storage-action result does not necessarily reflect a manifest-save failure.

### 16.7 Changed-page records are cleared before manifest result is known

The storage action clears `task_app.changed_pages` before calling `manifest_files_save_data()`. Since the manifest result is not checked, a manifest-save failure can occur after the in-memory change list has been cleared.

### 16.8 Storage page-file shape

The path manager's generic `create_file()` initializer writes `{"pages": []}`. The model import path expects page data to be an iterable of task dictionaries containing keys such as `Task`, `iid`, `Date Created`, `Date Modified`, `Priority`, and `Done`. The generic initializer therefore does not match the task-page record collection shape when used to initialize a new page file.

### 16.9 Logging directory naming

The current logger implementation creates the `debug/` directory for date-named log files. The root README and this architecture document both describe that current path.

### 16.10 Help labels and parser command names

The CLI renderer's hard-coded help table has historically shown `done` and `undone`, while the parser accepts `mark-done` and `mark-undone`. The displayed help text should be aligned with the parser's actual accepted tokens in a separate source change; this documentation-only stage records the discrepancy.

### 16.11 Error/result shape assumptions in renderer

The renderer accesses nested error fields on the operation result and expects specific shapes for display data. The analysis path has two connected mismatches: `display_action` passes `page_name` to `TaskPage.display_analysis()` even though that method accepts no arguments, and the model returns a list of completion-bar `OperationResult` objects while the renderer expects dictionaries with a `data` key. These assumptions can prevent analysis output from reaching the terminal successfully. See [CLI renderer integration issues](../core/renderer/cli/README.md#9-current-integration-issues). This document does not claim those paths have been runtime-tested.

### 16.12 Test and runtime status

No tests have been run as part of this documentation review. Source inspection does not prove that all command paths work at runtime. No test pass/fail claim is made here.

## 17. Related Documentation

- [CLI command reference](commands.md) — complete user-facing command syntax, aliases, flags, examples, and verified command-layer limitations.

- [Project README](../README.md) — project entry point, installation, commands, and feature scope.
- [Core package](../core/README.md) — core package integration.
- [Action layer](../core/action/README.md) — command dispatch and operation coordination.
- [Contracts](../core/contracts/README.md) — command and operation result structures.
- [Models](../core/models/README.md) — task and page state.
- [Storage](../core/storage/README.md) — JSON files, paths, and persistence operations.
- [UI](../core/ui/README.md) — interface boundary.
- [CLI loop](../core/ui/cli/README.md) — interactive command lifecycle.
- [CLI parser](../core/ui/cli/parser/README.md) — tokenization and command parsing.
- [Renderer](../core/renderer/README.md) — output/presentation package.
- [CLI renderer](../core/renderer/cli/README.md) — terminal rendering implementation.

## 18. Summary

The current application starts in `main.py`, initializes logging, and calls `core.manager.start()`. The core manager starts the CLI loop. The loop loads storage, receives text, invokes the parser, passes the resulting command contract to the action manager, renders the operation result, and requests persistence. The action manager owns module-level shared references to a `TaskPage` instance and its storage-action object. The storage action coordinates model import/export with the JSON storage manager.

The architecture is modular, but several integration boundaries rely on unchecked result shapes and direct shared mutable state. Those details are documented as current implementation observations, not silently corrected in this documentation stage.
