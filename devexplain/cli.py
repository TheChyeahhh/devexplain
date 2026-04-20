from __future__ import annotations

import os
import sys
import click
from rich.console import Console
from rich.panel import Panel
from rich.markdown import Markdown
from rich.rule import Rule
from dotenv import load_dotenv

from .detector import detect_type, build_prompt, TYPE_LABELS
from .ai import explain

load_dotenv()
console = Console()

VALID_TYPES = ["regex", "sql", "env", "cron", "json", "yaml", "code"]


@click.command()
@click.argument("value", required=False)
@click.option(
    "--type", "-t", "input_type",
    type=click.Choice(VALID_TYPES, case_sensitive=False),
    default=None,
    help="Force a specific input type instead of auto-detecting.",
)
@click.option(
    "--backend", "-b",
    default=None,
    type=click.Choice(["claude", "openai"], case_sensitive=False),
    help="AI backend to use. Defaults to AI_BACKEND env var or claude.",
)
def main(value: str | None, input_type: str | None, backend: str | None) -> None:
    """Explain any regex, SQL, .env, cron, JSON, or YAML instantly.

    \b
    Auto-detects the type — just pass it in:

      devexplain '/^[a-z0-9._%+-]+@[a-z0-9.-]+\\.[a-z]{2,}$/'
      devexplain "SELECT name, COUNT(*) FROM users GROUP BY name"
      devexplain "DATABASE_URL=postgresql://user:pass@localhost/db"
      devexplain "0 */6 * * *"
      devexplain '{"status": 200, "data": []}'

    Or pipe it in:

      cat config.env | devexplain
      cat query.sql | devexplain
    """
    selected_backend = backend or os.getenv("AI_BACKEND", "claude").lower()

    # Get input from argument, pipe, or interactive
    if value:
        raw = value
    elif not sys.stdin.isatty():
        raw = sys.stdin.read().strip()
    else:
        console.print()
        console.print(Panel(
            "[bold]Paste your regex, SQL, .env, cron, JSON, or YAML below.[/bold]\n\n"
            "Press [bold cyan]Ctrl+D[/bold cyan] (Mac/Linux) or "
            "[bold cyan]Ctrl+Z + Enter[/bold cyan] (Windows) when done.",
            border_style="dim",
            padding=(1, 2),
        ))
        console.print()
        lines = []
        try:
            while True:
                lines.append(input())
        except EOFError:
            pass
        raw = "\n".join(lines).strip()

    if not raw:
        console.print("[bold red]Error:[/bold red] No input provided.")
        sys.exit(1)

    detected = input_type or detect_type(raw)
    label = TYPE_LABELS.get(detected, detected)
    prompt = build_prompt(raw, detected)

    console.print()
    console.print(Rule("[dim]devexplain[/dim]"))
    console.print(f"  [dim]Detected type:[/dim] {label}")
    console.print(f"  [dim]Backend:[/dim]       {selected_backend}")
    console.print()

    with console.status("[bold green]Explaining...[/bold green]"):
        try:
            result = explain(prompt, selected_backend)
        except ValueError as e:
            console.print(f"[bold red]Error:[/bold red] {e}")
            sys.exit(1)
        except Exception as e:
            console.print(f"[bold red]Unexpected error:[/bold red] {e}")
            sys.exit(1)

    console.print(
        Panel(
            Markdown(result),
            title=f"[bold cyan]{label} Explained[/bold cyan]",
            border_style="cyan",
            padding=(1, 2),
        )
    )
    console.print()


if __name__ == "__main__":
    main()
