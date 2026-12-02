import json
from pathlib import Path

import pandas as pd


SUPPORTED_FORMATS = {".csv", ".json"}


def flatten_record(
    record: dict,
    prefix: str = "",
) -> dict:
    flattened = {}

    for key, value in record.items():
        if "." in key:
            raise ValueError(f"Unsupported field name: {key}")

        field = f"{prefix}.{key}" if prefix else key

        if isinstance(value, dict):
            flattened.update(flatten_record(value, field))
        elif isinstance(value, list):
            raise ValueError(f"Nested arrays are not supported: {field}")
        else:
            flattened[field] = (
                None if value is None else str(value)
            )

    return flattened


def read_source(file_path: Path) -> pd.DataFrame:
    suffix = file_path.suffix.lower()

    if suffix == ".csv":
        df = pd.read_csv(
            file_path,
            dtype="string",
            keep_default_na=False,
        )

    elif suffix == ".json":
        with file_path.open("r", encoding="utf-8") as file:
            records = json.load(file)

        if not isinstance(records, list) or not all(
            isinstance(record, dict) for record in records
        ):
            raise ValueError(
                f"Expected a JSON array of objects: {file_path.name}"
            )

        df = pd.DataFrame(
            [flatten_record(record) for record in records],
            dtype="string",
        )

    else:
        raise ValueError(f"Unsupported file format: {suffix}")

    return df.replace(r"^\s*$", pd.NA, regex=True)


def list_sources(data_dir: Path) -> list[Path]:
    files = sorted(
        path for path in data_dir.iterdir()
        if path.is_file()
        and path.suffix.lower() in SUPPORTED_FORMATS
    )

    if not files:
        raise FileNotFoundError(
            f"No supported source files found in {data_dir}"
        )

    names = set()

    for file in files:
        if file.stem in names:
            raise ValueError(f"Duplicate source name: {file.stem}")

        names.add(file.stem)

    return files


def load_dataset(data_dir: Path) -> dict[str, pd.DataFrame]:
    return {
        file.stem: read_source(file)
        for file in list_sources(data_dir)
    }