import json
from itertools import combinations
from pathlib import Path

import pandas as pd

from src.profiling import DATA_DIR, OUTPUT_DIR, read_table


def discover_unique_keys(df: pd.DataFrame) -> list[list[str]]:
    if len(df) < 2:
        return []

    keys = []

    for width in (1, 2):
        for columns in combinations(df.columns, width):
            if any(set(key).issubset(columns) for key in keys):
                continue

            values = df[list(columns)]

            if values.isna().any().any():
                continue

            if not values.duplicated().any():
                keys.append(list(columns))

    return keys

def calculate_evidence_score(
    coverage: float,
    matched_values: int,
    repeated_references: bool,
    name_match: bool,
) -> float:
    support = min(matched_values / 5, 1.0)

    score = (
        0.55 * coverage
        + 0.20 * support
        + 0.15 * repeated_references
        + 0.10 * name_match
    )

    return round(score, 4)

def discover_references(
    tables: dict[str, pd.DataFrame],
    keys: dict[str, list[list[str]]],
    min_coverage: float = 1.0,
) -> list[dict]:
    if not 0 < min_coverage <= 1:
        raise ValueError("min_coverage must be between 0 and 1")

    references = []

    for target_name, target in tables.items():
        for key in keys[target_name]:
            if len(key) != 1:
                continue

            target_column = key[0]
            target_values = set(target[target_column].dropna())

            for source_name, source in tables.items():
                if source_name == target_name:
                    continue

                for source_column in source.columns:
                    source_non_null = source[source_column].dropna()
                    source_values = set(source_non_null)

                    if not source_values:
                        continue

                    matched_values = source_values & target_values
                    unmatched_values = source_values - target_values

                    coverage = len(matched_values) / len(source_values)

                    if coverage < min_coverage:
                        continue

                    matched_rows = int(
                        source_non_null.isin(target_values).sum()
                    )

                    repeated_references = (
                        matched_rows > len(matched_values)
                    )

                    name_match = source_column == target_column

                    evidence_score = calculate_evidence_score(
                        coverage=coverage,
                        matched_values=len(matched_values),
                        repeated_references=repeated_references,
                        name_match=name_match,
                    )

                    references.append({
                        "source_table": source_name,
                        "source_column": source_column,
                        "target_table": target_name,
                        "target_column": target_column,
                        "matched_distinct_values": len(matched_values),
                        "source_distinct_values": len(source_values),
                        "target_distinct_values": len(target_values),
                        "matched_rows": matched_rows,
                        "source_null_count": int(
                            source[source_column].isna().sum()
                        ),
                        "coverage": round(coverage, 4),
                        "row_coverage": round(
                            matched_rows / len(source_non_null), 4
                        ),
                        "unmatched_distinct_values": len(unmatched_values),
                        "unmatched_samples": sorted(unmatched_values)[:5],
                        "name_match": name_match,
                        "is_exact": coverage == 1.0,
                        "observed_cardinality": (
                            "many-to-one"
                            if repeated_references
                            else "one-to-one"
                        ),
                        "evidence_score": evidence_score,
                    })

    return sorted(
        references,
        key=lambda ref: ref["evidence_score"],
        reverse=True,
    )

def discover_functional_dependencies(
    df: pd.DataFrame,
) -> list[dict]:
    dependencies = []

    for determinant in df.columns:
        for dependent in df.columns:
            if determinant == dependent:
                continue

            pairs = df[[determinant, dependent]].dropna()

            counts = pairs[determinant].value_counts()
            repeated_groups = int((counts > 1).sum())

            if len(counts) < 2 or repeated_groups == 0:
                continue

            if pairs[dependent].nunique() < 2:
                continue

            distinct_per_group = (
                pairs.groupby(determinant, sort=False)[dependent]
                .nunique()
            )

            if (distinct_per_group > 1).any():
                continue

            dependencies.append({
                "determinant": determinant,
                "dependent": dependent,
                "compared_rows": len(pairs),
                "excluded_rows": len(df) - len(pairs),
                "determinant_distinct_values": len(counts),
                "repeated_determinant_groups": repeated_groups,
            })

    return dependencies

def discover_schema(data_dir: Path) -> dict:
    files = sorted(data_dir.glob("*.csv"))

    if not files:
        raise FileNotFoundError(f"No CSV files found in {data_dir}")

    tables = {
        file.stem: read_table(file)
        for file in files
    }

    keys = {
        name: discover_unique_keys(df)
        for name, df in tables.items()
    }

    dependencies = {
        name: discover_functional_dependencies(df)
        for name, df in tables.items()
    }

    return {
        "unique_key_candidates": keys,
        "foreign_key_candidates": discover_references(
            tables,
            keys,
            min_coverage=0.8,
        ),
        "functional_dependencies": dependencies,
    }

def main() -> None:
    result = discover_schema(DATA_DIR)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    output_path = OUTPUT_DIR / "schema_discovery.json"

    with output_path.open("w", encoding="utf-8") as file:
        json.dump(result, file, indent=2, ensure_ascii=False)

    print("Unique key candidates:\n")

    for table, keys in result["unique_key_candidates"].items():
        print(f"{table}: {keys}")

    print("\nForeign key candidates:")

    for ref in result["foreign_key_candidates"]:
        print(
            f"  {ref['source_table']}.{ref['source_column']} -> "
            f"{ref['target_table']}.{ref['target_column']} "
            f"({ref['matched_distinct_values']} distinct values)"
        )

    print("\nFunctional dependencies:")

    for table, dependencies in result["functional_dependencies"].items():
        print(f"\n{table}:")

        for dependency in dependencies:
            print(
                f"  {dependency['determinant']} -> "
                f"{dependency['dependent']} "
                f"({dependency['compared_rows']} rows)"
            )

    total_dependencies = sum(
        len(dependencies)
        for dependencies in result["functional_dependencies"].values()
    )

    print(f"\nReferences found: {len(result['foreign_key_candidates'])}")
    print(f"Functional dependencies found: {total_dependencies}")
    print(f"Results saved to: {output_path}")


if __name__ == "__main__":
    main()