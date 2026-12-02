import json

from src.generate_heterogeneous_data import generate_dataset


def test_dataset_generation(tmp_path):
    counts = generate_dataset(tmp_path)

    assert len(counts) == 7
    assert sum(counts.values()) == 61
    assert counts["asset_registry.csv"] == 4
    assert counts["mes_operations.csv"] == 24
    assert counts["telemetry_b.json"] == 14

    assert all(
        (tmp_path / filename).is_file()
        for filename in counts
    )


def test_reproducible_generation(tmp_path):
    first = tmp_path / "first"
    second = tmp_path / "second"

    counts = generate_dataset(first)
    generate_dataset(second)

    for filename in counts:
        assert (
            (first / filename).read_bytes()
            == (second / filename).read_bytes()
        )


def test_injected_data_quality_issues(tmp_path):
    generate_dataset(tmp_path)

    events = json.loads(
        (tmp_path / "telemetry_b.json").read_text(
            encoding="utf-8"
        )
    )

    ids = [event["event_id"] for event in events]

    assert len(ids) > len(set(ids))

    assert any(
        event["signals"]["I_ACT"] is None
        for event in events
    )

    assert any(
        event["machine"]["EQ_NR"] == "RB999"
        and event["job"] == "W-9999"
        for event in events
    )