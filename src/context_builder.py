import argparse
import json
from pathlib import Path

from src.discovery import discover_schema
from src.profiling import profile_dataset


def build_context(
    profile: dict,
    discovery: dict,
    sample_limit: int = 2,
    reference_limit: int = 4,
    dependency_limit: int = 4,
) -> dict:
    if min(sample_limit, reference_limit, dependency_limit) < 0:
        raise ValueError("Context limits must be non-negative")

    tables = []

    for table in profile["tables"]:
        name = table["table_name"]

        columns = [
            {
                "name": column["column_name"],
                "type": column["data_type"],
                "unique_count": column["unique_count"],
                "null_count": column["null_count"],
                "samples": column["sample_values"][:sample_limit],
            }
            for column in table["columns"]
        ]

        references = sorted(
            (
                ref
                for ref in discovery["foreign_key_candidates"]
                if ref["source_table"] == name
            ),
            key=lambda ref: ref["evidence_score"],
            reverse=True,
        )

        dependencies = sorted(
            discovery["functional_dependencies"][name],
            key=lambda fd: (
                fd["repeated_determinant_groups"],
                fd["compared_rows"],
            ),
            reverse=True,
        )

        tables.append({
            "name": name,
            "source_file": table["source_file"],
            "row_count": table["row_count"],
            "columns": columns,
            "candidate_keys": discovery["unique_key_candidates"][name],
            "references": [
                {
                    "source_column": ref["source_column"],
                    "target_table": ref["target_table"],
                    "target_column": ref["target_column"],
                    "coverage": ref["coverage"],
                    "matched_values": ref["matched_distinct_values"],
                    "cardinality": ref["observed_cardinality"],
                    "evidence_score": ref["evidence_score"],
                }
                for ref in references[:reference_limit]
            ],
            "functional_dependencies": [
                {
                    "determinant": fd["determinant"],
                    "dependent": fd["dependent"],
                    "compared_rows": fd["compared_rows"],
                    "excluded_rows": fd["excluded_rows"],
                    "repeated_groups": fd["repeated_determinant_groups"],
                }
                for fd in dependencies[:dependency_limit]
            ],
            "omitted_references": max(
                0, len(references) - reference_limit
            ),
            "omitted_dependencies": max(
                0, len(dependencies) - dependency_limit
            ),
        })

    return {
        "table_count": profile["table_count"],
        "total_rows": profile["total_rows"],
        "tables": tables,
    }


def create_context(data_dir: Path) -> dict:
    profile = profile_dataset(data_dir)
    discovery = discover_schema(data_dir)

    return build_context(profile, discovery)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Build a compact ontology learning context."
    )

    parser.add_argument("--data-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)

    args = parser.parse_args()

    context = create_context(args.data_dir)

    args.output.parent.mkdir(parents=True, exist_ok=True)

    args.output.write_text(
        json.dumps(context, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    compact = json.dumps(
        context,
        ensure_ascii=False,
        separators=(",", ":"),
    )

    print(f"Tables: {context['table_count']}")
    print(f"Total rows: {context['total_rows']}")
    print(f"Compact context size: {len(compact)} characters")
    print(f"Context saved to: {args.output}")


if __name__ == "__main__":
    main()