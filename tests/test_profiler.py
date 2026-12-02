from __future__ import annotations

from pathlib import Path

import pytest
from typer.testing import CliRunner

from csv_clinic.cli import app
from csv_clinic.loader import CSVLoadError, load_csv
from csv_clinic.profiler import profile_csv


def test_profile_csv_basic_stats_and_duplicates(tmp_path: Path) -> None:
    csv_file = tmp_path / "sample.csv"
    csv_file.write_text(
        "name,age,city\nAlice,30,NYC\nBob,,LA\nAlice,30,NYC\n",
        encoding="utf-8",
    )
    original_bytes = csv_file.read_bytes()

    profile = profile_csv(csv_file)

    assert csv_file.read_bytes() == original_bytes
    assert profile.row_count == 3
    assert profile.column_count == 3
    assert profile.duplicate_rows == 1
    assert profile.encoding == "utf-8"

    age_col = next(c for c in profile.columns if c.name == "age")
    assert age_col.missing_count == 1
    assert age_col.non_null_count == 2
    assert age_col.missing_pct == pytest.approx(33.33, abs=0.01)


def test_profile_csv_header_only_has_zero_rows_and_no_div_by_zero(tmp_path: Path) -> None:
    csv_file = tmp_path / "header_only.csv"
    csv_file.write_text("id,value\n", encoding="utf-8")

    profile = profile_csv(csv_file)
    assert profile.row_count == 0
    assert profile.column_count == 2
    assert profile.duplicate_rows == 0
    assert all(col.missing_pct == 0.0 for col in profile.columns)


def test_load_csv_empty_file_raises(tmp_path: Path) -> None:
    csv_file = tmp_path / "empty.csv"
    csv_file.write_bytes(b"")

    with pytest.raises(CSVLoadError, match="empty"):
        load_csv(csv_file)


def test_load_csv_missing_file_raises(tmp_path: Path) -> None:
    with pytest.raises(CSVLoadError, match="File not found"):
        load_csv(tmp_path / "does_not_exist.csv")


def test_load_csv_latin1_fallback(tmp_path: Path) -> None:
    csv_file = tmp_path / "latin1.csv"
    csv_file.write_bytes("item,price\ncafé,4.50\n".encode("latin-1"))

    df, encoding = load_csv(csv_file)
    assert encoding == "latin-1"
    assert df.loc[0, "item"] == "café"


def test_load_csv_malformed_raises(tmp_path: Path) -> None:
    csv_file = tmp_path / "bad.csv"
    csv_file.write_text('a,b\n"unclosed quote,1\n2,3\n', encoding="utf-8")

    with pytest.raises(CSVLoadError, match="Malformed CSV"):
        load_csv(csv_file)


def test_cli_inspect_success_and_error(tmp_path: Path) -> None:
    csv_file = tmp_path / "data.csv"
    csv_file.write_text("col1,col2\n1,a\n2,\n", encoding="utf-8")

    runner = CliRunner()
    ok = runner.invoke(app, [str(csv_file)])
    assert ok.exit_code == 0
    assert "col1" in ok.stdout
    assert "50.00%" in ok.stdout

    missing = runner.invoke(app, [str(tmp_path / "nope.csv")])
    assert missing.exit_code == 1
    assert "Error:" in missing.stdout
