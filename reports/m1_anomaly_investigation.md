# M1 — Anomaly Investigation


## 1. Timestamp format by source system

| source_system   |   False |   True |
|:----------------|--------:|-------:|
| app             |  238025 |      0 |
| legacy_pos      |       0 | 102224 |

## 2. Duplicate order ID frequency

|    |   number_of_order_ids |
|---:|----------------------:|
|  1 |                332845 |
|  2 |                  3702 |

## 3. Test flag versus unknown customer

| is_test   |   False |   True |
|:----------|--------:|-------:|
| False     |  339332 |      0 |
| True      |       0 |    917 |

## 4. Negative GMV by status

| status   |   records |
|:---------|----------:|
| REFUNDED |     10128 |

## 5. Missing delivery duration by status

| status    |   records |
|:----------|----------:|
| REFUNDED  |     10128 |
| CANCELLED |      8793 |

## 6. City variants

- BLR
- Bangalore
- Bengaluru
- Bombay
- Gurgaon
- Gurugram
- Hyd
- Hyderabad
- Mumbai
- bengaluru 
- gurugram
- hyderabad 
- mumbai