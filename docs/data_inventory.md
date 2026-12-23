# Zippto Night Owl — Initial Data Inventory

## 1. Project Information

- **Project:** Zippto Night Owl Analytics
- **Dataset version:** v1.1
- **Inspection stage:** Initial data reconnaissance
- **Purpose:** Understand the structure, size, completeness, and data types of the raw dataset before cleaning and analysis.

## 2. Dataset Overview

The dataset contains six CSV files and one JSON configuration file relevant to the analysis.

| File | Records | Columns | Initial observations |
|---|---:|---:|---|
| orders.csv | 340,249 | 15 | Main transactional dataset |
| customers.csv | 42,000 | 3 | Customer information |
| experiment_assignment.csv | 42,000 | 3 | Experiment group assignments |
| stores.csv | 28 | 3 | Store information and night eligibility |
| riders.csv | 240 | 2 | Rider information |
| cost_rider_by_hour.csv | 24 | 2 | Hourly rider cost |
| cost_sheet.json | — | 3 parameters | Unit economics configuration |

The dataset also includes `questions.md` and `README.md` for project instructions and context.

## 3. Initial Data Quality Observations

### Orders
- 340,249 records and 15 columns.
- No missing values in order ID, customer ID, store ID, rider ID, city, timestamp, source system, status, GMV, discount, delivery fee, promised minutes, or test flag.
- `promo_code` contains 280,899 missing values.
- `delivered_minutes` contains 18,921 missing values.
- `created_at` is currently stored as text.
- GMV, discount, and delivery fee are numeric.
- `is_test` is Boolean.

### Customers
- 42,000 records.
- No missing values in the three columns.
- Signup dates are currently stored as text.

### Experiment Assignments
- 42,000 records.
- No missing values.
- Contains customer ID, experiment group, and assignment timestamp.

### Stores and Riders
- 28 stores and 240 riders.
- No missing values in either dataset.
- Store night eligibility is represented as a Boolean field.

### Rider Cost
- Contains 24 records, representing the 24 hours of a day.
- No missing values.
- Hour is an integer and rider cost is numeric.

## 4. Cost Configuration

The supplied cost sheet specifies:

- Gross margin on goods: 22%.
- Packaging cost per order: ₹7.
- Night store cost: ₹2,300 per night per night-enabled store.
- Night operating window: 00:00–04:00 IST.

The supplied note defines net revenue as:

`22% × (GMV − discount) + delivery fee`

Night store cost is allocated across orders for each eligible store-night.

## 5. Initial Risks Requiring Investigation

1. Missing promo codes may be legitimate for orders without promotions.
2. Missing delivery duration may depend on order status.
3. Timestamps may use mixed timezone conventions and require standardisation to IST.
4. City names may have inconsistent capitalisation or spelling.
5. Duplicate order IDs and duplicate records need investigation.
6. Experiment assignments must be checked for uniqueness and consistency with customer records.
7. Negative GMV and refund records need separate business-rule validation.

## 6. Important Note

These are preliminary observations from raw-file inspection, not final data-quality findings.

No records have been deleted, corrected, deduplicated, or transformed at this stage.

All cleaning decisions must be documented and supported by explicit validation rules.

---

**Next stage:** Detailed data-quality profiling, validation of business rules, and development of a reproducible cleaning pipeline.