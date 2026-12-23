
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data/raw/1797833337810-zippto_night_owl_v1.1"

df = pd.read_csv(DATA_DIR / "orders.csv")


# Convert both timestamp formats into IST

app_mask = df["source_system"].eq("app")
legacy_mask = df["source_system"].eq("legacy_pos")

# Parse app timestamps as local IST
app_times = (
    pd.to_datetime(
        df.loc[app_mask, "created_at"],
        errors="coerce"
    )
    .dt.tz_localize("Asia/Kolkata")
)

# Parse legacy POS timestamps as UTC, then convert to IST
legacy_times = (
    pd.to_datetime(
        df.loc[legacy_mask, "created_at"],
        utc=True,
        errors="coerce"
    )
    .dt.tz_convert("Asia/Kolkata")
)

# Create a timezone-aware column using UTC as common storage
df["created_at_utc"] = pd.to_datetime(
    df["created_at"], utc=True, errors="coerce"
)

# App timestamps were already IST, so localise first,
# then convert them to UTC for consistent storage.
df.loc[app_mask, "created_at_utc"] = (
    app_times.dt.tz_convert("UTC")
)

# Legacy POS timestamps are already UTC.
# Their values are already correctly represented in this column.

# Inspect repeated order IDs
repeated = df[df.duplicated("order_id", keep=False)].copy()

print("\nREPEATED ORDER PAIR VALIDATION")
print("Repeated records:", len(repeated))
print("Distinct repeated IDs:", repeated["order_id"].nunique())

# Compare records, ignoring source system and original timestamp
comparison_columns = [
    "customer_id",
    "store_id",
    "rider_id",
    "city",
    "status",
    "gmv",
    "discount",
    "delivery_fee",
    "promo_code",
    "promised_minutes",
    "delivered_minutes",
    "is_test"
]

results = []

for order_id, group in repeated.groupby("order_id"):
    same_source = group["source_system"].nunique() == 1
    same_timestamp = group["created_at_utc"].nunique() == 1
    same_business_data = (
        group[comparison_columns].nunique(dropna=False).max() == 1
    )

    if same_source and group.duplicated(
        subset=df.columns.tolist()
    ).any():
        category = "same_source_exact_duplicate"
    elif not same_source and same_timestamp and same_business_data:
        category = "cross_source_matching_transaction"
    else:
        category = "requires_manual_review"

    results.append({
        "order_id": order_id,
        "category": category,
        "sources": ", ".join(sorted(group["source_system"].unique())),
        "timestamps_match_in_ist": same_timestamp,
        "business_data_matches": same_business_data
    })

result_df = pd.DataFrame(results)

print("\nCLASSIFICATION SUMMARY")
print(result_df["category"].value_counts().to_string())

print("\nSAMPLE CROSS-SYSTEM MATCHES")
print(
    result_df[
        result_df["category"] == "cross_source_matching_transaction"
    ].head(10).to_string(index=False)
)

print("\nSAMPLE MANUAL REVIEW RECORDS")
print(
    result_df[
        result_df["category"] == "requires_manual_review"
    ].head(10).to_string(index=False)
)

output = ROOT / "reports/m1_duplicate_validation.md"
output.parent.mkdir(exist_ok=True)

output.write_text(
    "# M1 — Duplicate Pair Validation\n\n"
    + "## Classification Summary\n\n"
    + result_df["category"].value_counts().to_frame(
        "order_ids"
    ).to_markdown()
    + "\n\n## Manual Review Samples\n\n"
    + result_df[
        result_df["category"] == "requires_manual_review"
    ].head(20).to_markdown(index=False),
    encoding="utf-8"
)

print("\nReport saved:", output)
