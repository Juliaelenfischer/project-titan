
import sqlite3
import pandas as pd

from pathlib import Path
from contextlib import closing


DB_PATH = Path(__file__).resolve().parent / "titan.db"


# ==========================================
# LOAD FINANCIAL DATA
# ==========================================

def load_financial_data():

    if not DB_PATH.is_file():

        raise FileNotFoundError(
            "TITAN database was not found."
        )

    with closing(
        sqlite3.connect(DB_PATH)
    ) as connection:

        entries = pd.read_sql_query("""

            SELECT
                f.entry_date,
                f.scenario,
                f.account_code,
                f.amount_cents,
                a.account_name,
                a.account_type,
                a.cost_behavior,
                d.department_id,
                d.department_name,
                d.department_type

            FROM financial_entries AS f

            JOIN accounts AS a
            ON f.account_code = a.account_code

            JOIN departments AS d
            ON a.department_id = d.department_id

            ORDER BY f.entry_date

        """, connection)

        activity = pd.read_sql_query("""

            SELECT *
            FROM daily_activity
            ORDER BY activity_date

        """, connection)

    entries["entry_date"] = pd.to_datetime(
        entries["entry_date"]
    )

    activity["activity_date"] = pd.to_datetime(
        activity["activity_date"]
    )

    return entries, activity


# ==========================================
# FILTER FINANCIAL PERIOD
# ==========================================

def filter_period(
    entries,
    activity,
    start_date,
    end_date,
    scenario="Actual"
):

    start = pd.Timestamp(start_date)
    end = pd.Timestamp(end_date)

    financial = entries[
        (entries["scenario"] == scenario)
        & entries["entry_date"].between(
            start, end
        )
    ].copy()

    operational = activity[
        (activity["scenario"] == scenario)
        & activity["activity_date"].between(
            start, end
        )
    ].copy()

    return financial, operational


# ==========================================
# SAFE FINANCIAL RATIOS
# ==========================================

def safe_divide(numerator, denominator):

    return (
        numerator / denominator
        if denominator != 0
        else 0.0
    )


# ==========================================
# PROFIT AND LOSS CALCULATIONS
# ==========================================

