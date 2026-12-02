from pathlib import Path

import pandas as pd


DATA_DIR = Path(__file__).resolve().parents[1] / "data" / "raw"


def main() -> None:
    files = sorted(DATA_DIR.glob("*.csv"))

    if not files:
        raise FileNotFoundError(f"No CSV files found in {DATA_DIR}")

    total_rows = 0

    for file in files:
        df = pd.read_csv(file)
        total_rows += len(df)

        print(f"{file.name}: {len(df)} rows, {len(df.columns)} columns")

    print(f"\nLoaded {len(files)} files with {total_rows} rows.")


if __name__ == "__main__":
    main()