# Storage Layer

The `core/storage` package provides the file-system persistence layer for Yugma. It stores task-page data as JSON files and stores the page index in a separate manifest file. It does not implement task operations itself; it provides the file operations used by the action and model layers.

## 1. Responsibilities

The storage layer is responsible for:

- Choosing the application data directory.
- Converting page names into JSON file paths.
- Creating, reading, writing, listing, and deleting page files.
- Reading and writing the page manifest.
- Returning storage outcomes through `OperationResult` and `ErrorData`.

Task creation, task updates, completion status, and task serialization are handled by model/action code. The storage layer receives data and persists it.

## 2. Package structure

```text
core/storage/
├── README.md
├── json_storage.py
├── manager.py
└── path_manager.py
```

There is no `__init__.py` in this directory. The project imports these modules through the `core.storage` namespace.

| File | Responsibility |
|---|---|
| `json_storage.py` | Low-level JSON reading, writing, file initialization, and syntax validation. |
| `path_manager.py` | Data-directory selection, path construction, directory creation, file listing, and deletion. |
| `manager.py` | Higher-level page and manifest operations; wraps outcomes in application result objects. |

## 3. Imports and dependencies

### `json_storage.py`

| Import | Why it is used |
|---|---|
| `json` | Uses `json.load` to read JSON and `json.dump` to write JSON. |
| `os` | Checks whether a file exists in `ensure_json_file`. |

### `path_manager.py`

| Import | Why it is used |
|---|---|
| `os` | Reads the platform/environment, joins paths, lists directories, and checks paths. |
| `Path` from `pathlib` | Performs path-based directory creation, file checks, and deletion. |
| `logging` | Records path and file-system errors. |
| `json` | Writes the initial JSON object when a file is created. |

The module creates a logger with `logging.getLogger(__name__)`.

### `manager.py`

| Import | Why it is used |
|---|---|
| `core.storage.path_manager` | Delegates directory and file-path operations. |
| `core.storage.json_storage` | Delegates JSON loading, saving, and validation. |
| `OperationResult` | Gives callers a consistent success/data/error result. |
| `ErrorData` | Carries an error flag, message, and code when an operation fails. |
| `logging` | Records storage activity and failures. |

This separation keeps JSON serialization, path handling, and page-level storage orchestration in different modules.

## 4. Where data is stored

Both the logger and storage path manager use the same platform-dependent application base directory.

| Platform | Base directory |
|---|---|
| Windows | `%APPDATA%/Yugma` |
| Other platforms | `~/.Yugma` |

The storage data directory is the `data` child of that base directory.

Typical layout:

```text
Yugma/
├── data/
│   ├── manifest.json
│   ├── Work_data.json
│   └── Personal_data.json
└── debug/
    └── YYYY-MM-DD.log
```

The `debug` directory is created by the logging service, not by this package.

### Page file naming

`get_page_file(page_name)` replaces spaces with underscores and appends `_data.json`.

For example:

```text
Page name:  Personal Work
File name:  Personal_Work_data.json
```

`get_page_name(file_name)` takes the basename, removes `_data.json`, replaces every underscore with a space, and strips surrounding whitespace.

This conversion is not reversible for page names that originally contain underscores: an underscore in a name is also converted into a space when the file is listed or loaded.

## 5. JSON data formats

### Task-page file

The task model serializes each task through `Task.to_dict()`; `TaskList.serialize_dict_of_tasks()` collects those dictionaries into a list. A page file is therefore expected to contain a JSON array of task records.

The fields used when importing a task are:

| Field | Meaning in the model import path |
|---|---|
| `Task` | Task text. |
| `iid` | Internal task identifier. |
| `Date Created` | Original creation date value. |
| `Date Modified` | Last modification date value. |
| `Priority` | Task priority. |
| `Done` | Completion state. |

The precise serialized representation of dates and any additional fields is determined by the task model's `to_dict()` implementation.

Example shape (illustrative field values):

```json
[
  {
    "iid": "task-id",
    "Task": "Study Python",
    "Date Created": "2026-12-24T10:00:00",
    "Date Modified": "2026-12-24T10:00:00",
    "Priority": "Medium",
    "Done": false
  }
]
```

