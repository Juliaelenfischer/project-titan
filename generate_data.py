
import csv
import sqlite3
import random

from pathlib import Path
from datetime import date, timedelta
from calendar import monthrange
from decimal import Decimal, ROUND_HALF_UP
from contextlib import closing

from init_db import initialize_database


# ==========================================
# CONFIGURATION
# ==========================================

PROJECT_DIR = Path(__file__).resolve().parent

DB_PATH = PROJECT_DIR / "titan.db"

SOURCE_FILE = (
    PROJECT_DIR / "data" / "atlas_daily.csv"
)

START_DATE = date(2026, 1, 1)
END_DATE = date(2026, 11, 30)

CAPACITY = 180

rng = random.Random(42)


# ==========================================
# INDEPENDENT BUDGET ASSUMPTIONS
# ==========================================

BUDGET_OCCUPANCY = {
    1: 0.60,
    2: 0.63,
    3: 0.70,
    4: 0.75,
    5: 0.80,
    6: 0.87,
    7: 0.92,
    8: 0.95,
    9: 0.88,
    10: 0.76,
    11: 0.65
}

BUDGET_ADR = {
    1: 108,
    2: 112,
    3: 125,
    4: 135,
    5: 145,
    6: 165,
    7: 185,
    8: 195,
    9: 170,
    10: 140,
    11: 120
}


# ==========================================
# LABOR ASSUMPTIONS
# ==========================================

# Department:
# fixed daily hours, variable hours per driver,
# loaded hourly labor cost, activity driver

LABOR_RULES = {

    "ROOMS": (
        105, 0.56, 16.50, "sold_rooms"
    ),

    "FB": (
        72, 0.26, 15.80, "guest_nights"
    ),

    "SPA": (
        20, 0.035, 18.00, "guest_nights"
    ),

    "OTHER": (
        8, 0.018, 15.00, "sold_rooms"
    ),

    "ADMIN": (
        42, 0.020, 22.00, "sold_rooms"
    ),

    "SALES": (
        24, 0.000, 20.00, "sold_rooms"
    ),

    "MAINT": (
        38, 0.070, 19.00, "sold_rooms"
    ),

    "IT": (
        12, 0.015, 23.00, "sold_rooms"
    )
}


# ==========================================
# FINANCIAL PRECISION
# ==========================================

def to_cents(amount):

    return int(
        (
            Decimal(str(amount)) * 100
        ).quantize(
            Decimal("1"),
            rounding=ROUND_HALF_UP
        )
    )


def monthly_daily_cost(amount, day):

    total_cents = to_cents(amount)

    days_in_month = monthrange(
        day.year,
        day.month
    )[1]

    base, remainder = divmod(
        total_cents,
        days_in_month
    )

    return base + int(
        day.day <= remainder
    )


# ==========================================
# LOAD ATLAS DATA
# ==========================================

def load_atlas_data():

    if not SOURCE_FILE.is_file():

        raise FileNotFoundError(
            f"Missing source file: {SOURCE_FILE}"
        )

    records = []

    with SOURCE_FILE.open(
        encoding="utf-8",
        newline=""
    ) as file:

        reader = csv.DictReader(file)

        for row in reader:

            records.append({

                "date": date.fromisoformat(
                    row["date"]
                ),

                "available_rooms": int(
                    row["available_rooms"]
                ),

                "sold_rooms": int(
                    row["sold_rooms"]
                ),

                "guest_nights": int(
                    row["guest_nights"]
                ),

                "arrivals": int(
                    row["arrivals"]
                ),

                "departures": int(
                    row["departures"]
                ),

                "room_revenue_cents": to_cents(
                    row["room_revenue"]
                )
            })

    records.sort(
        key=lambda row: row["date"]
    )

    expected_dates = [

        START_DATE + timedelta(days=index)

        for index in range(
            (END_DATE - START_DATE).days + 1
        )
    ]

    assert [
        row["date"] for row in records
    ] == expected_dates

    assert len(records) == 334

    assert all(
        row["available_rooms"] == CAPACITY
        for row in records
    )

    assert sum(
        row["sold_rooms"]
        for row in records
    ) == 47940

    assert sum(
        row["room_revenue_cents"]
        for row in records
    ) == 703143014

    return records


