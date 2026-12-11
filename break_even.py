
import numpy as np
import pandas as pd

from pnl import (
    load_financial_data,
    filter_period,
    calculate_pnl
)


# ==========================================
# BREAK-EVEN CALCULATION
# ==========================================

def calculate_break_even(
    entries,
    activity,
    scope="EBITDA"
):

    if scope not in ["GOP", "EBITDA"]:

        raise ValueError(
            "Scope must be GOP or EBITDA."
        )

    pnl = calculate_pnl(
        entries,
        activity
    )

    expenses = entries[
        entries["account_type"] == "Expense"
    ].copy()

    if scope == "GOP":

        expenses = expenses[
            expenses["department_type"]
            != "Below GOP"
        ]

    fixed_cents = int(

        expenses.loc[
            expenses["cost_behavior"] == "Fixed",
            "amount_cents"
        ].sum()

    )

    variable_cents = int(

        expenses.loc[
            expenses["cost_behavior"] == "Variable",
            "amount_cents"
        ].sum()

    )

    revenue_cents = int(

        entries.loc[
            entries["account_type"] == "Revenue",
            "amount_cents"
        ].sum()

    )

    available_rooms = pnl["available_rooms"]

    sold_rooms = pnl["sold_rooms"]

    if sold_rooms <= 0:

        raise ValueError(
            "Occupied room nights are required "
            "to estimate unit economics."
        )

    revenue = revenue_cents / 100

    fixed_costs = fixed_cents / 100

    variable_costs = variable_cents / 100

    contribution_cents = (
        revenue_cents - variable_cents
    )

    contribution = contribution_cents / 100


    # ======================================
    # UNIT ECONOMICS
    # ======================================

    revenue_per_room = (
        revenue / sold_rooms
    )

    variable_cost_per_room = (
        variable_costs / sold_rooms
    )

    contribution_per_room = (
        contribution / sold_rooms
    )

    contribution_margin = (

        contribution / revenue * 100

        if revenue > 0 else np.nan

    )


    # ======================================
    # BREAK-EVEN POINT
    # ======================================

    if contribution_cents > 0:

        break_even_rooms = (
            fixed_costs
            / contribution_per_room
        )

        minimum_rooms = (

            fixed_cents * sold_rooms
            + contribution_cents - 1

        ) // contribution_cents

        break_even_occupancy = (

            break_even_rooms
            / available_rooms * 100

        )

        break_even_revenue = (

            break_even_rooms
            * revenue_per_room

        )

        margin_of_safety_rooms = (

            sold_rooms - break_even_rooms

        )

        margin_of_safety_pct = (

            margin_of_safety_rooms
            / sold_rooms * 100

        )

        occupancy_buffer_pp = (

            pnl["occupancy"]
            - break_even_occupancy

        )

        feasible = (
            minimum_rooms <= available_rooms
        )

    else:

        break_even_rooms = np.nan

        minimum_rooms = np.nan

        break_even_occupancy = np.nan

        break_even_revenue = np.nan

        margin_of_safety_rooms = np.nan

        margin_of_safety_pct = np.nan

        occupancy_buffer_pp = np.nan

        feasible = False


    # ======================================
    # RETURN FINANCIAL INDICATORS
    # ======================================

    return {

        "scope": scope,

        "available_rooms": available_rooms,

        "sold_rooms": sold_rooms,

        "actual_occupancy": pnl["occupancy"],

        "revenue": revenue,

        "fixed_costs": fixed_costs,

        "variable_costs": variable_costs,

        "contribution": contribution,

        "contribution_margin_pct":
            contribution_margin,

        "revenue_per_room": revenue_per_room,

        "variable_cost_per_room":
            variable_cost_per_room,

        "contribution_per_room":
            contribution_per_room,

        "break_even_rooms":
            break_even_rooms,

        "minimum_rooms": minimum_rooms,

        "break_even_occupancy":
            break_even_occupancy,

        "break_even_revenue":
            break_even_revenue,

        "margin_of_safety_rooms":
            margin_of_safety_rooms,

        "margin_of_safety_pct":
            margin_of_safety_pct,

        "occupancy_buffer_pp":
            occupancy_buffer_pp,

        "actual_profit":
            revenue - fixed_costs - variable_costs,

        "feasible": feasible
    }


# ==========================================
# PROFITABILITY CURVE
# ==========================================

def build_break_even_curve(summary):

    occupancy_points = list(
        np.linspace(0, 100, 101)
    )

    occupancy_points.append(
        summary["actual_occupancy"]
    )

    break_even = summary[
        "break_even_occupancy"
    ]

    if np.isfinite(break_even):

        if 0 <= break_even <= 100:

            occupancy_points.append(
                break_even
            )

    occupancy_points = np.array(

        sorted(set(occupancy_points))

    )

    sold_rooms = (

        occupancy_points / 100

        * summary["available_rooms"]

    )

    revenue = (

        sold_rooms

        * summary["revenue_per_room"]

    )

    variable_costs = (

        sold_rooms

        * summary["variable_cost_per_room"]

    )

    fixed_costs = np.full(

        len(sold_rooms),

        summary["fixed_costs"]

    )

    total_costs = (

        fixed_costs + variable_costs

    )

    return pd.DataFrame({

        "occupancy": occupancy_points,

        "sold_rooms": sold_rooms,

        "revenue": revenue,

        "fixed_costs": fixed_costs,

        "variable_costs": variable_costs,

        "total_costs": total_costs,

        "profit": revenue - total_costs

    })