### Manifest file

The manifest is a JSON object containing a `pages` array:

```json
{
  "pages": ["Personal Work", "Study"]
}
```

`manifest_files_save_data(data_list)` accepts a Python list and writes it under the `pages` key. The storage manager does not derive the manifest automatically from every file; the action/storage integration supplies the page-name list.

## 6. Module and function reference

### `json_storage.py`

| Function | Behavior |
|---|---|
| `load_json(path)` | Opens a UTF-8 file and returns the decoded Python value from `json.load`. |
| `save_json(path, data)` | Opens the target in write mode and writes indented JSON (`indent=4`). Existing contents are replaced. |
| `ensure_json_file(path)` | If the path does not exist, creates it and writes an empty JSON array (`[]`). It does not create parent directories. |
| `is_valid_json(path)` | Attempts to parse the file and returns `True` if parsing succeeds. It catches `ValueError` and returns `False`; file-system errors are not caught here. |

JSON syntax validation is not schema validation. A JSON object, string, number, or array can all be syntactically valid.

### `path_manager.py`

| Function | Behavior |
|---|---|
| `get_data_folder()` | Selects the platform base directory and returns its `data` path. |
| `create_check_data_folder()` | Creates the data directory if absent. Returns `None` when it already exists or creation succeeds; returns an error string if creation raises an exception. |
| `list_page_data_files()` | Lists files directly inside the data directory whose names end in `_data.json`. It does not recursively search subdirectories. |
| `get_page_name(file_name)` | Converts a page filename back to a display name using the basename and underscore replacement. |
| `get_page_file(page_name)` | Converts spaces to underscores, appends `_data.json`, and joins the result to the data directory. |
| `ensure_data_folder_directory()` | Creates the data directory and its parents; logs an exception rather than returning a result. |
| `ensure_data_file_directory(file_path)` | Creates the parent directory for a supplied file path; logs an exception rather than returning a result. |
| `file_exists(file_path)` | Returns whether the path is a regular file. |
| `create_file(file_path)` | Ensures the parent directory exists and, if the file is absent, writes the object `{"pages":[]}`. Exceptions are logged and swallowed. |
| `delete_file(file_path)` | Deletes the file if it exists; exceptions are logged and swallowed. |
| `manifest_file()` | Builds the manifest path. If absent, calls `create_file` and returns the path. |

### `manager.py`

| Function | Behavior and result |
|---|---|
| `load_page()` | Ensures the data directory exists, scans page files, parses valid JSON, substitutes `[]` for invalid JSON, and returns a dictionary keyed by page name inside an `OperationResult`. |
| `save_page(page_name, data)` | Ensures the data directory and writes the supplied data to the page's JSON file. |
| `delete_page(page_name)` | Requests deletion of the page file and returns success unless an exception escapes the delegated call. |
| `list_pages()` | Returns the names derived from files ending in `_data.json` in the data directory. |
| `create_page(page_name)` | Requests creation of the page file through `path_manager.create_file`. |
| `manifest_files_load_data()` | Gets the manifest path, loads its JSON value, and wraps it in an `OperationResult`. |
| `manifest_files_save_data(data_list)` | Requires `type(data_list) is list`, writes `{"pages": data_list}`, and returns an `OperationResult`. |

The manager generally reports failures with `success=False` and an `ErrorData` containing an error code. The exact error codes are set at the point of failure, for example `error-reading-data`, `error-saving-data`, and `error-creating-data-folder`.

## 7. Page loading flow

The following is the actual high-level sequence in `load_page()`.

```mermaid
flowchart TD
    A([load_page]) --> B[Create or check data folder]
    B --> C{Folder operation returned error?}
    C -- Yes --> D[Return failed OperationResult]
    C -- No --> E[List root files ending _data.json]
    E --> F[For each page file]
    F --> G{Valid JSON syntax?}
    G -- Yes --> H[Load decoded JSON value]
    G -- No --> I[Use empty list]
    H --> J[Derive page name from filename]
    I --> J
    J --> K[Store value in page dictionary]
    K --> L{More files?}
    L -- Yes --> F
    L -- No --> M[Return successful OperationResult]
```

