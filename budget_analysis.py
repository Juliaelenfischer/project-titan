
import numpy as np
import pandas as pd

from pnl import (
    load_financial_data,
    filter_period,
    calculate_pnl,
    monthly_pnl
)


# ==========================================
# MONTHLY BUDGET PERFORMANCE
# ==========================================

def monthly_budget_analysis(entries, activity):

    actual = monthly_pnl(
        entries,
        activity,
        "Actual"
    )

    budget = monthly_pnl(
        entries,
        activity,
        "Budget"
    )

    columns = [
        "month",
        "total_revenue",
        "total_expenses",
        "departmental_expenses",
        "undistributed_expenses",
        "labor_cost",
        "gop",
        "ebitda",
        "occupancy",
        "adr",
        "revpar",
        "gop_margin",
        "ebitda_margin"
    ]

    comparison = actual[columns].merge(

        budget[columns],

        on="month",

        suffixes=("_actual", "_budget"),

        validate="one_to_one"
    )

    if len(comparison) != len(actual) or len(
        comparison
    ) != len(budget):

        raise ValueError(
            "Actual and budget months must match."
        )

    monetary_metrics = [
        "total_revenue",
        "total_expenses",
        "departmental_expenses",
        "undistributed_expenses",
        "labor_cost",
        "gop",
        "ebitda"
    ]

    for metric in monetary_metrics:

        comparison[f"{metric}_variance"] = (

            comparison[f"{metric}_actual"]
            - comparison[f"{metric}_budget"]

        ).round(2)

    comparison["occupancy_variance_pp"] = (

        comparison["occupancy_actual"]
        - comparison["occupancy_budget"]

    )

    comparison["ebitda_margin_variance_pp"] = (

        comparison["ebitda_margin_actual"]
        - comparison["ebitda_margin_budget"]

    )

    comparison["revenue_achievement"] = (

        comparison["total_revenue_actual"]

        / comparison["total_revenue_budget"].replace(
            0, np.nan
        )

        * 100
    )

    comparison["ebitda_achievement"] = (

        comparison["ebitda_actual"]

        / comparison["ebitda_budget"].where(
            comparison["ebitda_budget"] > 0
        )

        * 100
    )

    comparison["ebitda_status"] = np.select(

        [
            comparison["ebitda_variance"] > 0.005,

            comparison["ebitda_variance"] < -0.005
        ],

        [
            "Favorable",
            "Unfavorable"
        ],

        default="On Budget"
    )

    comparison = comparison.sort_values(
        "month"
    ).reset_index(drop=True)

    comparison["cumulative_ebitda_actual"] = (

        comparison["ebitda_actual"]
        .cumsum()
        .round(2)

    )

    comparison["cumulative_ebitda_budget"] = (

        comparison["ebitda_budget"]
        .cumsum()
        .round(2)

    )

    comparison["cumulative_ebitda_variance"] = (

        comparison["ebitda_variance"]
        .cumsum()
        .round(2)

    )

    return comparison


# ==========================================
# EBITDA VARIANCE BRIDGE
# ==========================================

def build_ebitda_bridge(actual, budget):

    # Work in integer cents to preserve
    # exact financial reconciliation.

    def cents(value):

        return round(value * 100)


    budget_ebitda = cents(
        budget["ebitda"]
    )

    actual_ebitda = cents(
        actual["ebitda"]
    )

    drivers = [

        (
            "Room Revenue",
            "room_revenue",
            1
        ),

        (
            "Food & Beverage Revenue",
            "fb_revenue",
            1
        ),

        (
            "Spa Revenue",
            "spa_revenue",
            1
        ),

        (
            "Other Operating Revenue",
            "other_revenue",
            1
        ),

        (
            "Departmental Expenses",
            "departmental_expenses",
            -1
        ),

        (
            "Undistributed Expenses",
            "undistributed_expenses",
            -1
        ),

        (
            "Management Fees",
            "management_fees",
            -1
        ),

        (
            "Property Expenses",
            "property_expenses",
            -1
        )
    ]

    running_total = budget_ebitda

    records = [{

        "driver": "Budget EBITDA",

        "measure": "absolute",

        "amount": budget_ebitda / 100,

        "cumulative": budget_ebitda / 100

    }]

    for label, key, sign in drivers:

        impact = sign * (

            cents(actual[key])
            - cents(budget[key])

        )

        running_total += impact

        records.append({

            "driver": label,

            "measure": "relative",

            "amount": impact / 100,

            "cumulative": running_total / 100

        })

    assert running_total == actual_ebitda

    records.append({

        "driver": "Actual EBITDA",

        "measure": "total",

        "amount": actual_ebitda / 100,

        "cumulative": actual_ebitda / 100

    })

    return pd.DataFrame(records)


# ==========================================
# BUDGET PERFORMANCE SUMMARY
# ==========================================