# ==========================================
# VALIDATION
# ==========================================

def validate_break_even(summary, pnl):

    profit_key = (
        "gop"
        if summary["scope"] == "GOP"
        else "ebitda"
    )

    np.testing.assert_allclose(

        summary["actual_profit"],

        pnl[profit_key],

        atol=0.01,
        rtol=0

    )

    reconstructed_profit = (

        summary["sold_rooms"]

        * summary["contribution_per_room"]

        - summary["fixed_costs"]

    )

    np.testing.assert_allclose(

        reconstructed_profit,

        pnl[profit_key],

        atol=0.01,
        rtol=0

    )

    if np.isfinite(
        summary["break_even_rooms"]
    ):

        break_even_profit = (

            summary["break_even_rooms"]

            * summary["contribution_per_room"]

            - summary["fixed_costs"]

        )

        np.testing.assert_allclose(

            break_even_profit,

            0,

            atol=0.01,
            rtol=0

        )

        minimum_profit = (

            summary["minimum_rooms"]

            * summary["contribution_per_room"]

            - summary["fixed_costs"]

        )

        assert minimum_profit >= -0.01

        if summary["minimum_rooms"] > 0:

            previous_profit = (

                (summary["minimum_rooms"] - 1)

                * summary["contribution_per_room"]

                - summary["fixed_costs"]

            )

            assert previous_profit <= 0.01

    curve = build_break_even_curve(
        summary
    )

    assert curve["occupancy"].between(
        0, 100
    ).all()

    assert (

        curve["sold_rooms"]
        <= summary["available_rooms"]

    ).all()

    np.testing.assert_allclose(

        curve.iloc[0]["profit"],

        -summary["fixed_costs"],

        atol=0.01,
        rtol=0

    )


# ==========================================
# VALIDATION AND OUTPUT
# ==========================================

if __name__ == "__main__":

    entries, activity = load_financial_data()

    start = "2026-01-01"
    end = "2026-11-30"

    for scenario in ["Actual", "Budget"]:

        financial, operational = filter_period(

            entries,
            activity,
            start,
            end,
            scenario

        )

        pnl = calculate_pnl(
            financial,
            operational
        )

        for scope in ["GOP", "EBITDA"]:

            summary = calculate_break_even(

                financial,
                operational,
                scope

            )

            validate_break_even(
                summary,
                pnl
            )

            print("=" * 60)

            print(
                f"TITAN | {scenario.upper()} "
                f"| {scope} BREAK-EVEN"
            )

            print("=" * 60)

            print(
                f"Available room nights: "
                f"{summary['available_rooms']:,}"
            )

            print(
                f"Occupied room nights: "
                f"{summary['sold_rooms']:,}"
            )

            print(
                f"Actual occupancy: "
                f"{summary['actual_occupancy']:.2f}%"
            )

            print(
                f"Fixed costs: EUR "
                f"{summary['fixed_costs']:,.2f}"
            )

            print(
                f"Variable costs: EUR "
                f"{summary['variable_costs']:,.2f}"
            )

            print(
                f"Revenue per occupied room: EUR "
                f"{summary['revenue_per_room']:.2f}"
            )

            print(
                f"Variable cost per occupied room: EUR "
                f"{summary['variable_cost_per_room']:.2f}"
            )

            print(
                f"Contribution per occupied room: EUR "
                f"{summary['contribution_per_room']:.2f}"
            )

            print(
                f"Contribution margin: "
                f"{summary['contribution_margin_pct']:.2f}%"
            )

            if np.isfinite(
                summary["break_even_rooms"]
            ):

                print(
                    f"Break-even room nights: "
                    f"{summary['break_even_rooms']:,.2f}"
                )

                print(
                    f"Minimum whole room nights: "
                    f"{summary['minimum_rooms']:,}"
                )

                print(
                    f"Break-even occupancy: "
                    f"{summary['break_even_occupancy']:.2f}%"
                )

                print(
                    f"Break-even revenue: EUR "
                    f"{summary['break_even_revenue']:,.2f}"
                )

                print(
                    f"Margin of safety: "
                    f"{summary['margin_of_safety_pct']:.2f}%"
                )

                print(
                    f"Occupancy buffer: "
                    f"{summary['occupancy_buffer_pp']:.2f} pp"
                )

            else:

                print(
                    "No positive contribution margin. "
                    "Break-even cannot be estimated."
                )

            print(
                f"Profit: EUR "
                f"{summary['actual_profit']:,.2f}"
            )

            print(
                f"Break-even within capacity: "
                f"{summary['feasible']}"
            )

            print()

    print("GOP reconciliation: passed")
    print("EBITDA reconciliation: passed")
    print("Break-even validation: passed")
    print("TITAN break-even analysis validation passed.")
