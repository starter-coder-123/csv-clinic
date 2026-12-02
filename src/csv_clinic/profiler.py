from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from csv_clinic.loader import load_csv


@dataclass(slots=True)
class ColumnProfile:
    """Summary statistics for a single CSV column."""

    name: str
    dtype: str
    non_null_count: int
    missing_count: int
    missing_pct: float
    unique_count: int


@dataclass(slots=True)
class DatasetProfile:
    """Dataset-level profiling summary for a CSV file."""

    file_path: str
    encoding: str
    row_count: int
    column_count: int
    duplicate_rows: int
    columns: list[ColumnProfile]


def profile_dataframe(
    df: pd.DataFrame,
    file_path: str = "<memory>",
    encoding: str = "utf-8",
) -> DatasetProfile:
    """Compute structural, missing-value, and duplicate metrics for a DataFrame."""
    row_count = len(df)
    column_count = len(df.columns)
    duplicate_rows = int(df.duplicated().sum()) if row_count > 0 else 0

    columns: list[ColumnProfile] = []
    for col in df.columns:
        series = df[col]
        missing_count = int(series.isna().sum())
        non_null_count = row_count - missing_count
        missing_pct = (missing_count / row_count * 100.0) if row_count > 0 else 0.0
        unique_count = int(series.nunique(dropna=True))
        columns.append(
            ColumnProfile(
                name=str(col),
                dtype=str(series.dtype),
                non_null_count=non_null_count,
                missing_count=missing_count,
                missing_pct=round(missing_pct, 2),
                unique_count=unique_count,
            )
        )

    return DatasetProfile(
        file_path=file_path,
        encoding=encoding,
        row_count=row_count,
        column_count=column_count,
        duplicate_rows=duplicate_rows,
        columns=columns,
    )


def profile_csv(path: str | Path) -> DatasetProfile:
    """Load a CSV file read-only and return its DatasetProfile."""
    df, encoding = load_csv(path)
    return profile_dataframe(df, file_path=str(path), encoding=encoding)
