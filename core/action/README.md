# Action Layer — `core/action`

## 1. Purpose

The action layer is the application-orchestration layer between parsed CLI input and the in-memory task model. It receives a `CommandResult`, selects the operation associated with its command, calls methods on a shared `TaskPage` instance, and returns an `OperationResult` (or, in a few paths, a result returned directly by the model).

It coordinates operations; it is not the place where task objects are stored or where command-line text is tokenised.

## 2. Position in the application

```mermaid
flowchart TD
    A[User enters CLI text] --> B[CLI parser]
    B --> C[CommandResult]
    C --> D[action_manager]
    D --> E{command}
    E -->|page| F[page_action]
    E -->|add| G[add_action]
    E -->|update| H[update_action]
    E -->|remove| I[remove_action]
    E -->|priority| J[priority_action]
    E -->|mark_done| K[mark_done_action]
    E -->|mark_undone| L[mark_undone_action]
    E -->|display| M[display_action]
    F --> N[Shared TaskPage]
    G --> N
    H --> N
    I --> N
    J --> N
    K --> N
    L --> N
    M --> N
    N --> O[OperationResult]
    O --> P[CLI output layer]
```

The diagram describes the intended call structure visible in the current source. Exact command strings matter: `action_manager` dispatches on the `CommandResult.command` field, while each action module may also inspect `CommandResult.action`.

## 3. Files and responsibilities

| File | Responsibility |
|---|---|
| `action_manager.py` | Owns the module-level `TaskPage`, dispatches commands, exposes storage load/save functions, and builds a prompt path. |
| `page_action.py` | Adds/removes pages and sets the default page. |
| `add_action.py` | Creates a task and optionally applies completed status and priority. |
| `update_action.py` | Resolves a task identifier, changes task text, and optionally applies status/priority. |
| `remove_action.py` | Resolves a task identifier and removes the task. |
| `priority_action.py` | Applies low, medium, or high priority. |
| `mark_done_action.py` | Marks a task completed. |
| `mark_undone_action.py` | Marks a task pending again. |
| `display_action.py` | Routes display requests and creates helper results for help, exit, missing and invalid commands. |
| `storage_action.py` | Loads persisted page data into the model and writes changed pages back to storage. |

## 4. Imports and dependencies

### `action_manager.py`

- `TaskPage` from `core.models.taskpage`: creates the shared in-memory application model.
- The action modules are imported as a package from `core.action`; the dispatcher calls their functions.
- `logging`: records command routing and operational events.

A module-level `task_app = TaskPage()` is created once when this module is imported. The action functions receive this same object, so changes made by one command are visible to later commands in the process.

### Task action modules

The task action modules commonly import:

- `OperationResult`: standard return envelope for an action.
- `ErrorData`: structured error details.
- `logging`: module-specific logger.

They receive `token_return` (a `CommandResult`) and `task_app` (the shared `TaskPage`). They do not construct a new model for every command.

### `storage_action.py`

- `core.storage.manager` is imported as `StorageManager`.
- `OperationResult` and `ErrorData` describe storage-operation outcomes.
- The `storage_action` class retains the same `TaskPage` instance so loading can import data into it and saving can inspect its `changed_pages`.

## 5. Dispatcher lifecycle

`action_manager(token_return)` reads `token_return.command` and routes it:

| `command` value | Handler |
|---|---|
| `page` | `page_action.page_action` |
| `add` | `add_action.add_action` |
| `update` | `update_action.update_action` |
| `remove` | `remove_action.remove_action` |
| `priority` | `priority_action.priority_action` |
| `mark_done` | `mark_done_action.mark_done_action` |
| `mark_undone` | `mark_undone_action.mark_undone_action` |
| `display` | `display_action.display_action` |
| `help`, `exit` | `display_action.cmd_exit` |
| `None` | `display_action.cmd_none` |
| anything else | `display_action.cmd_invalid` |

Pseudocode:

```text
function action_manager(command_result):
    command = command_result.command

    if command is "page":       call page handler
    else if command is "add":   call add handler
    else if command is "update": call update handler
    else if command is "remove": call remove handler
    else if command is "priority": call priority handler
    else if command is "mark_done": call mark-done handler
    else if command is "mark_undone": call mark-undone handler
    else if command is "display": call display handler
    else if command is "help" or "exit": call display_action.cmd_exit() and return its OperationResult
    else if command is None: return missing-command result
    else: return invalid-command result
```

The dispatcher itself does not inspect every task flag. That work belongs to the selected action module.

`display_action.cmd_exit()` is defined in `core/action/display_action.py`. It returns a successful `OperationResult` with message `"exit"` and a non-error `ErrorData` value. The action manager routes both `help` and `exit` through this helper. In the normal interactive loop, `exit` is handled specially before ordinary action dispatch; the `help` path retains the parser action value `"help"`, which allows the renderer to show the help tables. The helper's generic name/message are potentially confusing, but the function is present.

## 6. Task identifier resolution

Task operations generally accept either a user-facing UID or an internal IID.

