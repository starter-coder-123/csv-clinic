from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from csv_clinic.loader import load_csv


@dataclass(slots=True)
class NumericStats:
    """Summary statistics and IQR outlier metrics for a numeric column."""

    mean: float
    median: float
    std: float
    min: float
    max: float
    q1: float
    q3: float
    iqr: float
    lower_bound: float
    upper_bound: float
    outlier_count: int
    outlier_pct: float


@dataclass(slots=True)
class ColumnProfile:
    """Summary statistics for a single CSV column."""

    name: str
    dtype: str
    non_null_count: int
    missing_count: int
    missing_pct: float
    unique_count: int
    stats: NumericStats | None = None


@dataclass(slots=True)
class DatasetProfile:
    """Dataset-level profiling summary for a CSV file."""

    file_path: str
    encoding: str
    row_count: int
    column_count: int
    duplicate_rows: int
    columns: list[ColumnProfile]


def _compute_numeric_stats(series: pd.Series) -> NumericStats | None:
    if not pd.api.types.is_numeric_dtype(series) or pd.api.types.is_bool_dtype(series):
        return None
    clean = series.dropna().astype(float)
    if clean.empty:
        return None

    q1 = float(clean.quantile(0.25))
    q3 = float(clean.quantile(0.75))
    iqr = q3 - q1
    lower = q1 - 1.5 * iqr
    upper = q3 + 1.5 * iqr
    outlier_count = int(((clean < lower) | (clean > upper)).sum())
    outlier_pct = round(outlier_count / len(clean) * 100.0, 2)
    std = float(clean.std(ddof=1)) if len(clean) > 1 else 0.0

    return NumericStats(
        mean=round(float(clean.mean()), 4),
        median=round(float(clean.median()), 4),
        std=round(std, 4),
        min=float(clean.min()),
        max=float(clean.max()),
        q1=round(q1, 4),
        q3=round(q3, 4),
        iqr=round(iqr, 4),
        lower_bound=round(lower, 4),
        upper_bound=round(upper, 4),
        outlier_count=outlier_count,
        outlier_pct=outlier_pct,
    )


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
                stats=_compute_numeric_stats(series),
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
