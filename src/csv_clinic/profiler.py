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
    zscore_outlier_count: int
    zscore_outlier_pct: float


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
    health_score: float
    health_grade: str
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
    mean_val = float(clean.mean())
    std = float(clean.std(ddof=1)) if len(clean) > 1 else 0.0
    if std > 0.0:
        zscore_outlier_count = int(((clean - mean_val).abs() / std > 3.0).sum())
    else:
        zscore_outlier_count = 0
    zscore_outlier_pct = round(zscore_outlier_count / len(clean) * 100.0, 2)

    return NumericStats(
        mean=round(mean_val, 4),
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
        zscore_outlier_count=zscore_outlier_count,
        zscore_outlier_pct=zscore_outlier_pct,
    )


def _compute_health_score(
    row_count: int,
    column_count: int,
    duplicate_rows: int,
    columns: list[ColumnProfile],
) -> tuple[float, str]:
    """Compute a 0-100 dataset health score and letter grade (A-F).

    Penalties:
    - Completeness: up to 50 pts based on missing-cell ratio.
    - Uniqueness: up to 30 pts based on duplicate-row ratio.
    - Numeric outliers (IQR): up to 20 pts based on mean outlier ratio.
    """
    if row_count == 0 or column_count == 0:
        return 0.0, "F"

    total_cells = row_count * column_count
    total_missing = sum(c.missing_count for c in columns)
    missing_penalty = 50.0 * (total_missing / total_cells)
    duplicate_penalty = 30.0 * (duplicate_rows / row_count)

    outlier_ratios = [c.stats.outlier_pct / 100.0 for c in columns if c.stats is not None]
    avg_outlier_ratio = sum(outlier_ratios) / len(outlier_ratios) if outlier_ratios else 0.0
    outlier_penalty = 20.0 * avg_outlier_ratio

    score = round(max(0.0, min(100.0, 100.0 - missing_penalty - duplicate_penalty - outlier_penalty)), 1)
    if score >= 90.0:
        grade = "A"
    elif score >= 80.0:
        grade = "B"
    elif score >= 70.0:
        grade = "C"
    elif score >= 60.0:
        grade = "D"
    else:
        grade = "F"
    return score, grade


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

    health_score, health_grade = _compute_health_score(
        row_count=row_count,
        column_count=column_count,
        duplicate_rows=duplicate_rows,
        columns=columns,
    )

    return DatasetProfile(
        file_path=file_path,
        encoding=encoding,
        row_count=row_count,
        column_count=column_count,
        duplicate_rows=duplicate_rows,
        health_score=health_score,
        health_grade=health_grade,
        columns=columns,
    )


def profile_csv(path: str | Path) -> DatasetProfile:
    """Load a CSV file read-only and return its DatasetProfile."""
    df, encoding = load_csv(path)
    return profile_dataframe(df, file_path=str(path), encoding=encoding)