- When `task_uid` is present, handlers call `task_app.resolve_uid(uid, page_name)`.
- A successful resolution returns an `OperationResult` whose `data` is the IID string.
- The handler then calls the relevant `TaskPage` method with that IID.
- When no UID is supplied, the handler uses `task_iid` from the parsed result.

This distinction is important: `resolve_uid` returns an `OperationResult`, but the direct IID branch is a string. Current handlers do not all normalise these two branches consistently; see the verified issues below.

## 7. Action behaviour

### Add

`add_action` handles `action == "add-task"`:

1. Reads task text and page name.
2. Calls `TaskPage.add_task`.
3. If creation fails, returns that result.
4. If `flags.status is True`, calls `mark_done` on the newly created task.
5. If a priority flag exists, selects the low/medium/high model method.
6. Returns a success result, optionally carrying a secondary error if applying status or priority failed.

The task may therefore be created successfully even if a follow-up status or priority change fails. The current code represents that as `success=True` with an error field.

### Update

`update_action` resolves UID/IID, requires task text, calls `TaskPage.update_task`, and then optionally applies completed status and priority. The initial text update is returned immediately if it fails.

### Remove

`remove_action` resolves the identifier and calls `TaskPage.remove_task`. A failed removal is wrapped in a new failure result; a successful removal result is returned directly.

### Priority and status

The priority handler chooses one of `low_priority_task`, `medium_priority_task`, or `high_priority_task`. The status handlers call `mark_done` or `mark_undone`. These methods ultimately delegate to the selected `TaskList`.

### Page operations

`page_action` supports action values `add`, `remove`, and `set-default`. When adding a page with `flags.default is True`, it first creates the page and then attempts to set it as default.

### Display

`display_action` delegates to methods such as `display_all`, `display_done`, `display_pending`, and date-based display methods. It performs some input checks before delegation. It also provides `cmd_none`, `cmd_invalid`, and `cmd_exit` result constructors.

## 8. Storage lifecycle

The module creates one `storage_action` object around the shared `task_app`.

### Loading

`import_storage()` calls `storageaction.load_storage()`:

1. Calls `StorageManager.load_page()`.
2. Reads the page names from `manifest_files_load_data()`.
3. Checks that every manifest page is present in the loaded data.
4. Calls `TaskPage.import_category_data(page, data)` for each loaded page.
5. Returns a success result if loading completes.

### Saving

`export_storage()` calls `storageaction.save_storage()`:

1. Iterates over `task_app.changed_pages`.
2. For `add`, calls `StorageManager.create_page`.
3. For `remove`, calls `StorageManager.delete_page`.
4. For `modify`, serializes the page and calls `StorageManager.save_page`.
5. Clears `changed_pages`.
6. Builds the current page-name list and saves the manifest.

The save routine processes the change list sequentially. A failure returns early. The current implementation clears the change list on an unknown change type or storage failure, so pending change information is not retained for a retry.

## 9. Prompt path

`command_paths()` returns `Yugma/root/-` when no default page is set. Otherwise it returns `Yugma/root/<default-category>/-`. It reads the shared model's `default` page; it does not modify the model.

## 10. Verified implementation limitations

These observations are based on the current source, not assumptions about intended behaviour:

1. **IID branch inconsistency:** in `update_action`, `remove_action`, `priority_action`, `mark_done_action`, and `mark_undone_action`, the UID branch stores the resolution result object, while the IID branch stores the raw IID string. Later code accesses `iid_reture.data` in both cases. A raw string has no `data` attribute, so the direct-IID path can fail.
2. **Priority command/action naming must agree:** `action_manager` dispatches only when `CommandResult.command == "priority"`; `priority_action` then checks `CommandResult.action == "priority"`. Any parser output using a different value will not follow this path.
3. **Date display contract mismatch:** `display_action` calls `display_by_month`, while the model exposes `display_by_months`; its day branch reads `token_return.date.date`, which is not a field declared by `DateData`; and the week branch reads `weekday`, which is also not declared by `DateData`. The model's week display also expects both week and year.
4. **Display argument mismatch:** `display_action` calls `display_analysis(token_return.page_name)`, but `TaskPage.display_analysis` currently takes no category argument.
5. **Add-action error type mismatch:** some secondary-error branches pass a plain dictionary as `OperationResult.error`, although the result contract and other code use `ErrorData` objects. Consumers expecting attributes such as `error.error_message` can fail.
6. **Storage load validation:** a missing page named by the manifest returns an error before importing pages. The import loop logs the import result but does not check each result's `success` before continuing.

These are documentation findings only. This change does not alter application behaviour.

## 11. Related documentation

- [Contracts](../contracts/README.md) — `CommandResult`, `OperationResult`, and `ErrorData`.
- [Models](../models/README.md) — `TaskPage`, `TaskList`, and `Task`.
- [Storage](../storage/README.md) — persistence manager and JSON files.
- [CLI parser](../ui/cli/parser/README.md) — conversion from input text to `CommandResult`.
