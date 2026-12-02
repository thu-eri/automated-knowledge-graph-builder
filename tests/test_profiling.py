import pandas as pd

from src.profiling import profile_column, profile_dataset, profile_table


def test_candidate_key_detection():
    series = pd.Series(
        ["A-001", "A-002", "A-003"],
        name="asset_id",
        dtype="string",
    )

    profile = profile_column(series)

    assert profile["is_candidate_key"] is True
    assert profile["uniqueness_ratio"] == 1.0
    assert profile["unique_count"] == 3


def test_duplicate_values():
    series = pd.Series(
        ["KUKA", "KUKA", "ABB"],
        name="manufacturer",
        dtype="string",
    )

    profile = profile_column(series)

    assert profile["is_candidate_key"] is False
    assert profile["unique_count"] == 2
    assert profile["uniqueness_ratio"] == 0.6667


def test_missing_values():
    series = pd.Series(
        ["A-001", None, "A-003"],
        name="asset_id",
        dtype="string",
    )

    profile = profile_column(series)

    assert profile["null_count"] == 1
    assert profile["null_ratio"] == 0.3333
    assert profile["is_candidate_key"] is False


def test_numeric_type_detection():
    series = pd.Series(
        ["8.5", "9.1", "7.8"],
        name="current",
        dtype="string",
    )

    profile = profile_column(series)

    assert profile["data_type"] == "float"


def test_leading_zero_preservation(tmp_path):
    file_path = tmp_path / "materials.csv"

    file_path.write_text(
        "material_id\n000123\n000124\n",
        encoding="utf-8",
    )

    profile = profile_table(file_path)
    column = profile["columns"][0]

    assert column["data_type"] == "string"
    assert column["sample_values"] == ["000123", "000124"]


def test_datetime_detection():
    series = pd.Series(
        ["2026-11-27T08:25:00Z", "2026-11-27T08:30:00Z"],
        name="timestamp",
        dtype="string",
    )

    profile = profile_column(series)

    assert profile["data_type"] == "datetime"


def test_single_row_is_not_candidate_key():
    series = pd.Series(
        ["A-001"],
        name="asset_id",
        dtype="string",
    )

    profile = profile_column(series)

    assert profile["is_candidate_key"] is False


def test_dataset_profiling(tmp_path):
    file_path = tmp_path / "assets.csv"

    file_path.write_text(
        "asset_id,type\nA-001,Robot\nA-002,Sensor\n",
        encoding="utf-8",
    )

    profile = profile_dataset(tmp_path)

    assert profile["table_count"] == 1
    assert profile["total_rows"] == 2
    assert profile["total_columns"] == 2