# ==========================================
# GENERATE BUDGET ACTIVITY
# ==========================================

def create_budget(day):

    occupancy = BUDGET_OCCUPANCY[
        day.month
    ]

    adr = BUDGET_ADR[
        day.month
    ]

    sold = round(
        CAPACITY * occupancy
    )

    return {

        "date": day,

        "available_rooms": CAPACITY,

        "sold_rooms": sold,

        "guest_nights": round(
            sold * 1.55
        ),

        "arrivals": round(
            sold / 3
        ),

        "departures": round(
            sold / 3
        ),

        "room_revenue_cents": to_cents(
            sold * adr
        )
    }


# ==========================================
# GENERATE DAILY FINANCIAL ENTRIES
# ==========================================

def generate_financial_day(
    activity,
    scenario
):

    day = activity["date"]

    is_actual = scenario == "Actual"

    sold = activity["sold_rooms"]

    guests = activity["guest_nights"]

    departures = activity["departures"]

    room_revenue = (
        activity["room_revenue_cents"] / 100
    )

    amounts = {}

    labor_records = []


    def variation(low=0.90, high=1.10):

        if is_actual:

            return rng.uniform(low, high)

        return 1.0


    def add(code, amount):

        amounts[code] = to_cents(amount)


    def fixed(code, monthly_amount):

        amounts[code] = monthly_daily_cost(
            monthly_amount,
            day
        )


    # ======================================
    # OPERATING REVENUE
    # ======================================

    amounts["1000"] = (
        activity["room_revenue_cents"]
    )

    food_revenue = (
        guests * 16.50 * variation()
    )

    beverage_revenue = (
        guests * 7.50 * variation()
    )

    spa_revenue = (
        guests * 4.20 * variation()
    )

    other_revenue = (
        sold * 3.25 * variation()
    )

    add("1100", food_revenue)
    add("1110", beverage_revenue)
    add("1200", spa_revenue)
    add("1300", other_revenue)

    total_revenue = sum(
        amounts.values()
    ) / 100


    # ======================================
    # ROOMS EXPENSES
    # ======================================

    commission_rate = (
        0.12 * variation(0.90, 1.10)
        if is_actual
        else 0.11
    )

    add(
        "2000",
        room_revenue * commission_rate
    )

    add(
        "2010",
        sold * 3.80 * variation()
    )

    add(
        "2020",
        sold * 1.40 * variation()
    )

    add(
        "2030",
        (sold * 0.85 + departures * 1.20)
        * variation()
    )

    fixed("2040", 3500)


    # ======================================
    # FOOD & BEVERAGE EXPENSES
    # ======================================

    food_cost_rate = (
        0.32 if is_actual else 0.30
    )

    beverage_cost_rate = (
        0.25 if is_actual else 0.23
    )

    add(
        "2100",
        food_revenue
        * food_cost_rate
        * variation(0.95, 1.05)
    )

    add(
        "2110",
        beverage_revenue
        * beverage_cost_rate
        * variation(0.95, 1.05)
    )

    add(
        "2120",
        guests * 0.90 * variation()
    )

    fixed("2130", 2800)


    # ======================================
    # SPA & OTHER EXPENSES
    # ======================================

    add(
        "2200",
        spa_revenue * 0.22 * variation()
    )

    fixed("2210", 1600)

    add(
        "2300",
        other_revenue * 0.28 * variation()
    )


    # ======================================
    # ADMINISTRATION & GENERAL
    # ======================================

    fixed("3000", 9500)

    fixed("3010", 4200)

    add(
        "3020",
        total_revenue * 0.011
    )


    # ======================================
    # SALES & MARKETING
    # ======================================

    fixed("3100", 11000)

    campaign_budget = (
        6500
        if day.month in [3, 4, 5, 9]
        else 3500
    )

    fixed("3110", campaign_budget)


    # ======================================
    # MAINTENANCE
    # ======================================

    fixed("3200", 6500)

    add(
        "3210",
        sold * 2.10 * variation(0.70, 1.40)
    )

    fixed("3220", 7800)


    # ======================================
    # IT & SYSTEMS
    # ======================================

    fixed("3300", 4200)

    fixed("3310", 2200)


    # ======================================
    # UTILITIES
    # ======================================

    fixed("3400", 14000)

    energy_factor = (

        1.25

        if day.month in [6, 7, 8]

        else 1.15

        if day.month in [1, 2, 11]

        else 1.00
    )

    add(
        "3410",
        sold * 4.20
        * energy_factor
        * variation()
    )

    add(
        "3420",
        guests * 1.10 * variation()
    )


    # ======================================
    # BELOW GOP EXPENSES
    # ======================================

    add(
        "4000",
        total_revenue * 0.03
    )

    fixed("4100", 4500)

    fixed("4110", 6200)

    fixed("4120", 55000)


    # ======================================
    # LABOR COSTS
    # ======================================

    for index, (department, rule) in enumerate(
        LABOR_RULES.items()
    ):

        (
            fixed_hours,
            variable_rate,
            hourly_cost,
            driver
        ) = rule

        variable_hours = (
            activity[driver]
            * variable_rate
        )

        if department == "ROOMS":

            variable_hours += (
                departures * 0.35
            )

        variable_hours *= variation(
            0.92, 1.12
        )

        variable_hours = round(
            variable_hours,
            2
        )

        wage_factor = (
            1.04 if is_actual else 1.0
        )

        fixed_cost = to_cents(
            fixed_hours
            * hourly_cost
            * wage_factor
        )

        variable_cost = to_cents(
            variable_hours
            * hourly_cost
            * wage_factor
            * 1.05
        )

        fixed_account = str(
            5000 + index * 10
        )

        variable_account = str(
            5001 + index * 10
        )

        amounts[fixed_account] = (
            fixed_cost
        )

        amounts[variable_account] = (
            variable_cost
        )

        labor_records.append((

            day.isoformat(),
            scenario,
            department,
            fixed_hours,
            variable_hours,
            fixed_cost,
            variable_cost

        ))

    financial_records = [

        (
            day.isoformat(),
            scenario,
            account,
            amount
        )

        for account, amount
        in amounts.items()
    ]

    activity_record = (

        day.isoformat(),
        scenario,
        activity["available_rooms"],
        sold,
        guests,
        activity["arrivals"],
        departures

    )

    return (
        activity_record,
        financial_records,
        labor_records
    )


