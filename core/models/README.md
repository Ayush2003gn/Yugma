# Task Models — `core/models`

## 1. Purpose

The models package contains Yugma's in-memory task-management objects and the operations that act on them. It represents individual tasks, groups tasks into pages, coordinates multiple pages, and prepares task data for persistence.

The three main classes form a hierarchy:

- `Task`: one task and its attributes.
- `TaskList`: the tasks belonging to one page/category.
- `TaskPage`: the collection of pages and the public methods used by the action layer.

## 2. Object relationship

```mermaid
flowchart TD
    A[TaskPage] --> B[TaskList: Work]
    A --> C[TaskList: Study]
    A --> D[TaskList: Personal]
    B --> E[Task]
    B --> F[Task]
    C --> G[Task]
    D --> H[Task]
```

A `TaskPage` stores a list of `TaskList` objects in `taskpage`. Each `TaskList` stores its `Task` objects in `tasklist`. A task belongs to one list/page at a time.

## 3. Files and imports

| File | Main contents | Responsibility |
|---|---|---|
| `task.py` | `Task` | Stores and updates one task; converts it to a dictionary and a display string. |
| `tasklist.py` | `datetime_now()`, `TaskList` | Manages tasks in one category, identifiers, status, priority, filtering and serialization. |
| `taskpage.py` | `PageChanged`, `TaskPage` | Manages categories, chooses a target page, delegates operations and tracks pages that need saving. |

### Import explanation

#### `task.py`

- `logging`: creates a module logger. The file has no imports from the other Yugma layers.
- The `Task` class is deliberately a small domain object.

#### `tasklist.py`

- `Task` from `core.models.task`: constructs task objects.
- `datetime`: provides current timestamps and date formatting/filtering.
- `logging`: records model operations.
- `ErrorData` and `OperationResult`: standardise success and failure returns.
- `uuid`: generates an internal UUID for each newly created task.

#### `taskpage.py`

- `TaskList`: constructs and coordinates one list per category.
- `logging`: records page/model events.
- `ErrorData` and `OperationResult`: return structured outcomes from page operations.
- `dataclass`: defines the compact `PageChanged` record.

## 4. `Task`: one task

### Attributes

| Attribute | Meaning |
|---|---|
| `task` | User-visible task text. |
| `iid` | Internal identifier, generated as a UUID string for new tasks. |
| `uid` | Short user-facing identifier such as `Y1`. |
| `created_date` | Creation timestamp. |
| `modified_date` | Most recent modification timestamp. |
| `priority` | Priority string; defaults to `"Medium"`. |
| `done` | Completion state; defaults to `False`. |

### Methods

| Method | Effect |
|---|---|
| `__init__(...)` | Stores the supplied task fields. |
| `correction(task, modified_date)` | Replaces task text and updates the modification timestamp. |
| `mark_done(modified_date)` | Sets `done = True` and updates the timestamp. |
| `mark_undone(modified_date)` | Sets `done = False` and updates the timestamp. |
| `priority_high(modified_date)` | Sets priority to `"High"` and updates the timestamp. |
| `priority_medium(modified_date)` | Sets priority to `"Medium"` and updates the timestamp. |
| `priority_low(modified_date)` | Sets priority to `"Low"` and updates the timestamp. |
| `to_dict()` | Returns the task's persisted dictionary representation. |
| `__str__()` | Returns the CLI-oriented task line. |

### Persistence representation

`to_dict()` returns these keys:

```python
{
    "iid": self.iid,
    "Task": self.task,
    "Done": self.done,
    "Date Created": self.created_date.isoformat(),
    "Date Modified": self.modified_date.isoformat(),
    "Priority": self.priority,
}
```

Notice that `uid` is not included in this dictionary. When tasks are imported, `TaskList.importing_task` generates a new UID based on the list's counter. The IID is preserved from the saved data.

The date fields must be datetime-like objects because `to_dict()` calls `.isoformat()`.

## 5. `TaskList`: one page/category

A `TaskList` owns:

| Attribute | Meaning |
|---|---|
| `category` | Page/category name. |
| `tasklist` | Python list containing `Task` objects. |
| `uid_count` | Counter used to issue sequential UIDs in this list. |
| `changed` | Local flag set by several task mutations. |

### Identifier generation

