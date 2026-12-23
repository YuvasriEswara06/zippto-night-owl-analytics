
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw" / "1797833337810-zippto_night_owl_v1.1"
REPORT_DIR = ROOT / "reports"

df = pd.read_csv(RAW_DIR / "orders.csv")

app_mask = df["source_system"].eq("app")
legacy_mask = df["source_system"].eq("legacy_pos")

app_utc = (
    pd.to_datetime(df.loc[app_mask, "created_at"])
    .dt.tz_localize("Asia/Kolkata")
    .dt.tz_convert("UTC")
)

legacy_utc = pd.to_datetime(
    df.loc[legacy_mask, "created_at"],
    utc=True
)

df["created_at_utc"] = pd.Series(
    pd.NaT, index=df.index, dtype="datetime64[ns, UTC]"
)

df.loc[app_mask, "created_at_utc"] = app_utc
df.loc[legacy_mask, "created_at_utc"] = legacy_utc

comparison_columns = [
    "customer_id", "store_id", "rider_id", "city",
    "status", "gmv", "discount", "delivery_fee",
    "promo_code", "promised_minutes",
    "delivered_minutes", "is_test"
]

repeated = df[df.duplicated("order_id", keep=False)]

manual_ids = (
    pd.read_csv(REPORT_DIR / "m1_duplicate_validation.csv")
    if (REPORT_DIR / "m1_duplicate_validation.csv").exists()
    else None
)

# Re-identify manual-review pairs using the same comparison logic.
manual_groups = []

for order_id, group in repeated.groupby("order_id"):
    if len(group) != 2:
        continue

    same_source = group["source_system"].nunique() == 1
    same_timestamp = group["created_at_utc"].nunique() == 1
    same_business_data = (
        group[comparison_columns].nunique(dropna=False).max() == 1
    )

    exact_duplicate = group.duplicated(
        subset=[
            "order_id", "customer_id", "store_id", "rider_id",
            "city", "created_at", "source_system", "status",
            "gmv", "discount", "delivery_fee", "promo_code",
            "promised_minutes", "delivered_minutes", "is_test"
        ]
    ).any()

    if not (same_source and exact_duplicate) and not (
        not same_source and same_timestamp and same_business_data
    ):
        record = {"order_id": order_id}

        for col in ["source_system", "created_at"] + comparison_columns:
            values = group[col].astype("string").fillna("<MISSING>").tolist()
            if len(set(values)) > 1:
                record[col] = " | ".join(values)

        manual_groups.append(record)

result = pd.DataFrame(manual_groups)

# Count how frequently each field differs.
difference_counts = (
    result.drop(columns=["order_id"], errors="ignore")
    .notna()
    .sum()
    .sort_values(ascending=False)
    .rename_axis("column")
    .reset_index(name="pairs_with_difference")
)

output = (
    "# M1 — Manual Review: Conflicting Duplicate Pairs\n\n"
    f"Pairs requiring review: {len(result)}\n\n"
    "## Fields that differ\n\n"
    + difference_counts.to_markdown(index=False)
    + "\n\n## Sample conflicting pairs\n\n"
    + result.head(30).to_markdown(index=False)
)

(REPORT_DIR / "m1_manual_review.md").write_text(
    output, encoding="utf-8"
)

print(difference_counts.to_string(index=False))
print("\nSaved: reports/m1_manual_review.md")
