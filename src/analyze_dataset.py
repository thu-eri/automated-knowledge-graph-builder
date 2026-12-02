import argparse
import json
from pathlib import Path

from src.discovery import discover_schema
from src.profiling import profile_dataset


def analyze_dataset(data_dir: Path, output_dir: Path) -> None:
    profile = profile_dataset(data_dir)
    schema = discover_schema(data_dir)

    output_dir.mkdir(parents=True, exist_ok=True)

    artifacts = {
        "data_profile.json": profile,
        "schema_discovery.json": schema,
    }

    for filename, result in artifacts.items():
        path = output_dir / filename

        with path.open("w", encoding="utf-8") as file:
            json.dump(result, file, indent=2, ensure_ascii=False)

    key_count = sum(
        len(keys)
        for keys in schema["unique_key_candidates"].values()
    )

    dependency_count = sum(
        len(dependencies)
        for dependencies in schema["functional_dependencies"].values()
    )

    print(f"Dataset: {data_dir}")
    print(f"Tables: {profile['table_count']}")
    print(f"Records: {profile['total_rows']}")
    print(f"Columns: {profile['total_columns']}")
    print(f"Key candidates: {key_count}")
    print(f"Reference candidates: {len(schema['foreign_key_candidates'])}")
    print(f"Functional dependencies: {dependency_count}")
    print(f"Results saved to: {output_dir}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Profile a dataset and discover schema relationships."
    )

    parser.add_argument("data_dir", type=Path)
    parser.add_argument("--output-dir", type=Path, required=True)

    args = parser.parse_args()

    analyze_dataset(args.data_dir, args.output_dir)


if __name__ == "__main__":
    main()