Pseudocode:

```text
function load_page:
    check_or_create_data_folder
    if folder creation failed:
        return failure

    pages = empty dictionary
    for each matching file in data directory:
        if file contains valid JSON:
            page_data = parse JSON
        else:
            page_data = empty list

        page_name = convert filename to page name
        pages[page_name] = page_data

    return success with pages
```

Important: this flow validates JSON syntax only. It does not confirm that the decoded value is a list or that each list item contains the task fields required by the model.

## 8. Page saving and manifest flow

### Saving one page

```mermaid
flowchart TD
    A([save_page name, data]) --> B[Check or create data directory]
    B --> C{Directory error?}
    C -- Yes --> D[Return failure]
    C -- No --> E[Build page file path]
    E --> F[Write data as indented JSON]
    F --> G[Return success]
```

### Saving the manifest

```mermaid
flowchart TD
    A([manifest_files_save_data]) --> B{Input is a list?}
    B -- No --> C[Return validation error]
    B -- Yes --> D[Build pages object]
    D --> E[Get or create manifest path]
    E --> F[Write JSON]
    F --> G[Return success or caught error]
```

Pseudocode:

```text
function save_manifest(page_names):
    if page_names is not a list:
        return failure

    manifest = {"pages": page_names}
    path = get_or_create_manifest_path
    write manifest as JSON
    return success
```

## 9. Integration with the rest of Yugma

The storage manager is used by `core/action/storage_action.py`. At startup, the action layer loads page files and uses manifest page names to decide which page data to import into the task model. During export, it processes the model's changed-page records and calls the manager to create, remove, or save page files, then prepares the manifest page list.

```mermaid
flowchart LR
    A[CLI startup or exit] --> B[Storage action]
    B --> C[Storage manager]
    C --> D[Path manager]
    C --> E[JSON storage]
    D --> F[(Data directory)]
    E --> F
    B --> G[Task model]
```

The storage package does not know about task commands or the CLI renderer. Its public operations are page/file oriented.

## 10. Current implementation details and limitations

These are observations about the current source, not proposed behavior.

1. **Page-file initialization uses a different shape from task-page serialization.** `path_manager.create_file()` initializes every newly created file with `{"pages":[]}`. The task import path expects page data to be an iterable of task dictionaries. A newly created page file can therefore supply an unexpected object shape when loaded as a task page.
2. **JSON syntax is checked, not the task schema.** `load_page()` accepts any valid JSON value. A valid JSON object or scalar is not necessarily valid task-page data.
3. **Invalid JSON is represented as an empty list in memory.** `load_page()` does not repair the file at that point. A later save to the same page can replace the original contents with the new serialized data.
4. **Underscores in page names are ambiguous.** The filename conversion changes all underscores to spaces when deriving a page name.
5. **Nested paths are not discovered.** A page name containing a path separator can lead to a nested path because the path is joined without sanitizing the page name. The listing function scans only the top-level data directory.
6. **Relative path components are not rejected.** Page names are not validated against values such as `..`; path construction should therefore not be treated as a security boundary.
7. **Some helper functions swallow errors.** `create_file()` and `delete_file()` log exceptions without returning a failure result. Callers such as `create_page()` may consequently report success even when the delegated file operation logged an error.
8. **Manifest creation uses the generic file initializer.** A missing manifest is initialized to `{"pages":[]}`, which is the expected manifest shape; the same initializer is also used for page files, where that shape is not the task-list shape.

## 11. Related modules

- `core/action/storage_action.py` — coordinates importing and exporting model page data.
- `core/models/taskpage.py` — manages pages and imports/serializes page task data.
- `core/models/tasklist.py` — serializes task records and supplies task-list data.
- `core/contracts/operation_result.py` — common operation result structure.
- `core/contracts/error_data.py` — structured error information.
- `core/services/logger.py` — configures application logging used by storage modules.
