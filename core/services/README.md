# Services Layer

The `core/services` package contains application-wide services that support other parts of Yugma. The currently documented service is the logging setup in `logger.py`.

## 1. Responsibilities

The logging service configures Python's standard `logging` system so that modules across the application can record information, warnings, and errors.

It is responsible for:

- Choosing the application-specific base directory.
- Creating the `debug` log directory.
- Selecting a daily log filename.
- Configuring the root logging system with a file destination, level, and message format.

It does not decide when a task is created, changed, displayed, or saved. Those events are logged by the modules that perform the work.

## 2. Package structure

```text
core/services/
├── __init__.py
├── README.md
└── logger.py
```

| File | Responsibility |
|---|---|
| `__init__.py` | Marks the directory as a Python package; no service behavior is documented here. |
| `logger.py` | Configures file-based application logging through `start_up()`. |

## 3. Imports and dependencies

The implementation imports:

| Import | Purpose |
|---|---|
| `logging` | Configures the logging system using `logging.basicConfig`. |
| `os` | Checks the operating system, reads `APPDATA`, joins paths, and creates directories. |
| `datetime` from `datetime` | Generates the current date used in the log filename. |
| `Path` from `pathlib` | Builds the platform-specific application base directory. |

The module uses only Python standard-library functionality; it does not require a third-party logging package.

## 4. Log directory and file naming

The service selects its base directory using the same platform convention as the storage path manager:

| Platform | Base directory |
|---|---|
| Windows | `%APPDATA%/Yugma` |
| Other platforms | `~/.Yugma` |

It then creates a `debug` directory below that base directory.

The log filename is generated from the local system date:

```text
YYYY-MM-DD.log
```

Example directory layout:

```text
Yugma/
├── data/
│   ├── manifest.json
│   └── <page>_data.json
└── debug/
    └── 2026-12-25.log
```

The date in the example is illustrative. The code uses `datetime.now()` when `start_up()` runs.

## 5. Function reference: `start_up()`

`start_up()` performs the complete logging configuration.

| Step | Operation | Result |
|---|---|---|
| 1 | Selects the platform-specific `Yugma` base directory. | A `Path` representing the application directory. |
| 2 | Appends `debug`. | The log directory path. |
| 3 | Calls `os.makedirs(log_dir, exist_ok=True)`. | Creates the directory if it does not already exist. |
| 4 | Formats the current date as `%Y-%m-%d`. | A date string for the log filename. |
| 5 | Builds the daily `.log` file path. | The file destination. |
| 6 | Calls `logging.basicConfig`. | Configures logging to write DEBUG-and-higher messages to the file using the configured format. |

The configured format is:

```text
%(asctime)s | %(levelname)s | %(name)s | %(message)s
```

| Format field | Meaning |
|---|---|
| `asctime` | Time when the log record was created. |
| `levelname` | Severity such as DEBUG, INFO, WARNING, or ERROR. |
| `name` | Logger name, commonly the module name when `getLogger(__name__)` is used. |
| `message` | The message supplied by the calling code. |

The configured level is `logging.DEBUG`, so DEBUG, INFO, WARNING, ERROR, and CRITICAL records are eligible for the configured handler.

## 6. Startup sequence

The application's `main.py` imports the logger service and calls `start_up()` before starting the application manager. Other modules create named loggers with `logging.getLogger(__name__)` and write records as their functions run.

```mermaid
flowchart TD
    A([Application starts]) --> B[main.py imports logger]
    B --> C[Call logger.start_up]
    C --> D[Select Yugma base directory]
    D --> E[Create debug directory]
    E --> F[Build daily log filename]
    F --> G[Configure logging.basicConfig]
    G --> H[Start application manager]
    H --> I[Application modules emit log records]
    I --> J[(Daily log file)]
```

Pseudocode:

```text
function start_up:
    if operating system is Windows:
        base = APPDATA / "Yugma"
    otherwise:
        base = home directory / ".Yugma"

    log_directory = base / "debug"
    create log_directory if missing

    date_text = current local date formatted as YYYY-MM-DD
    log_file = log_directory / (date_text + ".log")

    configure logging:
        destination = log_file
        level = DEBUG
        format = timestamp | level | logger name | message
```

## 7. How other modules use the service

The service configures logging centrally; it does not need to be imported by every module that logs. Modules such as storage and renderer create their own named logger:

```python
logger = logging.getLogger(__name__)
logger.info("...")
logger.warning("...")
logger.error("...")
```

Because `start_up()` configures the standard logging system before the manager starts, later records from these module loggers can use the configured file handler.

## 8. Current implementation details and limitations

1. **The service configures logging through `basicConfig`.** Python's `logging.basicConfig` normally does nothing if the root logger already has handlers, unless forced configuration is requested. The current call does not pass `force=True`; an earlier logging configuration in the process can therefore affect the result.
2. **Directory creation errors are not caught inside `start_up()`.** An operating-system error while creating the log directory can propagate and interrupt startup.
3. **The filename is date-based, not session-based.** Multiple application runs on the same local date use the same daily log file path.
4. **No retention or cleanup policy is implemented here.** The service creates daily filenames but does not delete or archive older log files.
5. **Log content depends on callers.** Other modules may include page names, task text, identifiers, or exception messages in log records. Log files should be reviewed before being shared.
6. **The service does not expose a return result.** `start_up()` configures logging and returns no explicit status object.

## 9. Related modules

- `main.py` — calls `start_up()` before starting the application manager.
- `core/storage/` — uses named loggers for file and data operations.
- `core/renderer/cli/renderer_cli.py` — logs result messages and rendering errors.
- `core/action/` — records action-level activity through module loggers.
