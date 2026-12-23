
from pathlib import Path
import pandas as pd

# Project paths
ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data" / "raw" / "1797833337810-zippto_night_owl_v1.1"
REPORT_DIR = ROOT / "reports"
REPORT_DIR.mkdir(exist_ok=True)

# Load raw datasets. We are NOT modifying them.
orders = pd.read_csv(DATA_DIR / "orders.csv")
customers = pd.read_csv(DATA_DIR / "customers.csv")
stores = pd.read_csv(DATA_DIR / "stores.csv")
riders = pd.read_csv(DATA_DIR / "riders.csv")
assignments = pd.read_csv(DATA_DIR / "experiment_assignment.csv")
rider_cost = pd.read_csv(DATA_DIR / "cost_rider_by_hour.csv")

results = []

def record(check, count, explanation):
    results.append({
        "check": check,
        "count": int(count),
        "explanation": explanation
    })

print("\n========== M1 DATA QUALITY AUDIT ==========\n")

# 1. Duplicate checks
record(
    "Exact duplicate rows",
    orders.duplicated().sum(),
    "Additional rows identical across every column."
)

record(
    "Repeated order IDs",
    orders["order_id"].duplicated().sum(),
    "Additional rows sharing an order ID; investigate before deduplication."
)

record(
    "Order IDs appearing multiple times",
    orders.loc[
        orders["order_id"].duplicated(keep=False), "order_id"
    ].nunique(),
    "Number of distinct order IDs occurring more than once."
)

# 2. Missing values
for column in orders.columns:
    missing = orders[column].isna().sum()
    if missing:
        record(
            f"Missing values: orders.{column}",
            missing,
            "Missing values in the raw orders dataset."
        )

# 3. Timestamp format checks
timestamps = orders["created_at"].astype("string").str.strip()

utc_suffix = timestamps.str.endswith("Z", na=False).sum()
explicit_offset = timestamps.str.contains(
    r"[+-]\d{2}:?\d{2}$", regex=True, na=False
).sum()

naive_timestamps = len(timestamps) - utc_suffix - explicit_offset

record(
    "Timestamps ending in Z",
    utc_suffix,
    "Explicit UTC marker; confirm source-system convention."
)

record(
    "Timestamps with explicit numeric offset",
    explicit_offset,
    "Timestamp contains a timezone offset."
)

record(
    "Timestamps without explicit timezone",
    naive_timestamps,
    "Timezone interpretation must be established before conversion."
)

parsed = pd.to_datetime(
    orders["created_at"],
    format="mixed",
    errors="coerce",
    utc=True
)

record(
    "Unparseable timestamps",
    parsed.isna().sum(),
    "Could not be parsed by pandas; investigate these records."
)

# 4. City standardisation checks
for name, df in [
    ("orders", orders),
    ("customers", customers),
    ("stores", stores),
    ("riders", riders)
]:
    raw_count = df["city"].nunique(dropna=True)
    normalized_count = (
        df["city"].astype("string").str.strip().str.casefold().nunique()
    )

    record(
        f"City variants: {name}",
        raw_count - normalized_count,
        "Difference between raw and case/whitespace-normalised city counts."
    )

# 5. Business-rule checks
record(
    "Negative GMV",
    (orders["gmv"] < 0).sum(),
    "May represent refunds or adjustments; validate status and order ID."
)

record(
    "Negative discount",
    (orders["discount"] < 0).sum(),
    "Potentially invalid; investigate."
)

record(
    "Negative delivery fee",
    (orders["delivery_fee"] < 0).sum(),
    "Potentially invalid; investigate."
)

record(
    "Discount greater than GMV",
    (orders["discount"] > orders["gmv"]).sum(),
    "Flag for business-rule review."
)

record(
    "Non-positive promised minutes",
    (orders["promised_minutes"] <= 0).sum(),
    "Check promised delivery duration."
)

record(
    "Non-positive delivered minutes",
    (orders["delivered_minutes"].notna() &
     (orders["delivered_minutes"] <= 0)).sum(),
    "Check observed delivery duration."
)

record(
    "Test orders",
    orders["is_test"].astype(str).str.lower().isin(
        ["true", "1"]
    ).sum(),
    "Identify test records; do not delete before documenting."
)

record(
    "Negative-GMV or refund-status records",
    (
        (orders["gmv"] < 0) |
        orders["status"].astype("string").str.contains(
            "refund", case=False, na=False
        )
    ).sum(),
    "Potential refund or adjustment records; inspect separately."
)

# 6. Referential integrity
record(
    "Orders with unknown customers",
    (~orders["customer_id"].isin(customers["customer_id"])).sum(),
    "Order customer IDs absent from customers.csv."
)

record(
    "Orders with unknown stores",
    (~orders["store_id"].isin(stores["store_id"])).sum(),
    "Order store IDs absent from stores.csv."
)

record(
    "Orders with unknown riders",
    (~orders["rider_id"].isin(riders["rider_id"])).sum(),
    "Order rider IDs absent from riders.csv."
)

record(
    "Customers with duplicate IDs",
    customers["customer_id"].duplicated().sum(),
    "Additional customer rows sharing a customer ID."
)

record(
    "Duplicate experiment assignments",
    assignments["customer_id"].duplicated().sum(),
    "Additional assignment rows for an already assigned customer."
)

record(
    "Customers without experiment assignment",
    (~customers["customer_id"].isin(assignments["customer_id"])).sum(),
    "Customers without a matching experiment assignment."
)

record(
    "Assignments without customer",
    (~assignments["customer_id"].isin(customers["customer_id"])).sum(),
    "Assignment IDs absent from customers.csv."
)

# 7. Status and experiment group distributions
print("ORDER STATUS DISTRIBUTION:")
print(orders["status"].value_counts(dropna=False).to_string())

print("\nEXPERIMENT GROUP DISTRIBUTION:")
print(assignments["experiment_group"].value_counts(dropna=False).to_string())

print("\nSOURCE SYSTEM DISTRIBUTION:")
print(orders["source_system"].value_counts(dropna=False).to_string())


# 8. Save audit report as Markdown
report = pd.DataFrame(results)

markdown_report = "# M1 — Initial Data Quality Audit\n\n"
markdown_report += "## Audit Summary\n\n"
markdown_report += report.to_markdown(index=False)
markdown_report += "\n\n## Notes\n\n"
markdown_report += """
- These are preliminary audit findings.
- No raw records have been modified or deleted.
- Repeated order IDs require investigation before deduplication.
- Timestamp interpretation must be validated before timezone conversion.
- Missing values are not automatically data errors.
"""

audit_file = REPORT_DIR / "m1_initial_audit.md"
audit_file.write_text(markdown_report, encoding="utf-8")

print("\nMarkdown report saved to:")
print(audit_file)

print("\n========== AUDIT RESULTS ==========")
print(report.to_string(index=False))

print("\n========== AUDIT COMPLETE ==========")