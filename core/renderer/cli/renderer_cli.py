import logging
from rich import print
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

console = Console()
logger = logging.getLogger(__name__)


def decision_renderer(action, result):

    if result.success is True:

        if "display" in action:

            if "analysis" in action:
                display_analysis(result.data)

            else:
                display_task_list(result.data)

        elif "help" in action:
            display_help()

        else:
            display_message(result.message)

    if result.error.error_boolean is True:
        logger.error(result.error.error_message)
        display_error(result.error.error_message)
    else:
        logger.info(result.message)


def welcome_message():
    print()
    print("[bold green]Welcome to Yugma CLI![/bold green]")
    print("Type [blue]help[/blue] to see available commands.")
    print()


def display_message(message):
    print()
    print(f"[green]{message}[/green]")
    print()


def display_task_list(taskpage):
    print()
    for task_page in taskpage:
        for task in task_page.data:
            print(f"- [blue]{task}[/blue]")
    print()


def display_analysis(message):
    print()
    for line in message:
        print(f"[yellow]{line['data']}[/yellow]")
    print()


def display_error(error_message):
    print()
    print(f"[red]Error: {error_message}[/red]")
    print()


def _help_table(title, rows):
    """Create a consistently styled Rich table for the help screen."""
    table = Table(title=title, show_lines=True)
    table.add_column("Command / syntax", style="cyan", no_wrap=True)
    table.add_column("Purpose", style="green")
    table.add_column("Example", style="yellow")
    for command, purpose, example in rows:
        table.add_row(command, purpose, example)
    console.print(table)


def display_help():
    """Display parser-aligned command syntax and common CLI flags."""
    console.print(
        Panel.fit(
            "[bold cyan]Yugma CLI Help[/bold cyan]\n"
            "[green]Task Management Commands[/green]\n"
            "Use quotes around names or task text containing spaces.",
            border_style="cyan"
        )
    )

    _help_table("Task Commands", [
        ("add / create -t <text>", "Create a task; optional --c, --p and status flags.",
         'add -t "Study Python" --c "Personal" --p high'),
        ("update -uid <id> -t <text>", "Update a task by user ID; -iid may be used instead.",
         'update -uid Y1 -t "Revise Python"'),
        ("remove / delete -uid <id>", "Remove a task; -iid may be used instead.",
         "remove -uid Y1"),
        ("mark-done -uid <id>", "Mark a task as completed; -iid may be used instead.",
         "mark-done -uid Y1"),
        ("mark-undone -uid <id>", "Mark a task as pending; -iid may be used instead.",
         "mark-undone -uid Y1"),
        ("priority -uid <id> --p <level>", "Set low, medium, or high priority; -iid may be used instead.",
         "priority -uid Y1 --p high"),
    ])

    _help_table("Page Commands", [
        ('page add "<name>" [--default]', "Create a page; optionally make it the default page.",
         'page add "Work" --default'),
        ('page remove "<name>"', "Remove a page.",
         'page remove "Work"'),
        ('page set-default "<name>"', "Choose the default page.",
         'page set-default "Personal"'),
    ])

    _help_table("Display Commands", [
        ("display [--all] [--c <page>]", "Display all tasks, optionally for one page.",
         'display --all --c "Work"'),
        ("display --done [--c <page>]", "Display completed tasks.",
         "display --done"),
        ("display --pending [--c <page>]", "Display pending tasks.",
         'display --pending --c "Study"'),
        ("display --analysis", "Request task completion analysis.",
         "display --analysis"),
        ("display --year <YYYY>", "Filter tasks by year.",
         "display --year 2026"),
        ("display --month <M> <YYYY>", "Filter tasks by month and year.",
         "display --month 12 2026"),
        ("display --week <W> <YYYY>", "Filter tasks by week and year.",
         "display --week 4 2026"),
        ("display --day <D> <M> <YYYY>", "Filter tasks by day, month, and year.",
         "display --day 25 12 2026"),
    ])

    _help_table("Common Flags", [
        ("-t <text>", "Task text (add and update).", 'add -t "Read a book"'),
        ("-uid <id> / -iid <id>", "Select a task by user-facing or internal ID.", "remove -uid Y1"),
        ("--c <page>", "Select a page/category where supported.", 'display --all --c "Work"'),
        ("--p <level>", "Priority: low, medium, or high.", "add -t Report --p medium"),
        ("--md / --mark-done", "Set status to completed (add/update).", "add -t Report --md"),
        ("--mu / --mark-undone", "Set status to pending (add/update).", "update -uid Y1 -t Report --mu"),
        ("--default / --d", "Make a newly added page the default page.", 'page add "Work" --default'),
    ])

    _help_table("Utility Commands", [
        ("help", "Show this help screen.", "help"),
        ("exit / bye", "Save and exit Yugma.", "exit"),
    ])

    console.print(
        Panel.fit(
            "[yellow]Implementation note:[/yellow] These entries describe command "
            "syntax accepted by the parser. Some commands currently have known "
            "downstream integration issues; see docs/commands.md for details.",
            border_style="yellow"
        )
    )


def display_exit():
    print()
    print("[bold green]Exiting....[/bold green]")
    print("[bold green]Saving data...[/bold green]")
    print("[bold green]Goodbye![/bold green]")
    print()