# ==========================================
# DATABASE VALIDATION
# ==========================================

def validate_database(connection):

    cursor = connection.cursor()

    account_count = cursor.execute(
        "SELECT COUNT(*) FROM accounts"
    ).fetchone()[0]

    expected_activity = 334 * 2

    expected_financial = (
        expected_activity
        * account_count
    )

    expected_labor = (
        expected_activity
        * len(LABOR_RULES)
    )

    activity_count = cursor.execute(
        "SELECT COUNT(*) FROM daily_activity"
    ).fetchone()[0]

    financial_count = cursor.execute(
        "SELECT COUNT(*) FROM financial_entries"
    ).fetchone()[0]

    labor_count = cursor.execute(
        "SELECT COUNT(*) FROM labor"
    ).fetchone()[0]

    assert activity_count == expected_activity

    assert financial_count == expected_financial

    assert labor_count == expected_labor

    room_revenue = cursor.execute("""

        SELECT SUM(amount_cents)
        FROM financial_entries

        WHERE scenario = 'Actual'
        AND account_code = '1000'

    """).fetchone()[0]

    assert room_revenue == 703143014

    sold_rooms = cursor.execute("""

        SELECT SUM(sold_rooms)
        FROM daily_activity
        WHERE scenario = 'Actual'

    """).fetchone()[0]

    assert sold_rooms == 47940

    labor_total = cursor.execute("""

        SELECT SUM(
            fixed_cost_cents
            + variable_cost_cents
        )

        FROM labor

    """).fetchone()[0]

    financial_labor = cursor.execute("""

        SELECT SUM(f.amount_cents)

        FROM financial_entries AS f

        JOIN accounts AS a
        ON f.account_code = a.account_code

        WHERE a.account_name IN (
            'Fixed Labor Costs',
            'Variable Labor Costs'
        )

    """).fetchone()[0]

    assert labor_total == financial_labor

    foreign_key_errors = cursor.execute(
        "PRAGMA foreign_key_check"
    ).fetchall()

    assert not foreign_key_errors

    integrity = cursor.execute(
        "PRAGMA integrity_check"
    ).fetchone()[0]

    assert integrity == "ok"

    return (
        activity_count,
        financial_count,
        labor_count
    )


