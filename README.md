# Yugma v1.0.2

A modular command-line task-management application written in Python. Yugma organizes tasks into pages, supports task status and priority operations, and persists page data as JSON files.

This README describes the implementation currently present in the repository. It distinguishes implemented behavior from possible future extensions.

---

## 1. Project Purpose

Yugma provides a terminal-based workflow for organizing tasks into named pages. The application separates command parsing, operation dispatch, in-memory models, persistence, and terminal rendering into different packages.

The current application is started with `python main.py` and runs an interactive command loop.

## 2. Current Features

### Task management

- Add, update, and remove tasks.
- Mark tasks as done or undone.
- Change task priority.
- Track task creation and modification dates.
- Identify tasks using user-facing UIDs or internal IIDs.

### Page management

- Create and remove pages.
- Select a default page.
- Organize tasks by page/category.

### Display

- Display task lists.
- Filter display by date and completion state.
- Display completion analysis.

### Persistence

- Load and save page data using JSON.
- Track page names in `manifest.json`.
- Save changed pages through the storage-action layer.

The feature list describes functionality represented in the current source. It does not imply that every command path has been runtime-tested.

## 3. Repository Structure

```text
Yugma/
├── main.py
├── requirements.txt
├── README.md
├── docs/
│   └── architecture.md
├── core/
│   ├── manager.py
│   ├── action/
│   ├── contracts/
│   ├── models/
│   ├── renderer/
│   ├── services/
│   ├── storage/
│   └── ui/
└── tests/
```

| Path | Responsibility |
|---|---|
| `main.py` | Initializes logging and starts the application. |
| `core/manager.py` | Delegates application startup to the CLI loop. |
| `core/action/` | Dispatches parsed commands and coordinates operations. |
| `core/contracts/` | Defines structured command, operation, error, flag, and date data. |
| `core/models/` | Holds task/page state and task-management behavior. |
| `core/renderer/` | Presents operation results in the terminal. |
| `core/services/` | Provides supporting services, including logging. |
| `core/storage/` | Reads and writes JSON-backed page data. |
| `core/ui/` | Receives user input and parses commands. |
| `docs/` | Contains application-level technical documentation. |
| `tests/` | Contains the project's automated tests. |

For detailed package responsibilities, see the [Core package documentation](core/README.md). For the complete application lifecycle, see [Application architecture](docs/architecture.md).

## 4. Installation and Execution

### Requirements

- Python version compatible with the syntax used by the project (including `str | None` type unions and `match/case`).
- Dependencies listed in `requirements.txt`.

Current declared dependencies:

| Package | Purpose |
|---|---|
| `rich>=13.0.0` | Terminal formatting and tables. |
| `pytest>=8.0.0` | Test runner. |

### Clone the repository

```bash
git clone https://github.com/Ayush2003gn/Yugma.git
cd Yugma
```

### Install dependencies

```bash
python -m pip install -r requirements.txt
```

### Start Yugma

```bash
python main.py
```

The application initializes logging, starts the core manager, loads storage through the action layer, and then enters the interactive CLI loop.

## 5. Task Identification: UID and IID

The task model supports two identifiers.

### UID — user-facing identifier

UID is intended to be easier to refer to in commands. Parser/action flows accept a UID field for task operations.

Example command shape:

```text
remove -uid <task-uid>
update -uid <task-uid> -t "Updated task text"
```

A UID is resolved by the model before the task operation is performed. The exact UID generation and display rules are defined in the model implementation and its documentation.

### IID — internal identifier

IID is the internal task identifier used by model-level operations and persistence-related task records.

Example command shape:

```text
remove -iid <task-iid>
update -iid <task-iid> -t "Updated task text"
```

Use the identifier supported by the relevant command parser. UID and IID are not interchangeable values; they represent separate lookup paths.

## 6. Command Reference

The parser's user-facing command tokens are:

| Category | Accepted command tokens |
|---|---|
| Add | `add`, `create` |
| Update | `update` |
| Remove | `remove`, `delete` |
| Priority | `priority` |
| Mark done | `mark-done` |
| Mark undone | `mark-undone` |
| Page operations | `page` |
| Display | `display` |
| Help | `help` |
| Exit | `exit`, `bye` |

The parser maps command text to a `CommandResult`; the action manager then dispatches using the result's internal `command` field. This distinction matters for commands such as `mark-done`, whose typed token and internal command value are separate representations.

**Help-screen note:** the renderer's hard-coded help table currently displays `done` and `undone`, but the parser accepts `mark-done` and `mark-undone`. Use the parser's accepted tokens shown above; the help-table labels are an implementation/documentation mismatch, not additional accepted commands.

