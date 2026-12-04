import pytest

from src.context_builder import build_context, create_context
from src.discovery import discover_schema
from src.profiling import profile_dataset


@pytest.fixture
def dataset(tmp_path):
    (tmp_path / "assets.csv").write_text(
        "asset_id,manufacturer\n"
        "R1,KUKA\n"
        "R2,ABB\n"
        "R3,KUKA\n",
        encoding="utf-8",
    )

    (tmp_path / "operations.json").write_text(
        '[{"asset_ref": "R1", "job": "J1"},'
        '{"asset_ref": "R1", "job": "J2"},'
        '{"asset_ref": "R2", "job": "J3"}]',
        encoding="utf-8",
    )

    return tmp_path


def test_context_creation(dataset):
    context = create_context(dataset)

    assert context["table_count"] == 2
    assert context["total_rows"] == 6

    assert {
        table["name"] for table in context["tables"]
    } == {"assets", "operations"}


def test_sample_limit(dataset):
    profile = profile_dataset(dataset)
    discovery = discover_schema(dataset)

    context = build_context(
        profile,
        discovery,
        sample_limit=1,
    )

    assert all(
        len(column["samples"]) <= 1
        for table in context["tables"]
        for column in table["columns"]
    )


def test_reference_preservation(dataset):
    context = create_context(dataset)

    operations = next(
        table for table in context["tables"]
        if table["name"] == "operations"
    )

    assert any(
        ref["source_column"] == "asset_ref"
        and ref["target_table"] == "assets"
        and ref["target_column"] == "asset_id"
        for ref in operations["references"]
    )


def test_reference_limit(dataset):
    profile = profile_dataset(dataset)
    discovery = discover_schema(dataset)

    context = build_context(
        profile,
        discovery,
        reference_limit=0,
    )

    operations = next(
        table for table in context["tables"]
        if table["name"] == "operations"
    )

    assert operations["references"] == []
    assert operations["omitted_references"] >= 1