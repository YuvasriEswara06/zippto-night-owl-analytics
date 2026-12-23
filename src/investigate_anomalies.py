
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data" / "raw" / "1797833337810-zippto_night_owl_v1.1"
REPORT_DIR = ROOT / "reports"

orders = pd.read_csv(DATA_DIR / "orders.csv")
customers = pd.read_csv(DATA_DIR / "customers.csv")

print("\n========== ANOMALY INVESTIGATION ==========\n")

# 1. Timestamp patterns by source system
orders["has_utc_suffix"] = (
    orders["created_at"].astype("string").str.endswith("Z", na=False)
)

print("1. TIMESTAMP FORMAT BY SOURCE SYSTEM")
print(pd.crosstab(
    orders["source_system"],
    orders["has_utc_suffix"],
    margins=True
).to_string())

# 2. Duplicate order ID frequency
print("\n2. DUPLICATE ORDER ID FREQUENCY")

duplicate_groups = (
    orders.groupby("order_id")
    .size()
    .value_counts()
    .sort_index()
)

print(duplicate_groups.to_string())

# Inspect a few repeated order IDs
repeated_ids = (
    orders.loc[
        orders["order_id"].duplicated(keep=False), "order_id"
    ].drop_duplicates().head(5)
)

print("\nSample repeated order records:")
print(
    orders[orders["order_id"].isin(repeated_ids)]
    [["order_id", "created_at", "source_system", "status",
      "gmv", "discount", "is_test"]]
    .sort_values("order_id")
    .to_string(index=False)
)

# 3. Test orders vs unknown customers
orders["unknown_customer"] = ~orders["customer_id"].isin(
    customers["customer_id"]
)

print("\n3. TEST FLAG VS UNKNOWN CUSTOMER")
print(pd.crosstab(
    orders["is_test"],
    orders["unknown_customer"],
    margins=True
).to_string())

# 4. Negative GMV by status
print("\n4. NEGATIVE GMV BY STATUS")
print(
    orders.loc[orders["gmv"] < 0, "status"]
    .value_counts(dropna=False)
    .to_string()
)

# 5. Discount greater than GMV
print("\n5. DISCOUNT > GMV BREAKDOWN")

print("All records:", (orders["discount"] > orders["gmv"]).sum())

print(
    "Among non-negative GMV:",
    (
        (orders["discount"] > orders["gmv"]) &
        (orders["gmv"] >= 0)
    ).sum()
)

print(
    "Among negative GMV:",
    (
        (orders["discount"] > orders["gmv"]) &
        (orders["gmv"] < 0)
    ).sum()
)

# 6. Missing delivery duration by status
print("\n6. MISSING DELIVERY DURATION BY STATUS")
print(
    orders.loc[
        orders["delivered_minutes"].isna(), "status"
    ].value_counts(dropna=False).to_string()
)

# 7. Raw city names
print("\n7. CITY NAME VARIANTS")
print(sorted(orders["city"].dropna().unique().tolist()))

# Save investigation output as Markdown
sections = []

sections.append("# M1 — Anomaly Investigation\n")

sections.append("## 1. Timestamp format by source system\n\n" +
    pd.crosstab(
        orders["source_system"], orders["has_utc_suffix"]
    ).to_markdown()
)

sections.append("## 2. Duplicate order ID frequency\n\n" +
    duplicate_groups.rename("number_of_order_ids").to_frame()
    .to_markdown()
)

sections.append("## 3. Test flag versus unknown customer\n\n" +
    pd.crosstab(
        orders["is_test"], orders["unknown_customer"]
    ).to_markdown()
)

sections.append("## 4. Negative GMV by status\n\n" +
    orders.loc[orders["gmv"] < 0, "status"]
    .value_counts().to_frame("records").to_markdown()
)

sections.append("## 5. Missing delivery duration by status\n\n" +
    orders.loc[orders["delivered_minutes"].isna(), "status"]
    .value_counts().to_frame("records").to_markdown()
)

sections.append("## 6. City variants\n\n" +
    "\n".join(f"- {city}" for city in sorted(
        orders["city"].dropna().unique()
    ))
)

output = "\n\n".join(sections)

(REPORT_DIR / "m1_anomaly_investigation.md").write_text(
    output, encoding="utf-8"
)

print("\nInvestigation report saved:")
print(REPORT_DIR / "m1_anomaly_investigation.md")
