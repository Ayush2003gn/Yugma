# core/models

The heart of the app: the objects that hold tasks in memory.

## Structure
`TaskPage` (all pages) holds many `TaskList` (one page), each holding many `Task`.

## task.py: Task
Fields: text, `iid`, `uid`, created date, modified date, priority (High, Medium, Low) and done. `to_dict()` produces the saved form (UID is left out). Printing shows: IID, UID, `√` or `x`, text, priority.

## tasklist.py: TaskList
One page. It numbers tasks `Y1`, `Y2`, and so on, and finds them by UID or IID. It can add, remove, edit, mark and prioritise tasks, filter them for display (all, done, pending, by date), and build a progress bar.

## taskpage.py: TaskPage
The collection of pages.
- Page names are matched ignoring capitals.
- Keeps the default page, used when `--c` is absent.
- Records changes in `changed_pages` so only those are saved.
- Loads saved data back with `import_category_data`.

## Broken here
- **Worst bug:** loading keeps dates as text. Saving expects date objects, so any change to a page with saved tasks crashes after a restart. The file keeps its old contents. Fix: convert both dates with `datetime.fromisoformat` in `import_category_data`.
- Viewing one page with `--c` returns an empty list.
- The default page is not saved.
