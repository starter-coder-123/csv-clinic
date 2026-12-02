from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer
from rich.console import Console
from rich.table import Table

from csv_clinic.loader import CSVLoadError
from csv_clinic.profiler import profile_csv

app = typer.Typer(help="Inspect and diagnose CSV dataset quality.")
console = Console()


@app.command("inspect")
def inspect_csv(
    path: Annotated[Path, typer.Argument(help="Path to the CSV file to inspect.")],
) -> None:
    """Profile a CSV file without modifying it."""
    try:
        profile = profile_csv(path)
    except CSVLoadError as exc:
        console.print(f"[red]Error:[/red] {exc}")
        raise typer.Exit(code=1) from exc

    console.print(
        f"[bold]File:[/bold] {profile.file_path}  "
        f"[bold]Encoding:[/bold] {profile.encoding}  "
        f"[bold]Rows:[/bold] {profile.row_count}  "
        f"[bold]Columns:[/bold] {profile.column_count}  "
        f"[bold]Duplicate rows:[/bold] {profile.duplicate_rows}"
    )

    table = Table(title="Column Profile")
    table.add_column("Column", style="cyan")
    table.add_column("Dtype")
    table.add_column("Non-Null", justify="right")
    table.add_column("Missing", justify="right")
    table.add_column("Missing %", justify="right")
    table.add_column("Unique", justify="right")

    for col in profile.columns:
        table.add_row(
            col.name,
            col.dtype,
            str(col.non_null_count),
            str(col.missing_count),
            f"{col.missing_pct:.2f}%",
            str(col.unique_count),
        )
    console.print(table)
