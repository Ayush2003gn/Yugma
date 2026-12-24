# tests

Automated checks, run with `pytest` from the main folder.

| File | Checks |
|---|---|
| `test_task.py` | Done, undone, priority, saved form |
| `test_taskpage.py` | Adding pages, duplicates, default page, adding tasks |
| `test_action_add.py` | Adding through the action layer |
| `test_action_remove.py` | Removing a task |
| `test_default_page.py` | Default page use |
| `test_page_changed.py` | Change tracking |
| `test_parser.py` | Parsing add and invalid input |
| `test_uid_resolution.py` | UID to IID |
| `test_storage_manager.py` | Creating a page file |

## Gaps
No test names suggest coverage of reloading saved data, `priority`, `-iid` or date views, where the serious bugs are. Add a save, restart, change test first.

These tests were not run while writing this guide. Check that storage tests do not touch your real data folder before running them.
