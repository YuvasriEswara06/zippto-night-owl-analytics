# M1 — Initial Data Quality Audit

## Audit Summary

| check                                    |   count | explanation                                                            |
|:-----------------------------------------|--------:|:-----------------------------------------------------------------------|
| Exact duplicate rows                     |    1133 | Additional rows identical across every column.                         |
| Repeated order IDs                       |    3702 | Additional rows sharing an order ID; investigate before deduplication. |
| Order IDs appearing multiple times       |    3702 | Number of distinct order IDs occurring more than once.                 |
| Missing values: orders.promo_code        |  280899 | Missing values in the raw orders dataset.                              |
| Missing values: orders.delivered_minutes |   18921 | Missing values in the raw orders dataset.                              |
| Timestamps ending in Z                   |  102224 | Explicit UTC marker; confirm source-system convention.                 |
| Timestamps with explicit numeric offset  |       0 | Timestamp contains a timezone offset.                                  |
| Timestamps without explicit timezone     |  238025 | Timezone interpretation must be established before conversion.         |
| Unparseable timestamps                   |       0 | Could not be parsed by pandas; investigate these records.              |
| City variants: orders                    |       4 | Difference between raw and case/whitespace-normalised city counts.     |
| City variants: customers                 |       0 | Difference between raw and case/whitespace-normalised city counts.     |
| City variants: stores                    |       0 | Difference between raw and case/whitespace-normalised city counts.     |
| City variants: riders                    |       0 | Difference between raw and case/whitespace-normalised city counts.     |
| Negative GMV                             |   10128 | May represent refunds or adjustments; validate status and order ID.    |
| Negative discount                        |       0 | Potentially invalid; investigate.                                      |
| Negative delivery fee                    |       0 | Potentially invalid; investigate.                                      |
| Discount greater than GMV                |   10299 | Flag for business-rule review.                                         |
| Non-positive promised minutes            |       0 | Check promised delivery duration.                                      |
| Non-positive delivered minutes           |       0 | Check observed delivery duration.                                      |
| Test orders                              |     917 | Identify test records; do not delete before documenting.               |
| Negative-GMV or refund-status records    |   10128 | Potential refund or adjustment records; inspect separately.            |
| Orders with unknown customers            |     917 | Order customer IDs absent from customers.csv.                          |
| Orders with unknown stores               |       0 | Order store IDs absent from stores.csv.                                |
| Orders with unknown riders               |       0 | Order rider IDs absent from riders.csv.                                |
| Customers with duplicate IDs             |       0 | Additional customer rows sharing a customer ID.                        |
| Duplicate experiment assignments         |       0 | Additional assignment rows for an already assigned customer.           |
| Customers without experiment assignment  |       0 | Customers without a matching experiment assignment.                    |
| Assignments without customer             |       0 | Assignment IDs absent from customers.csv.                              |

## Notes


- These are preliminary audit findings.
- No raw records have been modified or deleted.
- Repeated order IDs require investigation before deduplication.
- Timestamp interpretation must be validated before timezone conversion.
- Missing values are not automatically data errors.
