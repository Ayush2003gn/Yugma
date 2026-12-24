# core

All application code. `main.py` calls `core.manager.start()`, which starts the input loop.

## Contents
- `manager.py`: a one-function entry point.
- `__init__.py`: marks the folder as a Python package.
- Subfolders: `ui`, `action`, `models`, `storage`, `renderer`, `contracts`, `services`.

## Layering
The intended direction is: input, then action, then models. Storage and rendering sit at the edges. Two kinds of object carry information between them: `CommandResult` going in and `OperationResult` coming back.

One shortcut to know: `action` creates a single `TaskPage` object when it is imported. That object is the whole state of the running app.
