from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest
from typer.testing import CliRunner

from csv_clinic.cli import app
from csv_clinic.loader import CSVLoadError, load_csv
from csv_clinic.profiler import profile_csv, profile_dataframe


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


def test_numeric_stats_and_iqr_outlier_detection(tmp_path: Path) -> None:
    csv_file = tmp_path / "outliers.csv"
    csv_file.write_text(
        "label,score\na,10\nb,11\nc,12\nd,13\ne,14\nf,100\n",
        encoding="utf-8",
    )
    profile = profile_csv(csv_file)

    label_col = next(c for c in profile.columns if c.name == "label")
    assert label_col.stats is None

    score_col = next(c for c in profile.columns if c.name == "score")
    assert score_col.stats is not None
    assert score_col.stats.min == 10.0
    assert score_col.stats.max == 100.0
    assert score_col.stats.outlier_count == 1
    assert score_col.stats.outlier_pct == pytest.approx(16.67, abs=0.01)

    runner = CliRunner()
    res = runner.invoke(app, [str(csv_file)])
    assert res.exit_code == 0
    assert "Numeric Summary" in res.stdout
    assert "1 (16.7%)" in res.stdout


def test_numeric_stats_edge_cases() -> None:
    df = pd.DataFrame(
        {
            "single": [42.0, None],
            "all_nan": pd.Series([None, None], dtype="float64"),
            "flag": [True, False],
        }
    )
    profile = profile_dataframe(df)
    by_name = {c.name: c for c in profile.columns}

    assert by_name["single"].stats is not None
    assert by_name["single"].stats.std == 0.0
    assert by_name["single"].stats.outlier_count == 0
    assert by_name["single"].stats.zscore_outlier_count == 0
    assert by_name["all_nan"].stats is None
    assert by_name["flag"].stats is None


def test_zscore_outliers_and_health_score() -> None:
    clean_df = pd.DataFrame({"id": [1, 2, 3, 4], "val": [10.0, 11.0, 12.0, 13.0]})
    clean_profile = profile_dataframe(clean_df)
    assert clean_profile.health_score == 100.0
    assert clean_profile.health_grade == "A"

    # 14 normal values + 1 extreme outlier -> |z| > 3
    extreme_df = pd.DataFrame(
        {"val": [10.0] * 14 + [1000.0]}
    )
    extreme_profile = profile_dataframe(extreme_df)
    val_stats = extreme_profile.columns[0].stats
    assert val_stats is not None
    assert val_stats.zscore_outlier_count == 1
    assert val_stats.zscore_outlier_pct == pytest.approx(6.67, abs=0.01)

    empty_df = pd.DataFrame(columns=["a", "b"])
    empty_profile = profile_dataframe(empty_df)
    assert empty_profile.health_score == 0.0
    assert empty_profile.health_grade == "F"
