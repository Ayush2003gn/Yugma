# core/action

The middle layer. It takes a `CommandResult`, calls the right methods on the task collection and returns an `OperationResult`.

## Files
| File | Job |
|---|---|
| `action_manager.py` | Creates the shared `TaskPage`, routes commands, builds the prompt text, starts load and save |
| `page_action.py` | Add, remove, set default page |
| `add_action.py` | Add a task, then apply done and priority |
| `update_action.py` | Change text, then done and priority |
| `remove_action.py` | Delete a task |
| `mark_done_action.py`, `mark_undone_action.py` | Change status |
| `priority_action.py` | Change priority |
| `display_action.py` | Choose a view; also help, exit and invalid results |
| `storage_action.py` | Load all pages at start, save changed pages after each command |

## Common pattern
Task commands turn a UID into an IID, then ask `TaskPage` to act on it.

## Saving
`TaskPage.changed_pages` lists pages marked add, modify or remove. `storage_action` processes the list, then rewrites `manifest.json` with all page names. Loading stops with an error if a listed page has no file.

## Broken here
- `-iid`: the text ID is treated as a result object, so it crashes.
- `priority`: the parser sends `set-priority`, this code expects `priority`. Nothing is returned and the app crashes.
- Date views call a wrong method name or pass missing or wrongly typed values.
- Analysis passes an argument the model does not accept.