# ==========================================
# DATA GENERATION
# ==========================================

def generate_data():

    rng.seed(42)

    initialize_database()

    source = load_atlas_data()

    activity_records = []

    financial_records = []

    labor_records = []

    with closing(
        sqlite3.connect(DB_PATH)
    ) as connection:

        connection.execute(
            "PRAGMA foreign_keys = ON"
        )

        existing = connection.execute("""

            SELECT
                (SELECT COUNT(*) FROM daily_activity)
                + (SELECT COUNT(*) FROM financial_entries)
                + (SELECT COUNT(*) FROM labor)

        """).fetchone()[0]

        if existing:

            validate_database(connection)

            print()
            print("Database already contains valid data.")
            print("Generation skipped to prevent duplicates.")

            return

        valid_accounts = {

            row[0]

            for row in connection.execute(
                "SELECT account_code FROM accounts"
            )
        }

        for actual in source:

            budget = create_budget(
                actual["date"]
            )

            for scenario, activity in [

                ("Actual", actual),

                ("Budget", budget)

            ]:

                (
                    activity_record,
                    entries,
                    labor
                ) = generate_financial_day(
                    activity,
                    scenario
                )

                generated_accounts = {
                    row[2] for row in entries
                }

                assert (
                    generated_accounts
                    == valid_accounts
                )

                assert len(entries) == len(
                    valid_accounts
                )

                activity_records.append(
                    activity_record
                )

                financial_records.extend(
                    entries
                )

                labor_records.extend(
                    labor
                )

        # All inserts and validation are performed
        # inside a single database transaction.

        with connection:

            connection.executemany("""

                INSERT INTO daily_activity
                VALUES (?, ?, ?, ?, ?, ?, ?)

            """, activity_records)

            connection.executemany("""

                INSERT INTO financial_entries
                VALUES (?, ?, ?, ?)

            """, financial_records)

            connection.executemany("""

                INSERT INTO labor
                VALUES (?, ?, ?, ?, ?, ?, ?)

            """, labor_records)

            (
                activity_count,
                financial_count,
                labor_count
            ) = validate_database(connection)

        print()
        print("=" * 55)
        print("TITAN | FINANCIAL DATA GENERATION")
        print("=" * 55)

        print(f"Analysis days: {len(source)}")
        print("Scenarios: Actual and Budget")

        print(
            f"Daily activity records: "
            f"{activity_count:,}"
        )

        print(
            f"Financial entries: "
            f"{financial_count:,}"
        )

        print(
            f"Labor records: "
            f"{labor_count:,}"
        )

        print()

        for scenario in ["Actual", "Budget"]:

            revenue, expenses = connection.execute("""

                SELECT

                    SUM(
                        CASE
                        WHEN a.account_type = 'Revenue'
                        THEN f.amount_cents
                        ELSE 0
                        END
                    ),

                    SUM(
                        CASE
                        WHEN a.account_type = 'Expense'
                        THEN f.amount_cents
                        ELSE 0
                        END
                    )

                FROM financial_entries AS f

                JOIN accounts AS a
                ON f.account_code = a.account_code

                WHERE f.scenario = ?

            """, (scenario,)).fetchone()

            print(f"{scenario.upper()}")

            print(
                f"Total operating revenue: "
                f"EUR {revenue / 100:,.2f}"
            )

            print(
                f"Total modeled expenses: "
                f"EUR {expenses / 100:,.2f}"
            )

            print(
                f"Simplified EBITDA: "
                f"EUR {(revenue - expenses) / 100:,.2f}"
            )

            print()

        print("Atlas revenue reconciliation: passed")
        print("Labor cost reconciliation: passed")
        print("Database integrity: passed")
        print("TITAN financial data generated successfully.")


if __name__ == "__main__":

    generate_data()
