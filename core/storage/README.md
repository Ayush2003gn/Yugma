# core/storage

Saves tasks as JSON files.

## Files
| File | Job |
|---|---|
| `path_manager.py` | Where files are; creates and deletes them |
| `json_storage.py` | Reads, writes and validates JSON |
| `manager.py` | Load, save, create and delete pages; read and write the manifest |

This folder has no `__init__.py`, unlike its neighbours.

## On disk
- `data/<page>_data.json`: a list of tasks for one page. Spaces in the name become `_`.
- `data/manifest.json`: the list of page names.

A task looks like:

    {"iid": "...", "Task": "Study", "Done": false,
     "Date Created": "2026-12-24T10:00:00",
     "Date Modified": "2026-12-24T10:00:00", "Priority": "Medium"}

## Risks
- `_` is turned back into a space on loading, so names with `_` break.
- `/` creates a subfolder that is never loaded, which stops all pages loading.
- `..` can write outside the data folder.
- A damaged file is read as an empty page, then overwritten on the next save to it.

Back up `data/` before experimenting.