def calculate_pnl(entries, activity):

    if entries.empty or activity.empty:

        raise ValueError(
            "No financial data for this period."
        )

    if (
        entries["scenario"].nunique() != 1
        or activity["scenario"].nunique() != 1
        or entries["scenario"].iloc[0]
        != activity["scenario"].iloc[0]
    ):

        raise ValueError(
            "Select one financial scenario."
        )

    revenue = entries[
        entries["account_type"] == "Revenue"
    ]

    expenses = entries[
        entries["account_type"] == "Expense"
    ]


    def account_total(code):

        return int(
            entries.loc[
                entries["account_code"] == code,
                "amount_cents"
            ].sum()
        )


    # All financial calculations use cents.

    room_revenue = account_total("1000")

    food_revenue = account_total("1100")

    beverage_revenue = account_total("1110")

    fb_revenue = (
        food_revenue + beverage_revenue
    )

    spa_revenue = account_total("1200")

    other_revenue = account_total("1300")

    total_revenue = int(
        revenue["amount_cents"].sum()
    )

    departmental_expenses = int(
        expenses.loc[
            expenses["department_type"]
            == "Operated",
            "amount_cents"
        ].sum()
    )

    departmental_profit = (
        total_revenue
        - departmental_expenses
    )

    undistributed_expenses = int(
        expenses.loc[
            expenses["department_type"]
            == "Support",
            "amount_cents"
        ].sum()
    )

    operating_expenses = (
        departmental_expenses
        + undistributed_expenses
    )

    gop = (
        departmental_profit
        - undistributed_expenses
    )

    management_fees = int(
        expenses.loc[
            expenses["department_id"] == "MGMT",
            "amount_cents"
        ].sum()
    )

    property_expenses = int(
        expenses.loc[
            expenses["department_id"]
            == "PROPERTY",
            "amount_cents"
        ].sum()
    )

    total_expenses = (
        operating_expenses
        + management_fees
        + property_expenses
    )

    ebitda = (
        gop
        - management_fees
        - property_expenses
    )


    # Labor expenses are already included
    # in departmental and support expenses.

    labor_cost = int(
        expenses.loc[
            expenses["account_name"].isin([
                "Fixed Labor Costs",
                "Variable Labor Costs"
            ]),
            "amount_cents"
        ].sum()
    )

    fixed_costs = int(
        expenses.loc[
            expenses["cost_behavior"] == "Fixed",
            "amount_cents"
        ].sum()
    )

    variable_costs = int(
        expenses.loc[
            expenses["cost_behavior"] == "Variable",
            "amount_cents"
        ].sum()
    )


    # Operational activity

    available_rooms = int(
        activity["available_rooms"].sum()
    )

    sold_rooms = int(
        activity["sold_rooms"].sum()
    )

    guest_nights = int(
        activity["guest_nights"].sum()
    )


    # Exact financial reconciliation

    assert total_revenue == (
        room_revenue
        + fb_revenue
        + spa_revenue
        + other_revenue
    )

    assert total_expenses == int(
        expenses["amount_cents"].sum()
    )

    assert total_expenses == (
        fixed_costs + variable_costs
    )

    assert ebitda == (
        total_revenue - total_expenses
    )

    assert 0 <= sold_rooms <= available_rooms


    # Convert cents to euros for reporting.

    return {

        "room_revenue": room_revenue / 100,

        "fb_revenue": fb_revenue / 100,

        "spa_revenue": spa_revenue / 100,

        "other_revenue": other_revenue / 100,

        "total_revenue": total_revenue / 100,

        "departmental_expenses":
            departmental_expenses / 100,

        "departmental_profit":
            departmental_profit / 100,

        "undistributed_expenses":
            undistributed_expenses / 100,

        "operating_expenses":
            operating_expenses / 100,

        "gop": gop / 100,

        "management_fees":
            management_fees / 100,

        "property_expenses":
            property_expenses / 100,

        "total_expenses":
            total_expenses / 100,

        "ebitda": ebitda / 100,

        "labor_cost": labor_cost / 100,

        "fixed_costs": fixed_costs / 100,

        "variable_costs": variable_costs / 100,

        "available_rooms": available_rooms,

        "sold_rooms": sold_rooms,

        "guest_nights": guest_nights,

        "occupancy": safe_divide(
            sold_rooms, available_rooms
        ) * 100,

        "adr": safe_divide(
            room_revenue / 100, sold_rooms
        ),

        "revpar": safe_divide(
            room_revenue / 100, available_rooms
        ),

        "trevpar": safe_divide(
            total_revenue / 100, available_rooms
        ),

        "goppar": safe_divide(
            gop / 100, available_rooms
        ),

        "gop_margin": safe_divide(
            gop, total_revenue
        ) * 100,

        "ebitda_margin": safe_divide(
            ebitda, total_revenue
        ) * 100,

        "labor_cost_pct": safe_divide(
            labor_cost, total_revenue
        ) * 100,

        "cost_per_occupied_room": safe_divide(
            operating_expenses / 100,
            sold_rooms
        )
    }


# ==========================================
# MONTHLY PROFIT AND LOSS
# ==========================================

def monthly_pnl(
    entries,
    activity,
    scenario="Actual"
):

    financial = entries[
        entries["scenario"] == scenario
    ].copy()

    operational = activity[
        activity["scenario"] == scenario
    ].copy()

    financial["month"] = (
        financial["entry_date"].dt.strftime(
            "%Y-%m"
        )
    )

    operational["month"] = (
        operational["activity_date"].dt.strftime(
            "%Y-%m"
        )
    )

    records = []

    for month in sorted(
        operational["month"].unique()
    ):

        summary = calculate_pnl(

            financial[
                financial["month"] == month
            ],

            operational[
                operational["month"] == month
            ]

        )

        records.append({
            "month": month,
            "scenario": scenario,
            **summary
        })

    return pd.DataFrame(records)


# ==========================================
# P&L REPORT STRUCTURE
# ==========================================

PNL_LINES = [

    ("Room Revenue", "room_revenue", False),

    ("Food & Beverage Revenue",
     "fb_revenue", False),

    ("Spa Revenue", "spa_revenue", False),

    ("Other Operating Revenue",
     "other_revenue", False),

    ("TOTAL OPERATING REVENUE",
     "total_revenue", False),

    ("Departmental Expenses",
     "departmental_expenses", True),

    ("TOTAL DEPARTMENTAL PROFIT",
     "departmental_profit", False),

    ("Undistributed Operating Expenses",
     "undistributed_expenses", True),

    ("GROSS OPERATING PROFIT",
     "gop", False),

    ("Management Fees",
     "management_fees", True),

    ("Property Expenses",
     "property_expenses", True),

    ("TOTAL EXPENSES",
     "total_expenses", True),

    ("SIMPLIFIED EBITDA",
     "ebitda", False)
]


