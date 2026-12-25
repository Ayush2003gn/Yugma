# Data Contracts — `core/contracts`

## 1. Purpose

The contracts package defines the data shapes exchanged by Yugma's layers. These classes make it easier for the parser, action layer, model, validation code, and renderer to agree on the names and meaning of values.

Most classes are Python dataclasses. They group related values; they do not, by themselves, perform parsing, persistence, task updates, or strict runtime type validation.

## 2. Contract map

```mermaid
flowchart TD
    A[CLI input] --> B[CommandResult]
    B --> C[Action layer]
    C --> D[TaskPage / TaskList]
    D --> E[OperationResult]
    E --> F[CLI renderer]

    B --> G[DateData]
    B --> H[FlagsData]
    B --> I[ErrorData]
    E --> I
    J[ValidationResult] --> I
    K[DateValidationResult] --> I
```

## 3. Files and classes

| File | Class | Role |
|---|---|---|
| `command_result.py` | `CommandResult` | Carries the parsed command and its arguments from the CLI parser to the action layer. |
| `operation_result.py` | `OperationResult` | Reports the outcome of an operation. |
| `error_data.py` | `ErrorData` | Standard shape for error status, message, and code. |
| `flags_data.py` | `FlagsData` | Holds optional priority, completion-status, and default-page flags. |
| `date_data.py` | `DateData` | Holds optional day, month, year, and week values. |
| `validation_result.py` | `ValidationResult` | Carries a general validation outcome and the accepted value. |
| `validation_result.py` | `DateValidationResult` | Carries a date-specific validation outcome and date parts. |

## 4. Class reference

### 4.1 `CommandResult`

Defined in `command_result.py`.

| Attribute | Annotation | Meaning |
|---|---|---|
| `command` | `str` | Top-level command category used by `action_manager`. |
| `action` | `str | None` | More specific operation selected by the parser. |
| `page_name` | `str | None` | Target page/category, if supplied. |
| `task_iid` | `str | None` | Internal task identifier, if supplied. |
| `task_uid` | `str | None` | User-facing task identifier, if supplied. |
| `task_name` | `str | None` | Task text, for add/update operations. |
| `date` | `DateData` | Date-related command values. |
| `flags` | `FlagsData` | Optional command flags. |
| `error` | `ErrorData` | Parser error information. |

The nested objects use `default_factory`, so each new `CommandResult` receives its own `DateData`, `FlagsData`, and `ErrorData` instance rather than sharing one mutable default object.

Example:

```python
from core.contracts.command_result import CommandResult
from core.contracts.flags_data import FlagsData

command = CommandResult(
    command="add",
    action="add-task",
    page_name="Study",
    task_name="Read chapter",
    flags=FlagsData(priority="high", status=False, default=None),
)
```

This example illustrates the data shape; the parser is responsible for creating the real command object from user input.

### 4.2 `OperationResult`

Defined in `operation_result.py`.

| Attribute | Annotation | Meaning |
|---|---|---|
| `success` | `bool` | Whether the operation reports success. |
| `message` | `str | None` | Human-readable outcome or status. |
| `data` | `Any` | Optional payload, such as a Task, IID, list of display lines, or serialized data. |
| `error` | `ErrorData` | Structured error details; defaults to a non-error `ErrorData`. |

`data` is intentionally flexible because different operations return different payloads. Callers must know which operation they invoked before assuming the payload's type.

Example:

```python
from core.contracts.operation_result import OperationResult
from core.contracts.error_data import ErrorData

result = OperationResult(
    success=False,
    message="Task was not found",
    data=None,
    error=ErrorData(
        error_boolean=True,
        error_message="No task matches that identifier",
        error_code="error-task-not-found",
    ),
)
```

### 4.3 `ErrorData`

Defined in `error_data.py`.

| Attribute | Annotation | Default | Meaning |
|---|---|---|---|
| `error_boolean` | `bool` | `False` | Whether an error is present. |
| `error_message` | `str | None` | `None` | Human-readable explanation. |
| `error_code` | `str | None` | `None` | Machine-readable error identifier. |

The boolean, message, and code are separate fields. Code that consumes an error should check the expected field rather than infer all details from the message text.

### 4.4 `FlagsData`

Defined in `flags_data.py`.

