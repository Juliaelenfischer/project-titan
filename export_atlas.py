
import sqlite3
import csv

from pathlib import Path
from datetime import date, timedelta
from decimal import Decimal
from contextlib import closing


# ==========================================
# CONFIGURATION
# ==========================================

PROJECT_DIR = Path(__file__).resolve().parent

ATLAS_DB = (
    PROJECT_DIR.parent
    / "project-atlas"
    / "atlas.db"
)

DATA_DIR = PROJECT_DIR / "data"

OUTPUT_FILE = DATA_DIR / "atlas_daily.csv"

START_DATE = date(2026, 1, 1)
END_DATE = date(2026, 11, 30)


# ==========================================
# CONNECT TO ATLAS (READ ONLY)
# ==========================================

if not ATLAS_DB.is_file():

    raise FileNotFoundError(
        f"Atlas database not found: {ATLAS_DB}"
    )

with closing(
    sqlite3.connect(
        ATLAS_DB.as_uri() + "?mode=ro",
        uri=True
    )
) as connection:

    capacity = connection.execute("""
        SELECT SUM(inventory)
        FROM room_types
    """).fetchone()[0]

    reservations = connection.execute("""
        SELECT
            check_in,
            check_out,
            nightly_rate,
            guests
        FROM reservations
        WHERE LOWER(status) = 'completed'
    """).fetchall()


# ==========================================
# CREATE DAILY FINANCIAL RECORDS
# ==========================================

daily = {}

current = START_DATE

while current <= END_DATE:

    daily[current] = {
        "date": current.isoformat(),
        "available_rooms": capacity,
        "sold_rooms": 0,
        "guest_nights": 0,
        "arrivals": 0,
        "departures": 0,
        "room_revenue": Decimal("0.00")
    }

    current += timedelta(days=1)


# ==========================================
# PROCESS ATLAS RESERVATIONS
# ==========================================

for reservation in reservations:

    check_in = date.fromisoformat(
        reservation[0]
    )

    check_out = date.fromisoformat(
        reservation[1]
    )

    nightly_rate = Decimal(
        str(reservation[2])
    ).quantize(Decimal("0.01"))

    guests = int(reservation[3])

    if check_in in daily:

        daily[check_in]["arrivals"] += 1

    if check_out in daily:

        daily[check_out]["departures"] += 1

    current = max(
        check_in,
        START_DATE
    )

    last_night = min(
        check_out - timedelta(days=1),
        END_DATE
    )

    while current <= last_night:

        daily[current]["sold_rooms"] += 1

        daily[current]["guest_nights"] += guests

        daily[current]["room_revenue"] += (
            nightly_rate
        )

        current += timedelta(days=1)


# ==========================================
# FINANCIAL RECONCILIATION
# ==========================================

total_available = sum(
    row["available_rooms"]
    for row in daily.values()
)

total_sold = sum(
    row["sold_rooms"]
    for row in daily.values()
)

total_guests = sum(
    row["guest_nights"]
    for row in daily.values()
)

total_revenue = sum(
    row["room_revenue"]
    for row in daily.values()
)

occupancy = (
    total_sold / total_available * 100
)

adr = (
    total_revenue / total_sold
    if total_sold else Decimal("0")
)

revpar = (
    total_revenue / total_available
)


# ==========================================
# VALIDATION
# ==========================================

assert capacity == 180

assert len(daily) == 334

assert total_available == 60120

assert total_sold == 47940

assert total_revenue == Decimal("7031430.14")

assert all(
    0 <= row["sold_rooms"] <= capacity
    for row in daily.values()
)


# ==========================================
# EXPORT PORTABLE DATASET
# ==========================================

DATA_DIR.mkdir(exist_ok=True)

with OUTPUT_FILE.open(
    "w",
    newline="",
    encoding="utf-8"
) as file:

    writer = csv.DictWriter(
        file,
        fieldnames=[
            "date",
            "available_rooms",
            "sold_rooms",
            "guest_nights",
            "arrivals",
            "departures",
            "room_revenue"
        ]
    )

    writer.writeheader()

    writer.writerows(
        daily.values()
    )


# ==========================================
# OUTPUT SUMMARY
# ==========================================

print("=" * 50)
print("TITAN | ATLAS DATA INTEGRATION")
print("=" * 50)

print(f"Hotel capacity: {capacity}")
print(f"Analysis days: {len(daily)}")

print(
    f"Available room nights: "
    f"{total_available:,}"
)

print(
    f"Sold room nights: "
    f"{total_sold:,}"
)

print(
    f"Guest nights: "
    f"{total_guests:,}"
)

print(f"Occupancy: {occupancy:.2f}%")

print(f"ADR: EUR {adr:.2f}")

print(f"RevPAR: EUR {revpar:.2f}")

print(
    f"Room revenue: EUR "
    f"{total_revenue:,.2f}"
)

print()
print("Financial reconciliation passed.")
print("Atlas data exported successfully.")
print(f"Output: {OUTPUT_FILE}")

print("=" * 50)