# ==========================================
# ACTUAL VS BUDGET
# ==========================================

def compare_pnl(actual, budget):

    records = []

    for label, key, is_expense in PNL_LINES:

        actual_value = actual[key]

        budget_value = budget[key]

        variance = (
            actual_value - budget_value
        )

        favorable = (
            -variance
            if is_expense
            else variance
        )

        records.append({

            "line_item": label,

            "actual": actual_value,

            "budget": budget_value,

            "variance": variance,

            "variance_pct": safe_divide(
                variance, abs(budget_value)
            ) * 100,

            "favorable_variance": favorable,

            "status": (

                "Favorable"

                if favorable > 0.005

                else "Unfavorable"

                if favorable < -0.005

                else "On Budget"
            )
        })

    return pd.DataFrame(records)


# ==========================================
# VALIDATION AND OUTPUT
# ==========================================

if __name__ == "__main__":

    entries, activity = load_financial_data()

    actual_entries, actual_activity = (
        filter_period(
            entries,
            activity,
            "2026-01-01",
            "2026-11-30",
            "Actual"
        )
    )

    budget_entries, budget_activity = (
        filter_period(
            entries,
            activity,
            "2026-01-01",
            "2026-11-30",
            "Budget"
        )
    )

    actual = calculate_pnl(
        actual_entries,
        actual_activity
    )

    budget = calculate_pnl(
        budget_entries,
        budget_activity
    )

    comparison = compare_pnl(
        actual, budget
    )

    monthly = monthly_pnl(
        entries,
        activity,
        "Actual"
    )


    # Validate financial totals.

    assert round(
        actual["room_revenue"] * 100
    ) == 703143014

    assert round(
        actual["total_revenue"] * 100
    ) == 921364397

    assert round(
        actual["ebitda"] * 100
    ) == 197311981

    assert round(
        budget["ebitda"] * 100
    ) == 221674673

    assert len(monthly) == 11

    for key in [
        "total_revenue",
        "total_expenses",
        "gop",
        "ebitda"
    ]:

        assert sum(
            round(value * 100)
            for value in monthly[key]
        ) == round(actual[key] * 100)


    print("=" * 60)
    print("TITAN | PROFIT AND LOSS STATEMENT")
    print("=" * 60)

    for label, key, is_expense in PNL_LINES:

        print(
            f"{label}: "
            f"EUR {actual[key]:,.2f}"
        )

    print()
    print("=" * 60)
    print("TITAN | EXECUTIVE FINANCIAL KPIs")
    print("=" * 60)

    print(
        f"Occupancy: "
        f"{actual['occupancy']:.2f}%"
    )

    print(
        f"ADR: EUR "
        f"{actual['adr']:.2f}"
    )

    print(
        f"RevPAR: EUR "
        f"{actual['revpar']:.2f}"
    )

    print(
        f"TRevPAR: EUR "
        f"{actual['trevpar']:.2f}"
    )

    print(
        f"GOPPAR: EUR "
        f"{actual['goppar']:.2f}"
    )

    print(
        f"GOP Margin: "
        f"{actual['gop_margin']:.2f}%"
    )

    print(
        f"EBITDA Margin: "
        f"{actual['ebitda_margin']:.2f}%"
    )

    print(
        f"Labor Costs: EUR "
        f"{actual['labor_cost']:,.2f}"
    )

    print(
        f"Labor Cost Ratio: "
        f"{actual['labor_cost_pct']:.2f}%"
    )

    print(
        f"Fixed Costs: EUR "
        f"{actual['fixed_costs']:,.2f}"
    )

    print(
        f"Variable Costs: EUR "
        f"{actual['variable_costs']:,.2f}"
    )

    print(
        f"Operating Cost per Occupied Room: "
        f"EUR {actual['cost_per_occupied_room']:.2f}"
    )

    print()
    print("=" * 60)
    print("TITAN | ACTUAL VS BUDGET")
    print("=" * 60)

    print(
        comparison.round(2)
        .to_string(index=False)
    )

    print()
    print("Atlas reconciliation: passed")
    print("Financial reconciliation: passed")
    print("Monthly reconciliation: passed")
    print("TITAN P&L validation passed.")
