
import sqlite3

from pathlib import Path
from contextlib import closing


DB_PATH = Path(__file__).resolve().parent / "titan.db"


# ==========================================
# DEPARTMENTS
# ==========================================

DEPARTMENTS = [
    ("ROOMS", "Rooms", "Operated"),
    ("FB", "Food & Beverage", "Operated"),
    ("SPA", "Spa & Wellness", "Operated"),
    ("OTHER", "Other Operated Departments", "Operated"),

    ("ADMIN", "Administration & General", "Support"),
    ("SALES", "Sales & Marketing", "Support"),
    ("MAINT", "Maintenance", "Support"),
    ("IT", "IT & Systems", "Support"),
    ("UTIL", "Utilities", "Support"),

    ("MGMT", "Management Fees", "Below GOP"),
    ("PROPERTY", "Property Expenses", "Below GOP")
]


# ==========================================
# CHART OF ACCOUNTS
# ==========================================

ACCOUNTS = [

    # Operating revenue

    ("1000", "Room Revenue",
     "ROOMS", "Revenue", "Variable"),

    ("1100", "Food Revenue",
     "FB", "Revenue", "Variable"),

    ("1110", "Beverage Revenue",
     "FB", "Revenue", "Variable"),

    ("1200", "Spa Treatment Revenue",
     "SPA", "Revenue", "Variable"),

    ("1300", "Other Operating Revenue",
     "OTHER", "Revenue", "Variable"),


    # Rooms expenses

    ("2000", "Distribution Commissions",
     "ROOMS", "Expense", "Variable"),

    ("2010", "Laundry & Linen",
     "ROOMS", "Expense", "Variable"),

    ("2020", "Guest Amenities",
     "ROOMS", "Expense", "Variable"),

    ("2030", "Cleaning Supplies",
     "ROOMS", "Expense", "Variable"),

    ("2040", "Rooms Operating Supplies",
     "ROOMS", "Expense", "Fixed"),


    # Food & Beverage expenses

    ("2100", "Food Cost",
     "FB", "Expense", "Variable"),

    ("2110", "Beverage Cost",
     "FB", "Expense", "Variable"),

    ("2120", "Restaurant Supplies",
     "FB", "Expense", "Variable"),

    ("2130", "Kitchen Equipment & Supplies",
     "FB", "Expense", "Fixed"),


    # Spa expenses

    ("2200", "Treatment Products",
     "SPA", "Expense", "Variable"),

    ("2210", "Spa Operating Supplies",
     "SPA", "Expense", "Fixed"),


    # Other departmental expenses

    ("2300", "Other Direct Costs",
     "OTHER", "Expense", "Variable"),


    # Administration & General

    ("3000", "Professional Services",
     "ADMIN", "Expense", "Fixed"),

    ("3010", "Office & Administration",
     "ADMIN", "Expense", "Fixed"),

    ("3020", "Payment Processing Fees",
     "ADMIN", "Expense", "Variable"),


    # Sales & Marketing

    ("3100", "Advertising & Marketing",
     "SALES", "Expense", "Fixed"),

    ("3110", "Marketing Campaign Costs",
     "SALES", "Expense", "Fixed"),


    # Maintenance

    ("3200", "Preventive Maintenance",
     "MAINT", "Expense", "Fixed"),

    ("3210", "Repairs & Spare Parts",
     "MAINT", "Expense", "Variable"),

    ("3220", "Maintenance Contracts",
     "MAINT", "Expense", "Fixed"),


    # IT & Systems

    ("3300", "Software Subscriptions",
     "IT", "Expense", "Fixed"),

    ("3310", "IT Infrastructure",
     "IT", "Expense", "Fixed"),


    # Utilities

    ("3400", "Base Energy Consumption",
     "UTIL", "Expense", "Fixed"),

    ("3410", "Variable Energy Consumption",
     "UTIL", "Expense", "Variable"),

    ("3420", "Water Consumption",
     "UTIL", "Expense", "Variable"),


    # Expenses below GOP

    ("4000", "Management Fees",
     "MGMT", "Expense", "Variable"),

    ("4100", "Property Insurance",
     "PROPERTY", "Expense", "Fixed"),

    ("4110", "Property Taxes",
     "PROPERTY", "Expense", "Fixed"),

    ("4120", "Property Rent",
     "PROPERTY", "Expense", "Fixed")
]


# ==========================================
# LABOR ACCOUNTS
# ==========================================

LABOR_DEPARTMENTS = [
    "ROOMS",
    "FB",
    "SPA",
    "OTHER",
    "ADMIN",
    "SALES",
    "MAINT",
    "IT"
]

for index, department in enumerate(
    LABOR_DEPARTMENTS
):

    ACCOUNTS.extend([

        (
            str(5000 + index * 10),
            "Fixed Labor Costs",
            department,
            "Expense",
            "Fixed"
        ),

        (
            str(5001 + index * 10),
            "Variable Labor Costs",
            department,
            "Expense",
            "Variable"
        )

    ])


# ==========================================
# DATABASE INITIALIZATION
# ==========================================

