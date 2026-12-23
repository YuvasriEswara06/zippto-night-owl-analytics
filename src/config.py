"""Shared paths, business definitions, and configuration for Zippto Night Owl."""

from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw" / "1797833337810-zippto_night_owl_v1.1"
PROCESSED_DIR = ROOT / "data" / "processed"
AGG_DIR = ROOT / "data" / "aggregates"
REPORT_DIR = ROOT / "reports"
SQL_DIR = ROOT / "sql"
DOCS_DIR = ROOT / "docs"

SQLITE_DB_PATH = PROCESSED_DIR / "zippto_analytics.db"

# Business calendar definitions (all IST = UTC+05:30)
DATASET_START_DATE = "2026-08-03"  # Week 1 Monday (IST)
LAUNCH_TS_IST = "2026-09-28 00:00:00"  # Week 9 Monday (IST)
LAUNCH_DATE = "2026-09-28"
DATASET_END_DATE = "2026-11-22"  # Week 16 Sunday (IST) — last full day of orders
NIGHT_HOURS_IST = (0, 1, 2, 3)  # 00:00 to 03:59:59 IST

# Canonical city mapping covering all observed raw variants
CITY_MAP = {
    "blr": "Bengaluru",
    "bangalore": "Bengaluru",
    "bengaluru": "Bengaluru",
    "bombay": "Mumbai",
    "mumbai": "Mumbai",
    "gurgaon": "Gurugram",
    "gurugram": "Gurugram",
    "hyd": "Hyderabad",
    "hyderabad": "Hyderabad",
}

HOUR_BAND_ORDER = [
    "00–03 Night",
    "04–05 Early",
    "06–11 Morning",
    "12–17 Afternoon",
    "18–21 Evening",
    "22–23 Late Eve",
]


def assign_hour_band(hour: int) -> str:
    if 0 <= hour <= 3:
        return "00–03 Night"
    if 4 <= hour <= 5:
        return "04–05 Early"
    if 6 <= hour <= 11:
        return "06–11 Morning"
    if 12 <= hour <= 17:
        return "12–17 Afternoon"
    if 18 <= hour <= 21:
        return "18–21 Evening"
    return "22–23 Late Eve"


def load_cost_sheet() -> dict:
    with open(RAW_DIR / "cost_sheet.json", "r", encoding="utf-8") as f:
        return json.load(f)


def ensure_dirs() -> None:
    for d in (PROCESSED_DIR, AGG_DIR, REPORT_DIR, SQL_DIR, DOCS_DIR):
        d.mkdir(parents=True, exist_ok=True)
