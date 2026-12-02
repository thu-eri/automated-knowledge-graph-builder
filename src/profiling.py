import json
from datetime import datetime
from pathlib import Path

import pandas as pd


ROOT_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT_DIR / "data" / "raw"
OUTPUT_DIR = ROOT_DIR / "outputs"


def infer_data_type(values: pd.Series) -> str:
    if values.empty:
        return "unknown"

    if values.str.lower().isin(["true", "false"]).all():
        return "boolean"

    if values.str.fullmatch(r"[+-]?0\d+").any():
        return "string"

    if values.str.fullmatch(r"[+-]?\d+").all():
        return "integer"

    numeric_pattern = r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?"

    if values.str.fullmatch(numeric_pattern).all():
        return "float"

    if values.str.match(r"^\d{4}-\d{2}-\d{2}").all():
        try:
            for value in values:
                datetime.fromisoformat(value)

            if values.str.fullmatch(r"\d{4}-\d{2}-\d{2}").all():
                return "date"

            return "datetime"

        except ValueError:
            pass

    return "string"


def profile_column(series: pd.Series) -> dict:
    row_count = len(series)

    non_null = series.dropna()
    non_null_count = len(non_null)

    null_count = int(series.isna().sum())
    unique_count = int(non_null.nunique())

    null_ratio = null_count / row_count if row_count else 0.0

    uniqueness_ratio = ( 
        unique_count / non_null_count
        if non_null_count
        else 0.0
    )

    is_candidate_key = (
        row_count >= 2
        and null_count == 0
        and unique_count == row_count
    )

    return {
        "column_name": str(series.name),
        "data_type": infer_data_type(non_null),
        "row_count": row_count,
        "null_count": null_count,
        "null_ratio": round(null_ratio, 4),
        "unique_count": unique_count,
        "uniqueness_ratio": round(uniqueness_ratio, 4),
        "is_candidate_key": is_candidate_key,
        "sample_values": non_null.drop_duplicates().head(5).tolist(),
    }


def read_table(file_path: Path) -> pd.DataFrame:
    df = pd.read_csv(
        file_path,
        dtype="string",
        keep_default_na=False,
    )

    return df.replace(r"^\s*$", pd.NA, regex=True)


def profile_table(file_path: Path) -> dict:
    df = read_table(file_path)

    columns = [
        profile_column(df[column])
        for column in df.columns
    ]

    return {
        "table_name": file_path.stem,
        "source_file": file_path.name,
        "row_count": len(df),
        "column_count": len(df.columns),
        "candidate_keys": [
            column["column_name"]
            for column in columns
            if column["is_candidate_key"]
        ],
        "columns": columns,
    }


def profile_dataset(data_dir: Path) -> dict:
    files = sorted(data_dir.glob("*.csv"))

    if not files:
        raise FileNotFoundError(f"No CSV files found in {data_dir}")

    tables = [profile_table(file) for file in files]

    return {
        "table_count": len(tables),
        "total_rows": sum(table["row_count"] for table in tables),
        "total_columns": sum(table["column_count"] for table in tables),
        "tables": tables,
    }


def main() -> None:
    profile = profile_dataset(DATA_DIR)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    output_path = OUTPUT_DIR / "data_profile.json"

    with output_path.open("w", encoding="utf-8") as file:
        json.dump(profile, file, indent=2, ensure_ascii=False)

    print("Data profiling completed successfully.\n")

    for table in profile["tables"]:
        print(f"Table: {table['table_name']}")
        print(f"  Rows: {table['row_count']}")
        print(f"  Columns: {table['column_count']}")
        print(f"  Candidate keys: {table['candidate_keys']}")
        print()

    print(f"Tables profiled: {profile['table_count']}")
    print(f"Total rows: {profile['total_rows']}")
    print(f"Total columns: {profile['total_columns']}")
    print(f"Profile saved to: {output_path}")


if __name__ == "__main__":
    main()