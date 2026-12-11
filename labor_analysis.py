
import sqlite3

import numpy as np
import pandas as pd

from pathlib import Path
from contextlib import closing

from generate_data import LABOR_RULES

from pnl import (
    load_financial_data,
    filter_period,
    calculate_pnl,
    safe_divide
)


DB_PATH = Path(__file__).resolve().parent / "titan.db"


# ==========================================
# LOAD LABOR DATA
# ==========================================

def load_labor_data():

    with closing(
        sqlite3.connect(DB_PATH)
    ) as connection:

        labor = pd.read_sql_query("""

            SELECT
                l.*,
                d.department_name

            FROM labor AS l

            JOIN departments AS d
            ON l.department_id = d.department_id

            ORDER BY l.work_date

        """, connection)

    labor["work_date"] = pd.to_datetime(
        labor["work_date"]
    )

    return labor


# ==========================================
# FILTER LABOR PERIOD
# ==========================================

def filter_labor(
    labor,
    start_date,
    end_date,
    scenario="Actual"
):

    return labor[

        (labor["scenario"] == scenario)

        & labor["work_date"].between(

            pd.Timestamp(start_date),
            pd.Timestamp(end_date)

        )

    ].copy()


# ==========================================
# DEPARTMENT LABOR SUMMARY
# ==========================================

def labor_summary(labor, activity):

    summary = labor.groupby(

        [
            "department_id",
            "department_name"
        ],

        as_index=False

    ).agg(

        fixed_hours=("fixed_hours", "sum"),

        variable_hours=("variable_hours", "sum"),

        fixed_cost_cents=("fixed_cost_cents", "sum"),

        variable_cost_cents=(
            "variable_cost_cents", "sum"
        )

    )

    summary["total_hours"] = (

        summary["fixed_hours"]
        + summary["variable_hours"]

    )

    summary["fixed_cost"] = (

        summary["fixed_cost_cents"] / 100

    )

    summary["variable_cost"] = (

        summary["variable_cost_cents"] / 100

    )

    summary["labor_cost"] = (

        summary["fixed_cost"]
        + summary["variable_cost"]

    )

    summary["hourly_cost"] = (

        summary["labor_cost"]
        / summary["total_hours"].replace(
            0, np.nan
        )

    )

    sold_rooms = activity["sold_rooms"].sum()

    guest_nights = activity["guest_nights"].sum()

    summary["hours_per_occupied_room"] = (

        summary["total_hours"] / sold_rooms

        if sold_rooms > 0 else np.nan

    )

    summary["hours_per_guest_night"] = (

        summary["total_hours"] / guest_nights

        if guest_nights > 0 else np.nan

    )

    summary["labor_cost_share"] = (

        summary["labor_cost"]
        / summary["labor_cost"].sum()
        * 100

    )

    return summary.drop(

        columns=[
            "fixed_cost_cents",
            "variable_cost_cents"
        ]

    ).sort_values(

        "labor_cost",
        ascending=False

    )


# ==========================================
# HOTEL LABOR KPIs
# ==========================================

def hotel_labor_kpis(labor, activity, pnl):

    total_hours = (

        labor["fixed_hours"].sum()
        + labor["variable_hours"].sum()

    )

    total_cost = (

        labor["fixed_cost_cents"].sum()
        + labor["variable_cost_cents"].sum()

    ) / 100

    sold_rooms = activity["sold_rooms"].sum()

    guest_nights = activity["guest_nights"].sum()

    total_revenue = pnl["total_revenue"]

    return {

        "total_hours": total_hours,

        "labor_cost": total_cost,

        "labor_cost_pct": safe_divide(
            total_cost,
            total_revenue
        ) * 100,

        "hourly_cost": safe_divide(
            total_cost,
            total_hours
        ),

        "revenue_per_labor_hour": safe_divide(
            total_revenue,
            total_hours
        ),

        "labor_cost_per_occupied_room": safe_divide(
            total_cost,
            sold_rooms
        ),

        "hours_per_occupied_room": safe_divide(
            total_hours,
            sold_rooms
        ),

        "hours_per_guest_night": safe_divide(
            total_hours,
            guest_nights
        )

    }


# ==========================================
# FLEXIBLE BUDGET HOURS
# ==========================================

def flexible_variable_hours(
    department,
    activity
):

    (
        fixed_hours,
        variable_rate,
        hourly_cost,
        driver
    ) = LABOR_RULES[department]

    hours = (

        activity[driver]
        * variable_rate

    )

    if department == "ROOMS":

        hours = (

            hours
            + activity["departures"] * 0.35

        )

    return float(

        hours.map(
            lambda value: round(float(value), 2)
        ).sum()

    )


