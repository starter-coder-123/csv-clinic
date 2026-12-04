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
        f"[bold]Duplicate rows:[/bold] {profile.duplicate_rows}  "
        f"[bold]Health Score:[/bold] {profile.health_score:.1f}/100 ({profile.health_grade})"
    )

    table = Table(title="Column Profile")
    table.add_column("Column", style="cyan")
    table.add_column("Dtype")
    table.add_column("Non-Null", justify="right")
    table.add_column("Missing", justify="right")
    table.add_column("Missing %", justify="right")
    table.add_column("Unique", justify="right")
    table.add_column("Outliers (IQR)", justify="right")

    for col in profile.columns:
        outlier_text = (
            f"{col.stats.outlier_count} ({col.stats.outlier_pct:.1f}%)"
            if col.stats is not None
            else "-"
        )
        table.add_row(
            col.name,
            col.dtype,
            str(col.non_null_count),
            str(col.missing_count),
            f"{col.missing_pct:.2f}%",
            str(col.unique_count),
            outlier_text,
        )
    console.print(table)

    numeric_cols = [c for c in profile.columns if c.stats is not None]
    if numeric_cols:
        num_table = Table(title="Numeric Summary")
        num_table.add_column("Column", style="cyan")
        num_table.add_column("Mean", justify="right")
        num_table.add_column("Median", justify="right")
        num_table.add_column("Std", justify="right")
        num_table.add_column("Min", justify="right")
        num_table.add_column("Max", justify="right")
        num_table.add_column("IQR Bounds", justify="right")
        num_table.add_column("Outliers (Z>3)", justify="right")
        for col in numeric_cols:
            assert col.stats is not None
            s = col.stats
            num_table.add_row(
                col.name,
                f"{s.mean:.2f}",
                f"{s.median:.2f}",
                f"{s.std:.2f}",
                f"{s.min:.2f}",
                f"{s.max:.2f}",
                f"[{s.lower_bound:.2f}, {s.upper_bound:.2f}]",
                f"{s.zscore_outlier_count} ({s.zscore_outlier_pct:.1f}%)",
            )
        console.print(num_table)