- `uid_generator()` increments `uid_count` and returns a result whose data is `Y<number>`.
- `add_task(task)` creates an IID with `str(uuid.uuid4())`, generates a UID, constructs a `Task`, appends it, sets `changed = True`, and returns the new task in `OperationResult.data`.
- `importing_task(...)` preserves the supplied IID and creates a UID from the current counter.

UIDs are local to a `TaskList`, not globally unique across every page. For example, separate pages can each have a `Y1`.

### Lookup methods

| Method | Input | Successful result |
|---|---|---|
| `iid_find(iid)` | Internal ID | `OperationResult.data` is the matching `Task` object. |
| `resolve_uid(uid)` | User-facing ID | `OperationResult.data` is the matching task's IID string. |

Both methods scan the list in order. If no match is found, they return `success=False` with an `ErrorData` value.

### Mutation methods

| Method | Purpose |
|---|---|
| `remove_task_iid(iid)` | Finds and removes a task. |
| `update_task_iid(iid, task)` | Replaces task text. |
| `mark_done_iid(iid)` | Marks a task complete. |
| `mark_undone_iid(iid)` | Marks a task pending. |
| `high_priority_task_iid(iid)` | Sets high priority. |
| `medium_priority_task_iid(iid)` | Sets medium priority. |
| `low_priority_task_iid(iid)` | Sets low priority. |

Each method first uses `iid_find`. On a successful lookup it mutates the Task and generally sets `TaskList.changed = True`. On a missing IID it returns a failed `OperationResult`.

### Display/filter methods

| Method | Filter |
|---|---|
| `display_all()` | All tasks. |
| `display_by_months(months, year)` | Tasks whose creation month name and year match. |
| `display_by_week(week, year)` | Tasks whose ISO week number and calendar year match. |
| `display_by_year(year)` | Tasks created in the given year. |
| `display_by_day(day, month, year)` | Tasks created on the specified day. |
| `display_by_done()` | Tasks where `done` is true. |
| `display_by_pending()` | Tasks where `done` is false. |

These methods return an `OperationResult`; the `data` field is a list of display strings. When the list is empty, the methods report `success=False` and include a “No tasks available” message, even when the underlying list may contain tasks that do not match the requested filter.

### Progress and serialization

- `percent_done()` counts completed tasks and returns the completed percentage. An empty list returns zero.
- `completion_bar()` converts the percentage into a 20-character bar and returns it in `OperationResult.data`.
- `serialize_dict_of_tasks()` calls `to_dict()` on each task and returns a list of dictionaries for storage.

## 6. `TaskPage`: collection and coordinator

### Attributes

| Attribute | Meaning |
|---|---|
| `taskpage` | List of `TaskList` instances. |
| `default` | Current default `TaskList`, or `None`. |
| `changed_pages` | Records page additions, removals and modifications for persistence. |

### `PageChanged` dataclass

`PageChanged` stores:

- `page`: page/category name.
- `type_change`: change kind, defaulting to `"modify"`; the code also uses `"add"` and `"remove"`.

This is the information consumed by the storage action to decide whether to create, delete, or rewrite a page file.

### Page management methods

| Method | Purpose |
|---|---|
| `add_page(category)` | Rejects a case-insensitive duplicate, creates a `TaskList`, and records an add change. |
| `category_finder(category)` | Finds a page case-insensitively and returns it in `OperationResult.data`. |
| `remove_page(category)` | Removes a page and records a remove change; clears `default` if that page was default. |
| `set_default(category)` | Stores the matching `TaskList` in `default`. |
| `resolve_uid(uid, category=None)` | Resolves a UID in the named page or, when category is omitted, the default page. |

### Delegation through `_execute_page_method`

This helper selects the target page and invokes a method by name using `getattr`.

1. If no category is supplied, it requires `self.default`.
2. If a category is supplied, it finds the page with `category_finder`.
3. It obtains the requested method from the selected `TaskList`.
4. It calls that method with the provided arguments.
5. If the result succeeds and the action name does not contain `"display"`, it appends a `PageChanged(..., type_change="modify")` record.

The public task methods are thin wrappers around this helper:

- `add_task`
- `remove_task`
- `update_task`
- `mark_done`
- `mark_undone`
- `high_priority_task`
- `medium_priority_task`
- `low_priority_task`

### Delegation flow

