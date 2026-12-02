import json

import pandas as pd
import pytest

from src.data_loader import load_dataset, read_source


def test_csv_loading(tmp_path):
    path = tmp_path / "assets.csv"

    path.write_text(
        "asset_id,manufacturer\n"
        "000123,KUKA\n"
        "000124,\n",
        encoding="utf-8",
    )

    df = read_source(path)

    assert df.shape == (2, 2)
    assert df.loc[0, "asset_id"] == "000123"
    assert pd.isna(df.loc[1, "manufacturer"])


def test_nested_json_loading(tmp_path):
    path = tmp_path / "telemetry.json"

    records = [
        {
            "machine": {"EQ_NR": "RB003"},
            "signals": {"I_ACT": 8950},
        },
        {
            "machine": {"EQ_NR": "RB004"},
            "signals": {"I_ACT": None},
        },
    ]

    path.write_text(
        json.dumps(records),
        encoding="utf-8",
    )

    df = read_source(path)

    assert df.shape == (2, 2)
    assert df.loc[0, "machine.EQ_NR"] == "RB003"
    assert df.loc[0, "signals.I_ACT"] == "8950"
    assert pd.isna(df.loc[1, "signals.I_ACT"])


def test_mixed_format_dataset(tmp_path):
    (tmp_path / "assets.csv").write_text(
        "asset_id\nR-101\nR-102\n",
        encoding="utf-8",
    )

    (tmp_path / "telemetry.json").write_text(
        '[{"robot_id": "R-101", "current": 8.5}]',
        encoding="utf-8",
    )

    tables = load_dataset(tmp_path)

    assert set(tables) == {"assets", "telemetry"}
    assert len(tables["assets"]) == 2
    assert len(tables["telemetry"]) == 1


def test_nested_array_rejected(tmp_path):
    path = tmp_path / "telemetry.json"

    path.write_text(
        '[{"values": [1, 2, 3]}]',
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="Nested arrays"):
        read_source(path)


def test_duplicate_source_name_rejected(tmp_path):
    (tmp_path / "assets.csv").write_text(
        "id\nR-101\n",
        encoding="utf-8",
    )

    (tmp_path / "assets.json").write_text(
        '[{"id": "R-101"}]',
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="Duplicate source name"):
        load_dataset(tmp_path)