# M1 — Manual Review: Conflicting Duplicate Pairs

Pairs requiring review: 1794

## Fields that differ

| column        |   pairs_with_difference |
|:--------------|------------------------:|
| city          |                    1794 |
| source_system |                     772 |
| created_at    |                     772 |

## Sample conflicting pairs

| order_id   | source_system    | created_at                                 | city                   |
|:-----------|:-----------------|:-------------------------------------------|:-----------------------|
| O0000129   | app | legacy_pos | 2026-08-03 07:09:24 | 2026-08-03T01:39:24Z | mumbai | Mumbai        |
| O0000438   | app | legacy_pos | 2026-08-06 12:10:45 | 2026-08-06T06:40:45Z | gurugram | Gurugram    |
| O0000725   | app | legacy_pos | 2026-08-08 17:40:51 | 2026-08-08T12:10:51Z | Mumbai | mumbai        |
| O0000817   | app | legacy_pos | 2026-08-08 12:18:39 | 2026-08-08T06:48:39Z | Mumbai | Bombay        |
| O0000887   | legacy_pos | app | 2026-08-06T15:54:59Z | 2026-08-06 21:24:59 | Hyd | Hyderabad        |
| O0001556   | nan              | nan                                        | hyderabad  | Hyderabad |
| O0001690   | nan              | nan                                        | Bangalore | Bengaluru  |
| O0001805   | nan              | nan                                        | Gurugram | gurugram    |
| O0001936   | legacy_pos | app | 2026-08-08T14:23:09Z | 2026-08-08 19:53:09 | Hyd | Hyderabad        |
| O0001980   | app | legacy_pos | 2026-08-06 12:45:16 | 2026-08-06T07:15:16Z | hyderabad  | Hyderabad |
| O0002441   | nan              | nan                                        | bengaluru  | Bengaluru |
| O0002561   | nan              | nan                                        | Mumbai | Bombay        |
| O0002805   | legacy_pos | app | 2026-08-07T18:00:34Z | 2026-08-07 23:30:34 | Bengaluru | BLR        |
| O0002877   | nan              | nan                                        | Bengaluru | BLR        |
| O0002881   | nan              | nan                                        | BLR | Bengaluru        |
| O0003028   | nan              | nan                                        | Gurgaon | Gurugram     |
| O0003118   | legacy_pos | app | 2026-08-07T15:39:43Z | 2026-08-07 21:09:43 | Gurugram | gurugram    |
| O0003188   | nan              | nan                                        | BLR | Bengaluru        |
| O0003261   | legacy_pos | app | 2026-08-09T15:58:28Z | 2026-08-09 21:28:28 | Bengaluru | bengaluru  |
| O0003514   | app | legacy_pos | 2026-08-08 13:48:09 | 2026-08-08T08:18:09Z | bengaluru  | Bengaluru |
| O0003569   | nan              | nan                                        | BLR | Bengaluru        |
| O0004120   | legacy_pos | app | 2026-08-08T05:09:45Z | 2026-08-08 10:39:45 | Hyd | Hyderabad        |
| O0004157   | nan              | nan                                        | Mumbai | mumbai        |
| O0004519   | app | legacy_pos | 2026-08-04 12:59:41 | 2026-08-04T07:29:41Z | Hyderabad | Hyd        |
| O0004713   | nan              | nan                                        | Mumbai | mumbai        |
| O0004950   | nan              | nan                                        | Gurugram | Gurgaon     |
| O0005471   | nan              | nan                                        | gurugram | Gurugram    |
| O0005502   | nan              | nan                                        | Bengaluru | BLR        |
| O0005613   | nan              | nan                                        | Bombay | Mumbai        |
| O0005794   | app | legacy_pos | 2026-08-04 08:19:14 | 2026-08-04T02:49:14Z | Bombay | Mumbai        |