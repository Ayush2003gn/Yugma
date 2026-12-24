# core/ui/cli

The interactive terminal session.

## loop.py
`start_up_loop()` does this:
1. Loads saved pages and prints a welcome (and any load error).
2. Shows a prompt such as `Yugma/root/Work/- >`, where `Work` is the default page.
3. Parses each line and ignores blank ones.
4. On `exit` or `bye`, saves and stops.
5. Otherwise runs the action, prints the result and saves.

Ctrl+C saves and quits. Ctrl+D and unclosed quotes are not handled and crash.

## parser/
Turns the typed text into a command. See its own guide.