# ==========================================
# LABOR VARIANCE DECOMPOSITION
# ==========================================

def compare_labor(
    actual_labor,
    budget_labor,
    actual_activity,
    budget_activity
):

    if set(actual_activity["activity_date"]) != set(
        budget_activity["activity_date"]
    ):

        raise ValueError(
            "Actual and budget periods must match."
        )

    actual = labor_summary(
        actual_labor,
        actual_activity
    )

    budget = labor_summary(
        budget_labor,
        budget_activity
    ).set_index("department_id")

    records = []

    for row in actual.itertuples(index=False):

        department = row.department_id

        budget_row = budget.loc[department]

        for component in ["fixed", "variable"]:

            actual_hours = getattr(
                row,
                f"{component}_hours"
            )

            budget_hours = float(
                budget_row[f"{component}_hours"]
            )

            actual_cost = getattr(
                row,
                f"{component}_cost"
            )

            budget_cost = float(
                budget_row[f"{component}_cost"]
            )

            budget_rate = safe_divide(

                budget_cost,
                budget_hours

            )

            if component == "fixed":

                flex_hours = budget_hours

            else:

                flex_hours = flexible_variable_hours(

                    department,
                    actual_activity

                )

            # Budget hours adjusted to actual activity.

            flexible_budget = (

                flex_hours * budget_rate

            )

            # Effect of actual business volume.

            activity_variance = (

                flexible_budget - budget_cost

            )

            # Effect of hours above or below
            # the activity-adjusted budget.

            efficiency_variance = (

                (actual_hours - flex_hours)
                * budget_rate

            )

            # Effect of changes in average hourly cost.

            rate_variance = (

                actual_cost
                - actual_hours * budget_rate

            )

            total_variance = (

                actual_cost - budget_cost

            )

            records.append({

                "department_id": department,

                "department_name":
                    row.department_name,

                "labor_type": component.title(),

                "actual_hours": actual_hours,

                "budget_hours": budget_hours,

                "flexible_hours": flex_hours,

                "actual_cost": actual_cost,

                "budget_cost": budget_cost,

                "flexible_budget": flexible_budget,

                "activity_variance":
                    activity_variance,

                "efficiency_variance":
                    efficiency_variance,

                "rate_variance": rate_variance,

                "total_variance": total_variance

            })

    result = pd.DataFrame(records)

    np.testing.assert_allclose(

        result["total_variance"],

        result["activity_variance"]

        + result["efficiency_variance"]

        + result["rate_variance"],

        atol=0.01,
        rtol=0

    )

    return result


# ==========================================
# DEPARTMENT VARIANCE SUMMARY
# ==========================================

def labor_variance_summary(comparison):

    columns = [

        "actual_cost",
        "budget_cost",
        "flexible_budget",
        "activity_variance",
        "efficiency_variance",
        "rate_variance",
        "total_variance"

    ]

    summary = comparison.groupby(

        [
            "department_id",
            "department_name"
        ],

        as_index=False

    )[columns].sum()

    summary["status"] = np.select(

        [
            summary["total_variance"] > 0.005,

            summary["total_variance"] < -0.005
        ],

        [
            "Unfavorable",
            "Favorable"
        ],

        default="On Budget"

    )

    return summary.sort_values(

        "total_variance",
        ascending=False

    ).reset_index(drop=True)


# ==========================================
# VALIDATION AND OUTPUT
# ==========================================

