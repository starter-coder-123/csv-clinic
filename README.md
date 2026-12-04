# CSV Clinic

A Python data-quality and CSV analysis toolkit.

## Features (Implemented)
- Read-only CSV loading with encoding fallback (`utf-8`, `utf-8-sig`, `latin-1`)
- Safe handling of empty, header-only, missing, and malformed CSV files
- Dataset profiling: row/column counts, duplicate row detection, column dtypes, missing-value counts/percentages, and unique counts
- Numeric statistical summaries (`mean`, `median`, `std`, `min`, `max`, `Q1`, `Q3`) with IQR and Z-score (`|z| > 3`) outlier detection
- Dataset Health Score (`0–100`, grade `A–F`) based on completeness (50 pts), uniqueness (30 pts), and numeric outlier rate (20 pts)
- Typer + Rich CLI (`csv-clinic <path>`)

## Installation

```bash
uv sync
```

## Usage

Inspect a CSV dataset without modifying the original file:

```bash
uv run csv-clinic path/to/data.csv
```

## Running Tests

```bash
uv run pytest
uv run ruff check .
```
