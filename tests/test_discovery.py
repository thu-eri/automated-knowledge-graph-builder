import pandas as pd

from src.discovery import (
    calculate_evidence_score,
    discover_functional_dependencies,
    discover_references,
    discover_schema,
    discover_unique_keys,
)


def test_composite_key():
    df = pd.DataFrame({
        "robot_id": ["R1", "R1", "R2", "R2"],
        "timestamp": ["08:00", "08:05", "08:00", "08:05"],
    })

    assert discover_unique_keys(df) == [["robot_id", "timestamp"]]


def test_key_minimality():
    df = pd.DataFrame({
        "id": ["A", "B"],
        "type": ["Robot", "Robot"],
    })

    assert discover_unique_keys(df) == [["id"]]


def test_null_key_rejected():
    df = pd.DataFrame({
        "id": ["A", None],
        "type": ["Robot", "Robot"],
    })

    assert discover_unique_keys(df) == []


def test_cross_table_reference(tmp_path):
    (tmp_path / "equipment.csv").write_text(
        "id\nR1\nR2\n",
        encoding="utf-8",
    )

    (tmp_path / "operations.csv").write_text(
        "asset_ref\nR1\nR1\nR2\n",
        encoding="utf-8",
    )

    result = discover_schema(tmp_path)
    refs = result["foreign_key_candidates"]

    assert len(refs) == 1
    assert refs[0]["source_column"] == "asset_ref"
    assert refs[0]["target_column"] == "id"
    assert refs[0]["matched_distinct_values"] == 2
    assert refs[0]["name_match"] is False


def test_unmatched_reference_rejected():
    tables = {
        "equipment": pd.DataFrame({
            "id": ["R1", "R2"],
        }),
        "operations": pd.DataFrame({
            "asset_ref": ["R1", "R3", "R1"],
        }),
    }

    keys = {
        name: discover_unique_keys(df)
        for name, df in tables.items()
    }

    assert discover_references(tables, keys) == []

def test_functional_dependency():
    df = pd.DataFrame({
        "robot_id": ["R1", "R1", "R2", "R2"],
        "manufacturer": ["KUKA", "KUKA", "ABB", "ABB"],
    })

    dependencies = discover_functional_dependencies(df)

    assert any(
        item["determinant"] == "robot_id"
        and item["dependent"] == "manufacturer"
        for item in dependencies
    )


def test_conflicting_dependency_rejected():
    df = pd.DataFrame({
        "robot_id": ["R1", "R1", "R2", "R2"],
        "manufacturer": ["KUKA", "FANUC", "ABB", "ABB"],
    })

    dependencies = discover_functional_dependencies(df)

    assert not any(
        item["determinant"] == "robot_id"
        and item["dependent"] == "manufacturer"
        for item in dependencies
    )


def test_unique_determinant_excluded():
    df = pd.DataFrame({
        "id": ["A", "B", "C"],
        "value": ["X", "Y", "Z"],
    })

    assert discover_functional_dependencies(df) == []


def test_constant_dependency_excluded():
    df = pd.DataFrame({
        "robot_id": ["R1", "R1", "R2", "R2"],
        "manufacturer": ["KUKA", "KUKA", "KUKA", "KUKA"],
    })

    assert discover_functional_dependencies(df) == []


def test_dependency_with_missing_values():
    df = pd.DataFrame({
        "robot_id": ["R1", "R1", "R2", "R2", None],
        "manufacturer": ["KUKA", "KUKA", "ABB", "ABB", "FANUC"],
    })

    dependencies = discover_functional_dependencies(df)

    dependency = next(
        item for item in dependencies
        if item["determinant"] == "robot_id"
        and item["dependent"] == "manufacturer"
    )

    assert dependency["compared_rows"] == 4
    assert dependency["excluded_rows"] == 1
    assert dependency["repeated_determinant_groups"] == 2


def test_dependency_schema_integration(tmp_path):
    (tmp_path / "assets.csv").write_text(
        "robot_id,manufacturer\n"
        "R1,KUKA\nR1,KUKA\nR2,ABB\nR2,ABB\n",
        encoding="utf-8",
    )

    result = discover_schema(tmp_path)

    assert any(
        item["determinant"] == "robot_id"
        and item["dependent"] == "manufacturer"
        for item in result["functional_dependencies"]["assets"]
    ) 

def test_evidence_score():
    score = calculate_evidence_score(
        coverage=1.0,
        matched_values=10,
        repeated_references=True,
        name_match=True,
    )

    assert score == 1.0


def test_partial_reference():
    tables = {
        "equipment": pd.DataFrame({
            "robot_id": ["R1", "R2", "R3", "R4"],
        }),
        "operations": pd.DataFrame({
            "asset_ref": ["R1", "R1", "R2", "R3", "R4", "R9"],
        }),
    }

    keys = {
        name: discover_unique_keys(df)
        for name, df in tables.items()
    }

    references = discover_references(
        tables,
        keys,
        min_coverage=0.8,
    )

    assert len(references) == 1

    reference = references[0]

    assert reference["coverage"] == 0.8
    assert reference["is_exact"] is False
    assert reference["unmatched_samples"] == ["R9"]
    assert reference["row_coverage"] == 0.8333


def test_many_to_one_cardinality():
    tables = {
        "equipment": pd.DataFrame({
            "robot_id": ["R1", "R2"],
        }),
        "operations": pd.DataFrame({
            "asset_ref": ["R1", "R1", "R2"],
        }),
    }

    keys = {
        name: discover_unique_keys(df)
        for name, df in tables.items()
    }

    reference = discover_references(tables, keys)[0]

    assert reference["observed_cardinality"] == "many-to-one"


def test_reference_with_missing_values():
    tables = {
        "equipment": pd.DataFrame({
            "robot_id": ["R1", "R2"],
        }),
        "operations": pd.DataFrame({
            "asset_ref": ["R1", "R1", "R2", None],
        }),
    }

    keys = {
        name: discover_unique_keys(df)
        for name, df in tables.items()
    }

    reference = discover_references(tables, keys)[0]

    assert reference["source_null_count"] == 1
    assert reference["coverage"] == 1.0
    assert reference["matched_rows"] == 3


def test_reference_ranking():
    tables = {
        "equipment": pd.DataFrame({
            "robot_id": ["R1", "R2", "R3"],
        }),
        "operations": pd.DataFrame({
            "robot_id": ["R1", "R1", "R2", "R3"],
            "asset_ref": ["R1", "R1", "R2", "R3"],
        }),
    }

    keys = {
        name: discover_unique_keys(df)
        for name, df in tables.items()
    }

    references = discover_references(tables, keys)

    assert len(references) == 2
    assert references[0]["source_column"] == "robot_id"
    assert references[0]["evidence_score"] > references[1]["evidence_score"]