| Attribute | Annotation | Default | Meaning |
|---|---|---|---|
| `priority` | `str | None` | `None` | Requested priority, normally low, medium, or high. |
| `status` | `bool | None` | `None` | Optional completion-status flag. |
| `default` | `bool | None` | `None` | Whether a page operation should set the page as default. |

The fields are optional because not every command uses every flag. The parser/helpers determine how CLI flags are converted into these values.

### 4.5 `DateData`

Defined in `date_data.py`.

| Attribute | Annotation | Default | Meaning |
|---|---|---|---|
| `day` | `int | None` | `None` | Day component. |
| `month` | `int | None` | `None` | Month component. |
| `year` | `int | None` | `None` | Year component. |
| `week` | `int | None` | `None` | Week number. |

There are no `date` or `weekday` attributes in this class. Consumers must use the declared components and combine them as required by the relevant model method.

### 4.6 `ValidationResult`

Defined in `validation_result.py`.

| Attribute | Annotation | Default | Meaning |
|---|---|---|---|
| `value` | `Any` | `None` | Accepted or converted value. |
| `is_valid` | `bool` | `False` | Whether validation succeeded. |
| `used_default` | `bool` | `False` | Whether a default value was used. |
| `error` | `ErrorData` | Fresh non-error object | Validation error details. |

### 4.7 `DateValidationResult`

Also defined in `validation_result.py`.

| Attribute | Annotation | Meaning |
|---|---|---|
| `is_valid` | `bool` | Whether the date passed validation. |
| `day` | `int | None` | Optional day. |
| `month` | `int | None` | Optional month. |
| `year` | `int | None` | Optional year. |
| `week` | `int | None` | Optional week number. |
| `error` | `ErrorData` | Error details, defaulting to a fresh non-error object. |

Unlike `ValidationResult`, this class does not include a generic `value` or `used_default` field.

## 5. How the contracts move through the application

### Input path

1. The CLI parser reads user input.
2. A parser builds a `CommandResult`.
3. The result carries top-level command, action, target page, task identifier, text, flags, date values, and parser error details.
4. `action_manager` selects an action using `command`.
5. The action uses the other fields to call `TaskPage`.

### Output path

1. The action or model performs an operation.
2. It returns an `OperationResult`.
3. The result may contain a model object, identifier, display data, or no payload.
4. The CLI output layer interprets the success/message/data/error fields.

Pseudocode:

```text
parsed = parser(user_text)             # CommandResult
result = action_manager(parsed)        # OperationResult
if result.success:
    render(result.message, result.data)
else:
    render_error(result.error)
```

The pseudocode shows the contract boundary, not a guarantee that every current caller handles every result shape identically.

## 6. Imports and dependency design

The contracts package has a small dependency graph:

- `command_result.py` imports `DateData`, `FlagsData`, and `ErrorData`.
- `operation_result.py` imports `ErrorData`.
- `validation_result.py` imports `ErrorData`.
- `error_data.py`, `flags_data.py`, and `date_data.py` define leaf data classes and do not import application model classes.

This keeps the shared data definitions below the action/model layers and avoids making contracts depend on task-management behaviour.

The modules import `Any` from `typing`; it is used for `OperationResult.data` and `ValidationResult.value`, but is not needed by every contract module.

## 7. Dataclass and default behaviour

`@dataclass` generates common methods such as an initializer and a readable representation from annotated fields. It does not automatically validate that runtime values match annotations.

For nested mutable/default objects, `field(default_factory=...)` is used. This creates a new object for each instance and avoids sharing one default object across instances.

## 8. Important implementation notes

1. **Annotations are not runtime validation.** Python allows callers to pass values that do not match the declared types unless explicit validation is performed elsewhere.
2. **Flexible payload:** `OperationResult.data` is `Any`; callers need operation-specific knowledge to interpret it safely.
3. **Error object expectation:** code generally accesses errors as objects (for example, `result.error.error_message`). Passing a plain dictionary instead of `ErrorData` is incompatible with that access pattern. The current `add_action.py` has branches that do this.
4. **Date fields:** `DateData` declares `day`, `month`, `year`, and `week`; it does not declare combined `date` or `weekday` properties.
5. **Validation classes:** both validation result classes are defined in the same file. There is no separate `date_validation_result.py` module in this package.

## 9. Related documentation

- [Action layer](../action/README.md) — consumes `CommandResult` and returns operation results.
- [Models](../models/README.md) — returns `OperationResult` from task/page operations.
- [CLI parser](../ui/cli/parser/README.md) — creates parsed command data.