### Example command forms

```text
add -t "Read Python documentation"
add -t "Prepare project notes" --c "Study"
update -iid <task-iid> -t "Revised task text"
remove -uid <task-uid>
mark-done -uid <task-uid>
mark-undone -iid <task-iid>
priority -iid <task-iid> --p high
page add "Study"
page set-default "Study"
page remove "Study"
display --all
display --done
display --pending
help
exit
```

These are command shapes, not a guarantee that every combination is accepted by every parser. Consult [CLI parser documentation](core/ui/cli/parser/README.md) for required flags, optional flags, and validation behavior. The help renderer currently uses hard-coded labels (`done` and `undone`) that do not match the accepted parser tokens (`mark-done` and `mark-undone`); see [CLI renderer documentation](core/renderer/cli/README.md#9-current-integration-issues).

## 7. Application Architecture

```mermaid
flowchart TD
    U[User] --> CLI[CLI loop]
    CLI --> P[CLI parser]
    P --> CR[CommandResult]
    CR --> AM[Action manager]
    AM --> A[Action modules]
    A --> M[TaskPage and TaskList models]
    M --> OR[OperationResult]
    OR --> R[CLI renderer]
    R --> U
    CLI --> SA[Storage action]
    SA --> SM[Storage manager]
    SM --> FS[(JSON data files)]
```

The CLI loop coordinates the sequence. The parser describes the requested operation; the action/model layers perform it; the renderer presents the returned result; and the storage action persists changed model pages.

See [docs/architecture.md](docs/architecture.md) for startup, shutdown, sequence diagrams, contracts, shared state, and known integration boundaries.

## 8. Data and Log Locations

The path manager and logging service use a platform-specific application directory.

| Platform | Base directory |
|---|---|
| Windows | `%APPDATA%\\Yugma` |
| Other platforms | `~/.Yugma` |

The current source uses these subdirectories:

```text
Yugma/
├── data/
│   ├── manifest.json
│   └── <page-name>_data.json
└── debug/
    └── YYYY-MM-DD.log
```

- `data/` contains the manifest and page JSON files.
- `debug/` contains date-named log files.
- Page files use the `_data.json` suffix.
- The manifest stores page names under a `pages` key.

The exact path construction is implemented in `core/storage/path_manager.py` and `core/services/logger.py`.

## 9. JSON Data Shape

The manifest is represented as an object containing a list of page names:

```json
{
    "pages": ["Personal Work", "Study"]
}
```

Page task data is serialized by the model/storage path as a collection of task records. The storage layer currently checks JSON syntax but does not fully validate the task-record schema before model import. See [Storage documentation](core/storage/README.md) for the exact behavior and limitations.

## 10. Testing

The repository declares `pytest` as a dependency. Run the suite with:

```bash
python -m pytest
```

No test result is claimed by this documentation. Run the command in the intended project environment to establish the current test status.

## 11. Detailed Documentation

| Document | Coverage |
|---|---|
| [Application architecture](docs/architecture.md) | Startup, command lifecycle, shared state, contracts, storage integration, and known cross-layer issues. |
| [Core package](core/README.md) | Core package responsibilities and dependency direction. |
| [Action layer](core/action/README.md) | Command dispatch and action behavior. |
| [Contracts](core/contracts/README.md) | Structured data passed between layers. |
| [Models](core/models/README.md) | Task and page state and model operations. |
| [Storage](core/storage/README.md) | JSON persistence and filesystem paths. |
| [UI](core/ui/README.md) | User interaction boundary. |
| [CLI loop](core/ui/cli/README.md) | Interactive input and orchestration. |
| [CLI parser](core/ui/cli/parser/README.md) | Tokenization, command routing, flags, and validation. |
| [Renderer](core/renderer/README.md) | Renderer package responsibilities. |
| [CLI renderer](core/renderer/cli/README.md) | Terminal output and result presentation. |

## 12. Implemented Scope and Roadmap

### Present in the inspected source

- Python command-line application.
- Command parser and action dispatch.
- Task/page model layer.
- JSON-backed storage and manifest.
- Rich-based CLI renderer.
- File-based logging.

### Possible future directions — not current features

- SQLite storage backend.
- Graphical user interface.
- Web interface.
- Advanced analytics.
- Full-screen terminal interface.

These are potential extensions only; they are not described as implemented functionality.

## 13. License

The repository identifies the project as MIT licensed. Refer to the repository's license file for the complete license text.