```mermaid
flowchart TD
    A[Action calls TaskPage method] --> B[_execute_page_method]
    B --> C{Category supplied?}
    C -->|No| D{Default exists?}
    D -->|No| E[Return default-page error]
    D -->|Yes| F[Use default TaskList]
    C -->|Yes| G[Find category]
    G --> H{Found?}
    H -->|No| I[Return category error]
    H -->|Yes| J[Use found TaskList]
    F --> K[getattr and invoke method]
    J --> K
    K --> L{Success and not display?}
    L -->|Yes| M[Append PageChanged modify]
    L -->|No| N[Return result]
    M --> N
```

### Display delegation

`_execute_page_display` handles display methods separately:

- Without a category, it loops over every page and calls the requested display method, then returns a result containing the per-page results.
- With a category, it finds that page and calls the requested method.

The current category-specific branch does not return the method's display data: it constructs the final result using the initially empty `display` list. The missing-category failure branch also returns a variable named `page` that is not assigned in that branch.

Public display methods wrap this helper: `display_all`, `display_by_months`, `display_by_week`, `display_by_day`, `display_by_year`, `display_done`, and `display_pending`.

`display_analysis()` builds a list of each page's `completion_bar()` result. It takes no category argument in the current source.

## 7. End-to-end task creation example

The following pseudocode represents the model-level flow after the action layer calls `TaskPage.add_task`:

```text
TaskPage.add_task(task_text, category):
    choose page:
        if category is absent:
            require default page
        else:
            find the named page

    call selected_page.add_task(task_text)

    if operation succeeded:
        append PageChanged(page_name, "modify")

    return OperationResult
```

Inside `TaskList.add_task`:

```text
TaskList.add_task(task_text):
    iid = new UUID string
    uid_count = uid_count + 1
    uid = "Y" + uid_count
    task = Task(task_text, iid, uid, now, now)
    append task to tasklist
    changed = True
    return OperationResult(success=True, data=task)
```

## 8. Persistence boundary

The model does not open JSON files directly. It provides data to the storage layer:

- `Task.to_dict()` converts a task into a dictionary.
- `TaskList.serialize_dict_of_tasks()` converts all tasks in a page into a list of dictionaries.
- `TaskPage.serialize_tasksofpage(category)` finds a page and asks it to serialize.
- `TaskPage.import_category_data(category, data_list)` creates a page and imports each dictionary through `TaskList.importing_task`.

This separation keeps file I/O in `core/storage` and in-memory task behaviour in `core/models`.

## 9. Verified limitations and edge cases

The following are visible in the current implementation:

1. **Date values are not reconstructed during import.** `import_category_data` passes the JSON date strings directly to `Task`. However, display filters access datetime attributes such as `.year`, `.month`, and `.day`, and `Task.to_dict()` calls `.isoformat()`. After loading, those operations can fail because the imported values are strings rather than datetime objects.
2. **UIDs are regenerated on import.** The persisted dictionary does not contain UID. Import increments the page's UID counter and assigns new sequential values. The IID is retained.
3. **UID scope is per page.** Each `TaskList` owns its own `uid_count`, so the same short UID can exist in different pages.
4. **Page-specific display returns an empty payload.** In `_execute_page_display`, the named-page branch calls the display method but returns `data=display`, where `display` remains empty instead of containing `method_data`.
5. **Missing-page display branch references an unassigned variable.** The final `return page` is reached when category lookup fails, but `page` is only assigned in the successful branch.
6. **Default page is in memory only in this model.** `set_default` assigns `self.default`, but the task-page serialization methods shown here do not include the default page selection.
7. **Change tracking can contain repeated entries.** Mutations set `TaskList.changed` and successful calls through `_execute_page_method` append a `PageChanged` record. The helper does not deduplicate records.
8. **Display success messages use total task count.** Several filtered display methods count matching tasks for filtering, but their success message formats `len(self.tasklist)` as both numerator and denominator. The displayed lines are filtered, but the message count can be misleading.
9. **Empty filter result is a failure result.** A valid filter that matches zero tasks returns `success=False`, which callers may interpret as an operation failure rather than an empty result.
10. **Week/year comparison uses the calendar year.** `display_by_week` compares ISO week number with `created_date.year`; dates near New Year can have an ISO week-year different from their calendar year.

These notes describe current behaviour. They do not change code or claim that the defects have been fixed.

## 10. Related documentation

- [Action layer](../action/README.md) — invokes the public `TaskPage` methods.
- [Contracts](../contracts/README.md) — result and error classes used by the models.
- [Storage](../storage/README.md) — reads and writes the serialized task dictionaries.
