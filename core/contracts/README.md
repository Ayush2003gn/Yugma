# core/contracts

Small data classes (no logic) so that layers pass information in a fixed shape.

| File | Class | Meaning |
|---|---|---|
| `command_result.py` | `CommandResult` | What the user asked: command, action, page, IDs, text, date, flags, error |
| `operation_result.py` | `OperationResult` | What happened: success, message, data, error |
| `error_data.py` | `ErrorData` | Error yes/no, message, code |
| `flags_data.py` | `FlagsData` | Priority, status, default |
| `date_data.py` | `DateData` | Day, month, year, week |
| `validation_result.py` | `ValidationResult`, `DateValidationResult` | Outcome of checking an input |

## Note
The classes do not enforce types. `add_action` sometimes puts a plain dictionary where `ErrorData` is expected, which would fail when printed.
