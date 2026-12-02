from __future__ import annotations

from pathlib import Path

import pandas as pd


class CSVLoadError(Exception):
    """Raised when a CSV file cannot be safely loaded."""


DEFAULT_ENCODINGS: tuple[str, ...] = ("utf-8", "utf-8-sig", "latin-1")


def load_csv(
    path: str | Path,
    encodings: tuple[str, ...] = DEFAULT_ENCODINGS,
) -> tuple[pd.DataFrame, str]:
    """Load a CSV file in read-only mode, trying common encodings.

    Never modifies the original file. Returns (dataframe, encoding_used).
    """
    file_path = Path(path)
    if not file_path.exists():
        raise CSVLoadError(f"File not found: {file_path}")
    if not file_path.is_file():
        raise CSVLoadError(f"Path is not a file: {file_path}")
    if file_path.stat().st_size == 0:
        raise CSVLoadError(f"CSV file is empty: {file_path}")

    last_decode_error: UnicodeDecodeError | None = None
    for encoding in encodings:
        try:
            df = pd.read_csv(file_path, encoding=encoding)
            return df, encoding
        except UnicodeDecodeError as exc:
            last_decode_error = exc
        except pd.errors.EmptyDataError as exc:
            raise CSVLoadError(f"CSV file contains no parseable data: {file_path}") from exc
        except pd.errors.ParserError as exc:
            raise CSVLoadError(f"Malformed CSV file '{file_path}': {exc}") from exc

    raise CSVLoadError(
        f"Unable to decode '{file_path}' with encodings {encodings}: {last_decode_error}"
    )
