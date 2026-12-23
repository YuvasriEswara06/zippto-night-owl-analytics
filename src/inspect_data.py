
from pathlib import Path
import pandas as pd
import json

# Dataset location
DATA_DIR = Path(
    "data/raw/1797833337810-zippto_night_owl_v1.1"
)

print("\n========== ZIPTTO DATASET INSPECTION ==========\n")

# Inspect all CSV files
for file in DATA_DIR.glob("*.csv"):
    print(f"\nFILE: {file.name}")

    df = pd.read_csv(file)

    print("Rows:", len(df))
    print("Columns:", len(df.columns))
    print("Column names:", list(df.columns))

    print("\nFirst 3 records:")
    print(df.head(3).to_string(index=False))

    print("\nMissing values:")
    print(df.isnull().sum().to_string())

    print("\nData types:")
    print(df.dtypes.to_string())

# Inspect JSON file
json_file = DATA_DIR / "cost_sheet.json"

if json_file.exists():
    print("\nFILE: cost_sheet.json")
    with open(json_file, "r", encoding="utf-8") as f:
        print(json.dumps(json.load(f), indent=4))

print("\n========== INSPECTION COMPLETE ==========\n")
