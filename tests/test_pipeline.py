import json

from src.analyze_dataset import analyze_dataset
from src.discovery import discover_schema
from src.generate_heterogeneous_data import generate_dataset
from src.profiling import profile_dataset


def test_heterogeneous_profiling(tmp_path):
    generate_dataset(tmp_path)

    profile = profile_dataset(tmp_path)

    assert profile["table_count"] == 7
    assert profile["total_rows"] == 61
    assert profile["total_columns"] == 35

    telemetry = next(
        table for table in profile["tables"]
        if table["table_name"] == "telemetry_b"
    )

    assert telemetry["source_file"] == "telemetry_b.json"
    assert telemetry["row_count"] == 14

    columns = {
        column["column_name"]
        for column in telemetry["columns"]
    }

    assert "machine.EQ_NR" in columns
    assert "signals.I_ACT" in columns


def test_cross_format_discovery(tmp_path):
    generate_dataset(tmp_path)

    result = discover_schema(tmp_path)

    reference = next(
        ref for ref in result["foreign_key_candidates"]
        if ref["source_table"] == "telemetry_b"
        and ref["source_column"] == "machine.serial"
        and ref["target_table"] == "asset_registry"
        and ref["target_column"] == "serial_number"
    )

    assert reference["coverage"] == 1.0
    assert reference["matched_distinct_values"] == 2
    assert reference["source_null_count"] == 1
    assert reference["name_match"] is False


def test_analysis_pipeline(tmp_path):
    data_dir = tmp_path / "raw"
    output_dir = tmp_path / "outputs"

    generate_dataset(data_dir)
    analyze_dataset(data_dir, output_dir)

    profile = json.loads(
        (output_dir / "data_profile.json").read_text(
            encoding="utf-8"
        )
    )

    schema = json.loads(
        (output_dir / "schema_discovery.json").read_text(
            encoding="utf-8"
        )
    )

    assert profile["table_count"] == 7
    assert "telemetry_b" in schema["unique_key_candidates"]
    assert schema["foreign_key_candidates"]
    assert "functional_dependencies" in schema