if __name__ == "__main__":

    entries, activity = load_financial_data()

    labor = load_labor_data()

    start = "2026-01-01"
    end = "2026-11-30"

    actual_entries, actual_activity = filter_period(

        entries,
        activity,
        start,
        end,
        "Actual"

    )

    budget_entries, budget_activity = filter_period(

        entries,
        activity,
        start,
        end,
        "Budget"

    )

    actual_labor = filter_labor(

        labor,
        start,
        end,
        "Actual"

    )

    budget_labor = filter_labor(

        labor,
        start,
        end,
        "Budget"

    )

    actual_pnl = calculate_pnl(

        actual_entries,
        actual_activity

    )

    budget_pnl = calculate_pnl(

        budget_entries,
        budget_activity

    )

    actual_kpis = hotel_labor_kpis(

        actual_labor,
        actual_activity,
        actual_pnl

    )

    budget_kpis = hotel_labor_kpis(

        budget_labor,
        budget_activity,
        budget_pnl

    )

    summary = labor_summary(

        actual_labor,
        actual_activity

    )

    comparison = compare_labor(

        actual_labor,
        budget_labor,
        actual_activity,
        budget_activity

    )

    department_variances = labor_variance_summary(

        comparison

    )


    # ======================================
    # FINANCIAL RECONCILIATION
    # ======================================

    assert len(labor) == 5344

    assert len(summary) == 8

    assert len(comparison) == 16

    np.testing.assert_allclose(

        actual_kpis["labor_cost"],

        actual_pnl["labor_cost"],

        atol=0.01,
        rtol=0

    )

    np.testing.assert_allclose(

        budget_kpis["labor_cost"],

        budget_pnl["labor_cost"],

        atol=0.01,
        rtol=0

    )

    np.testing.assert_allclose(

        comparison["total_variance"].sum(),

        actual_pnl["labor_cost"]
        - budget_pnl["labor_cost"],

        atol=0.01,
        rtol=0

    )


    # ======================================
    # HOTEL LABOR PERFORMANCE
    # ======================================

    print("=" * 60)
    print("TITAN | LABOR PRODUCTIVITY")
    print("=" * 60)

    print(
        f"Total labor hours: "
        f"{actual_kpis['total_hours']:,.2f}"
    )

    print(
        f"Total labor cost: EUR "
        f"{actual_kpis['labor_cost']:,.2f}"
    )

    print(
        f"Labor cost ratio: "
        f"{actual_kpis['labor_cost_pct']:.2f}%"
    )

    print(
        f"Average hourly cost: EUR "
        f"{actual_kpis['hourly_cost']:.2f}"
    )

    print(
        f"Revenue per labor hour: EUR "
        f"{actual_kpis['revenue_per_labor_hour']:.2f}"
    )

    print(
        f"Labor cost per occupied room: EUR "
        f"{actual_kpis['labor_cost_per_occupied_room']:.2f}"
    )

    print(
        f"Labor hours per occupied room: "
        f"{actual_kpis['hours_per_occupied_room']:.2f}"
    )


    # ======================================
    # DEPARTMENT PRODUCTIVITY
    # ======================================

    print()
    print("=" * 60)
    print("TITAN | DEPARTMENT LABOR PERFORMANCE")
    print("=" * 60)

    for row in summary.itertuples(index=False):

        print()
        print(row.department_name.upper())

        print(
            f"Total hours: "
            f"{row.total_hours:,.2f}"
        )

        print(
            f"Labor cost: EUR "
            f"{row.labor_cost:,.2f}"
        )

        print(
            f"Average hourly cost: EUR "
            f"{row.hourly_cost:.2f}"
        )

        if row.department_id == "ROOMS":

            print(
                f"Hours per occupied room: "
                f"{row.hours_per_occupied_room:.2f}"
            )

        if row.department_id == "FB":

            print(
                f"Hours per guest night: "
                f"{row.hours_per_guest_night:.2f}"
            )


    # ======================================
    # LABOR BUDGET VARIANCES
    # ======================================

    print()
    print("=" * 60)
    print("TITAN | LABOR COST VARIANCES")
    print("=" * 60)

    for row in department_variances.itertuples(
        index=False
    ):

        print(
            f"{row.department_name}: "
            f"EUR {row.total_variance:+,.2f}"
            f" | {row.status}"
        )


    # ======================================
    # FLEXIBLE BUDGET ANALYSIS
    # ======================================

    print()
    print("=" * 60)
    print("TITAN | FLEXIBLE LABOR BUDGET")
    print("=" * 60)

    print(
        f"Actual labor cost: EUR "
        f"{actual_kpis['labor_cost']:,.2f}"
    )

    print(
        f"Original budget: EUR "
        f"{budget_kpis['labor_cost']:,.2f}"
    )

    print(
        f"Flexible budget: EUR "
        f"{comparison['flexible_budget'].sum():,.2f}"
    )

    print()
    print(
        f"Activity variance: EUR "
        f"{comparison['activity_variance'].sum():+,.2f}"
    )

    print(
        f"Efficiency variance: EUR "
        f"{comparison['efficiency_variance'].sum():+,.2f}"
    )

    print(
        f"Hourly rate variance: EUR "
        f"{comparison['rate_variance'].sum():+,.2f}"
    )

    print(
        f"Total labor variance: EUR "
        f"{comparison['total_variance'].sum():+,.2f}"
    )

    print()
    print("Labor cost reconciliation: passed")
    print("Flexible budget reconciliation: passed")
    print("TITAN labor analysis validation passed.")