def budget_performance(actual, budget):

    records = []

    indicators = [

        (
            "Total Revenue",
            "total_revenue",
            False
        ),

        (
            "Total Expenses",
            "total_expenses",
            True
        ),

        (
            "Labor Costs",
            "labor_cost",
            True
        ),

        (
            "Gross Operating Profit",
            "gop",
            False
        ),

        (
            "EBITDA",
            "ebitda",
            False
        )
    ]

    for label, key, is_expense in indicators:

        actual_value = actual[key]

        budget_value = budget[key]

        variance = round(
            actual_value - budget_value,
            2
        )

        achievement = (

            actual_value / budget_value * 100

            if budget_value > 0

            else np.nan
        )

        financial_impact = (

            -variance
            if is_expense
            else variance

        )

        records.append({

            "indicator": label,

            "actual": actual_value,

            "budget": budget_value,

            "variance": variance,

            "achievement_pct": achievement,

            "financial_impact": financial_impact,

            "status": (

                "Favorable"
                if financial_impact > 0.005

                else "Unfavorable"
                if financial_impact < -0.005

                else "On Budget"
            )
        })

    return pd.DataFrame(records)


# ==========================================
# VALIDATION AND OUTPUT
# ==========================================

if __name__ == "__main__":

    entries, activity = load_financial_data()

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

    actual = calculate_pnl(

        actual_entries,
        actual_activity

    )

    budget = calculate_pnl(

        budget_entries,
        budget_activity

    )

    monthly = monthly_budget_analysis(

        entries,
        activity

    )

    bridge = build_ebitda_bridge(

        actual,
        budget

    )

    performance = budget_performance(

        actual,
        budget

    )


    # ======================================
    # FINANCIAL RECONCILIATION
    # ======================================

    assert len(monthly) == 11

    assert len(bridge) == 10

    expected_variance = round(

        actual["ebitda"] - budget["ebitda"],

        2
    )

    assert expected_variance == -243626.92

    assert round(

        monthly["ebitda_variance"].sum(),

        2

    ) == expected_variance

    assert round(

        bridge.loc[
            bridge["measure"] == "relative",
            "amount"
        ].sum(),

        2

    ) == expected_variance

    assert round(

        monthly.iloc[-1][
            "cumulative_ebitda_variance"
        ],

        2

    ) == expected_variance

    for metric in [

        "total_revenue",
        "total_expenses",
        "gop",
        "ebitda"

    ]:

        for scenario, summary in [

            ("actual", actual),

            ("budget", budget)

        ]:

            assert round(

                monthly[
                    f"{metric}_{scenario}"
                ].sum() * 100

            ) == round(

                summary[metric] * 100

            )


    # ======================================
    # BUDGET PERFORMANCE
    # ======================================

    print("=" * 60)
    print("TITAN | BUDGET PERFORMANCE")
    print("=" * 60)

    for row in performance.itertuples(
        index=False
    ):

        print()
        print(row.indicator.upper())

        print(
            f"Actual: EUR "
            f"{row.actual:,.2f}"
        )

        print(
            f"Budget: EUR "
            f"{row.budget:,.2f}"
        )

        print(
            f"Variance: EUR "
            f"{row.variance:+,.2f}"
        )

        print(
            f"Budget achievement: "
            f"{row.achievement_pct:.2f}%"
        )

        print(
            f"Status: {row.status}"
        )


    # ======================================
    # MONTHLY EBITDA VARIANCE
    # ======================================

    print()
    print("=" * 60)
    print("TITAN | MONTHLY EBITDA VARIANCES")
    print("=" * 60)

    for row in monthly.itertuples(
        index=False
    ):

        print(
            f"{row.month}: "
            f"EUR {row.ebitda_variance:+,.2f}"
            f" | {row.ebitda_status}"
        )

    worst = monthly.loc[
        monthly["ebitda_variance"].idxmin()
    ]

    best = monthly.loc[
        monthly["ebitda_variance"].idxmax()
    ]

    print()

    print(
        f"Worst performing month: "
        f"{worst['month']}"
    )

    print(
        f"EBITDA variance: EUR "
        f"{worst['ebitda_variance']:+,.2f}"
    )

    print()

    print(
        f"Best performing month: "
        f"{best['month']}"
    )

    print(
        f"EBITDA variance: EUR "
        f"{best['ebitda_variance']:+,.2f}"
    )


    # ======================================
    # EBITDA BRIDGE
    # ======================================

    print()
    print("=" * 60)
    print("TITAN | EBITDA VARIANCE BRIDGE")
    print("=" * 60)

    for row in bridge.itertuples(index=False):

        print(
            f"{row.driver}: "
            f"EUR {row.amount:+,.2f}"
        )

    print()

    print(
        f"Total EBITDA variance: "
        f"EUR {expected_variance:+,.2f}"
    )

    print()
    print("Monthly reconciliation: passed")
    print("Cumulative variance reconciliation: passed")
    print("EBITDA bridge reconciliation: passed")
    print("TITAN budget analysis validation passed.")
