import csv
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[1]
OUTPUT_DIR = ROOT_DIR / "data" / "heterogeneous" / "raw"


def write_csv(path: Path, rows: list[dict]) -> None:
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def generate_dataset(output_dir: Path) -> dict[str, int]:
    output_dir.mkdir(parents=True, exist_ok=True)

    assets = [
        {
            "asset_id": f"R-{101 + i}",
            "serial_number": f"SN-{5001 + i}",
            "manufacturer": manufacturer,
            "line_id": "LINE-101",
        }
        for i, manufacturer in enumerate(
            ["KUKA", "KUKA", "ABB", "ABB"]
        )
    ]

    operations = []
    telemetry_a = []
    telemetry_b = []
    defects = []

    start = datetime(2026, 11, 27, 8, tzinfo=timezone.utc)
    local_tz = timezone(timedelta(hours=1))

    for cycle in range(6):
        for index, asset in enumerate(assets):
            sequence = cycle * len(assets) + index + 1
            operation_id = f"W-{1000 + sequence}"
            timestamp = start + timedelta(
                minutes=5 * (sequence - 1)
            )

            weak_weld = cycle == 4 and index in (0, 2)

            current_a = (
                7700 if weak_weld
                else 8800 + 50 * (sequence % 5)
            )

            force_n = 3000 + 50 * (sequence % 3)

            operations.append({
                "operation_id": operation_id,
                "asset_id": asset["asset_id"],
                "component_id": f"C-{2000 + sequence}",
                "started_at": timestamp.isoformat(),
            })

            if index < 2:
                telemetry_a.append({
                    "measurement_id": f"A-{sequence:04d}",
                    "robot_id": asset["asset_id"],
                    "operation_ref": operation_id,
                    "timestamp": timestamp.isoformat(),
                    "current_ka": f"{current_a / 1000:.3f}",
                    "force_kn": f"{force_n / 1000:.3f}",
                })
            else:
                telemetry_b.append({
                    "event_id": f"B-{sequence:04d}",
                    "machine": {
                        "EQ_NR": f"RB{index + 1:03d}",
                        "serial": asset["serial_number"],
                    },
                    "job": operation_id,
                    "time": timestamp.astimezone(
                        local_tz
                    ).strftime("%d.%m.%Y %H:%M:%S %z"),
                    "signals": {
                        "I_ACT": None if sequence == 24 else current_a,
                        "F_ACT": force_n,
                    },
                    "units": {
                        "I_ACT": "A",
                        "F_ACT": "N",
                    },
                })

            if weak_weld:
                defects.append({
                    "defect_id": f"Q-{sequence:04d}",
                    "weld_reference": operation_id,
                    "defect_type": "Weak Weld",
                })

    telemetry_b.append(telemetry_b[0])

    telemetry_b.append({
        "event_id": "B-9999",
        "machine": {
            "EQ_NR": "RB999",
            "serial": None,
        },
        "job": "W-9999",
        "time": "27.11.2026 12:00:00 +0100",
        "signals": {
            "I_ACT": 8900,
            "F_ACT": 3100,
        },
        "units": {
            "I_ACT": "A",
            "F_ACT": "N",
        },
    })

    maintenance = [
        {
            "maintenance_id": "M-001",
            "equipment_number": "R-101",
            "timestamp": "2026-11-26T08:00:00+00:00",
            "activity": "Electrode change",
        },
        {
            "maintenance_id": "M-002",
            "equipment_number": "R-101",
            "timestamp": "2026-11-26T14:00:00+00:00",
            "activity": "Inspection",
        },
        {
            "maintenance_id": "M-003",
            "equipment_number": "RB003",
            "timestamp": "2026-11-26T09:00:00+00:00",
            "activity": "Electrode change",
        },
    ]

    specifications = [
        {
            "spec_id": "S-001",
            "parameter": "Welding current",
            "min_value": 8.5,
            "max_value": 9.5,
            "unit": "kA",
        },
        {
            "spec_id": "S-002",
            "parameter": "Electrode force",
            "min_value": 2.8,
            "max_value": 3.5,
            "unit": "kN",
        },
    ]

    csv_sources = {
        "asset_registry.csv": assets,
        "mes_operations.csv": operations,
        "telemetry_a.csv": telemetry_a,
        "maintenance.csv": maintenance,
        "quality_defects.csv": defects,
        "process_specifications.csv": specifications,
    }

    for filename, rows in csv_sources.items():
        write_csv(output_dir / filename, rows)

    with (output_dir / "telemetry_b.json").open(
        "w", encoding="utf-8"
    ) as file:
        json.dump(telemetry_b, file, indent=2)

    return {
        **{
            filename: len(rows)
            for filename, rows in csv_sources.items()
        },
        "telemetry_b.json": len(telemetry_b),
    }


def main() -> None:
    counts = generate_dataset(OUTPUT_DIR)

    for filename, count in counts.items():
        print(f"{filename}: {count} records")

    print(f"Total records: {sum(counts.values())}")
    print(f"Dataset saved to: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()