def initialize_database():

    with closing(
        sqlite3.connect(DB_PATH)
    ) as connection:

        connection.execute(
            "PRAGMA foreign_keys = ON"
        )

        cursor = connection.cursor()

        cursor.executescript("""

        CREATE TABLE IF NOT EXISTS departments (

            department_id TEXT PRIMARY KEY,

            department_name TEXT NOT NULL,

            department_type TEXT NOT NULL,

            CHECK (
                department_type IN (
                    'Operated',
                    'Support',
                    'Below GOP'
                )
            )

        );


        CREATE TABLE IF NOT EXISTS accounts (

            account_code TEXT PRIMARY KEY,

            account_name TEXT NOT NULL,

            department_id TEXT NOT NULL,

            account_type TEXT NOT NULL,

            cost_behavior TEXT NOT NULL,

            FOREIGN KEY (department_id)
                REFERENCES departments(department_id),

            CHECK (
                account_type IN (
                    'Revenue',
                    'Expense'
                )
            ),

            CHECK (
                cost_behavior IN (
                    'Fixed',
                    'Variable'
                )
            )

        );


        CREATE TABLE IF NOT EXISTS daily_activity (

            activity_date TEXT NOT NULL,

            scenario TEXT NOT NULL,

            available_rooms INTEGER NOT NULL,

            sold_rooms INTEGER NOT NULL,

            guest_nights INTEGER NOT NULL,

            arrivals INTEGER NOT NULL,

            departures INTEGER NOT NULL,

            PRIMARY KEY (
                activity_date,
                scenario
            ),

            CHECK (
                scenario IN (
                    'Actual',
                    'Budget'
                )
            ),

            CHECK (available_rooms > 0),

            CHECK (
                sold_rooms >= 0
                AND sold_rooms <= available_rooms
            ),

            CHECK (guest_nights >= 0),

            CHECK (arrivals >= 0),

            CHECK (departures >= 0)

        );


        CREATE TABLE IF NOT EXISTS financial_entries (

            entry_date TEXT NOT NULL,

            scenario TEXT NOT NULL,

            account_code TEXT NOT NULL,

            amount_cents INTEGER NOT NULL,

            PRIMARY KEY (
                entry_date,
                scenario,
                account_code
            ),

            FOREIGN KEY (account_code)
                REFERENCES accounts(account_code),

            FOREIGN KEY (entry_date, scenario)
                REFERENCES daily_activity(
                    activity_date,
                    scenario
                ),

            CHECK (amount_cents >= 0)

        );


        CREATE TABLE IF NOT EXISTS labor (

            work_date TEXT NOT NULL,

            scenario TEXT NOT NULL,

            department_id TEXT NOT NULL,

            fixed_hours REAL NOT NULL,

            variable_hours REAL NOT NULL,

            fixed_cost_cents INTEGER NOT NULL,

            variable_cost_cents INTEGER NOT NULL,

            PRIMARY KEY (
                work_date,
                scenario,
                department_id
            ),

            FOREIGN KEY (department_id)
                REFERENCES departments(department_id),

            FOREIGN KEY (work_date, scenario)
                REFERENCES daily_activity(
                    activity_date,
                    scenario
                ),

            CHECK (fixed_hours >= 0),

            CHECK (variable_hours >= 0),

            CHECK (fixed_cost_cents >= 0),

            CHECK (variable_cost_cents >= 0)

        );


        CREATE INDEX IF NOT EXISTS idx_financial_account
        ON financial_entries(account_code);


        CREATE INDEX IF NOT EXISTS idx_financial_scenario
        ON financial_entries(scenario, entry_date);


        CREATE INDEX IF NOT EXISTS idx_labor_department
        ON labor(department_id);

        """)

        with connection:

            cursor.executemany("""

                INSERT OR IGNORE INTO departments (
                    department_id,
                    department_name,
                    department_type
                )
                VALUES (?, ?, ?)

            """, DEPARTMENTS)

            cursor.executemany("""

                INSERT OR IGNORE INTO accounts (
                    account_code,
                    account_name,
                    department_id,
                    account_type,
                    cost_behavior
                )
                VALUES (?, ?, ?, ?, ?)

            """, ACCOUNTS)

        departments_count = cursor.execute(
            "SELECT COUNT(*) FROM departments"
        ).fetchone()[0]

        accounts_count = cursor.execute(
            "SELECT COUNT(*) FROM accounts"
        ).fetchone()[0]

        integrity = cursor.execute(
            "PRAGMA integrity_check"
        ).fetchone()[0]

        foreign_key_errors = cursor.execute(
            "PRAGMA foreign_key_check"
        ).fetchall()

        assert departments_count == len(DEPARTMENTS)

        assert accounts_count == len(ACCOUNTS)

        assert integrity == "ok"

        assert not foreign_key_errors

    print("=" * 50)
    print("TITAN | FINANCIAL DATABASE")
    print("=" * 50)

    print(f"Departments: {departments_count}")
    print(f"Financial accounts: {accounts_count}")
    print("Database tables: 5")
    print(f"Database integrity: {integrity}")
    print("Foreign key validation: passed")

    print()
    print("TITAN database initialized successfully.")
    print(f"Database location: {DB_PATH}")


if __name__ == "__main__":

    initialize_database()
