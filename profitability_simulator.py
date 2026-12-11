
import numpy as np
import pandas as pd

from decimal import Decimal, ROUND_HALF_UP

from pnl import (
    load_financial_data,
    filter_period,
    calculate_pnl
)


# ==========================================
# SIMULATION HELPERS
# ==========================================

def scale_cents(amount, factor):

    return int(

        (
            Decimal(int(amount))
            * Decimal(str(factor))
        ).quantize(

            Decimal("1"),

            rounding=ROUND_HALF_UP

        )

    )


def validate_parameter(name, value, low, high):

    if not np.isfinite(value):

        raise ValueError(
            f"{name} must be finite."
        )

    if not low <= value <= high:

        raise ValueError(

            f"{name} must be between "
            f"{low} and {high}."

        )


# ==========================================
# PROFITABILITY SIMULATION
# ==========================================

def simulate_profitability(

    entries,
    activity,

    occupancy_change_pp=0.0,

    adr_change_pct=0.0,

    ancillary_spend_change_pct=0.0,

    commission_change_pct=0.0,

    labor_rate_change_pct=0.0,

    variable_labor_hours_change_pct=0.0,

    other_cost_change_pct=0.0

):

    validate_parameter(
        "Occupancy change",
        occupancy_change_pp,
        -100, 100
    )

    for name, value in [

        ("ADR change", adr_change_pct),

        ("Ancillary spending",
         ancillary_spend_change_pct),

        ("Commission change",
         commission_change_pct),

        ("Labor rate change",
         labor_rate_change_pct),

        ("Variable labor hours change",
         variable_labor_hours_change_pct),

        ("Other operating costs",
         other_cost_change_pct)

    ]:

        validate_parameter(
            name, value, -100, 100
        )


    # ======================================
    # BASELINE
    # ======================================

    baseline = calculate_pnl(
        entries,
        activity
    )

    capacity = baseline["available_rooms"]

    original_sold = baseline["sold_rooms"]

    if original_sold <= 0:

        raise ValueError(

            "Occupied room nights are required "
            "to estimate unit economics."

        )

    target_occupancy = float(

        np.clip(

            baseline["occupancy"]
            + occupancy_change_pp,

            0,

            100

        )

    )

    target_sold = int(

        round(
            capacity * target_occupancy / 100
        )

    )

    target_sold = min(
        capacity,
        max(0, target_sold)
    )

    volume_factor = (
        target_sold / original_sold
    )

    adr_factor = (
        1 + adr_change_pct / 100
    )

    ancillary_factor = (
        1 + ancillary_spend_change_pct / 100
    )

    commission_factor = (
        1 + commission_change_pct / 100
    )

    labor_rate_factor = (
        1 + labor_rate_change_pct / 100
    )

    labor_hours_factor = (
        1 + variable_labor_hours_change_pct / 100
    )

    other_cost_factor = (
        1 + other_cost_change_pct / 100
    )


    # ======================================
    # AGGREGATE FINANCIAL ACCOUNTS
    # ======================================

    keys = [

        "scenario",

        "account_code",

        "account_name",

        "account_type",

        "cost_behavior",

        "department_id",

        "department_name",

        "department_type"

    ]

    modeled = entries.groupby(

        keys,

        as_index=False

    )["amount_cents"].sum()

    modeled["baseline_cents"] = (
        modeled["amount_cents"].copy()
    )


    # ======================================
    # SIMULATE REVENUE
    # ======================================

    revenue_mask = (

        modeled["account_type"] == "Revenue"

    )

    for index, row in modeled[
        revenue_mask
    ].iterrows():

        if row["account_code"] == "1000":

            factor = (

                volume_factor
                * adr_factor

            )

        else:

            factor = (

                volume_factor
                * ancillary_factor

            )

        modeled.at[index, "amount_cents"] = (

            scale_cents(

                row["baseline_cents"],

                factor

            )

        )

    new_total_revenue_cents = int(

        modeled.loc[

            revenue_mask,

            "amount_cents"

        ].sum()

    )

    old_total_revenue_cents = int(

        modeled.loc[

            revenue_mask,

            "baseline_cents"

        ].sum()

    )

    revenue_factor = (

        new_total_revenue_cents
        / old_total_revenue_cents

        if old_total_revenue_cents > 0

        else 0.0

    )


    # ======================================
    # SIMULATE EXPENSES
    # ======================================

    expense_mask = (

        modeled["account_type"] == "Expense"

    )

    for index, row in modeled[
        expense_mask
    ].iterrows():

        code = row["account_code"]

        name = row["account_name"]

        behavior = row["cost_behavior"]

        department_type = row[
            "department_type"
        ]


        # Distribution commissions depend
        # on room revenue and commission rates.

        if code == "2000":

            factor = (

                volume_factor

                * adr_factor

                * commission_factor

            )


        # Payment processing and management
        # fees depend on total hotel revenue.

        elif code in ["3020", "4000"]:

            factor = revenue_factor


        # Fixed labor hours remain unchanged.
        # Hourly labor cost may change.

        elif name == "Fixed Labor Costs":

            factor = labor_rate_factor


        # Variable labor depends on activity,
        # productivity and hourly labor cost.

        elif name == "Variable Labor Costs":

            factor = (

                volume_factor

                * labor_hours_factor

                * labor_rate_factor

            )


        # Direct costs linked to ancillary revenue.

        elif code in [

            "2100",

            "2110",

            "2200",

            "2300"

        ]:

            factor = (

                volume_factor

                * ancillary_factor

                * other_cost_factor

            )


        # Property expenses remain unchanged.

        elif department_type == "Below GOP":

            factor = 1.0


        # Other variable operating costs.

        elif behavior == "Variable":

            factor = (

                volume_factor

                * other_cost_factor

            )


        # Other fixed operating costs.

        else:

            factor = other_cost_factor


        modeled.at[index, "amount_cents"] = (

            scale_cents(

                row["baseline_cents"],

                factor

            )

        )


    # ======================================
    # SIMULATE OPERATIONAL ACTIVITY
    # ======================================

    # This is an aggregate period simulation,
    # not a daily demand forecast.

    scenario_activity = pd.DataFrame([{

        "scenario": activity["scenario"].iloc[0],

        "available_rooms": capacity,

        "sold_rooms": target_sold,

        "guest_nights": round(

            activity["guest_nights"].sum()
            * volume_factor

        ),

        "arrivals": round(

            activity["arrivals"].sum()
            * volume_factor

        ),

        "departures": round(

            activity["departures"].sum()
            * volume_factor

        )

    }])


    # ======================================
    # REUSE TITAN P&L ENGINE
    # ======================================

    scenario = calculate_pnl(

        modeled,

        scenario_activity

    )

    scenario["revenue_change"] = round(

        scenario["total_revenue"]
        - baseline["total_revenue"],

        2

    )

    scenario["expense_change"] = round(

        scenario["total_expenses"]
        - baseline["total_expenses"],

        2

    )

    scenario["gop_change"] = round(

        scenario["gop"]
        - baseline["gop"],

        2

    )

    scenario["ebitda_change"] = round(

        scenario["ebitda"]
        - baseline["ebitda"],

        2

    )

    scenario["ebitda_change_pct"] = (

        scenario["ebitda_change"]

        / baseline["ebitda"] * 100

        if baseline["ebitda"] > 0

        else np.nan

    )

    scenario["ebitda_margin_change_pp"] = (

        scenario["ebitda_margin"]
        - baseline["ebitda_margin"]

    )

    scenario["occupancy_change_pp"] = (

        scenario["occupancy"]
        - baseline["occupancy"]

    )


    # ======================================
    # ACCOUNT-LEVEL SCENARIO COMPARISON
    # ======================================

    details = modeled.copy()

    details["baseline"] = (

        details["baseline_cents"] / 100

    )

    details["projected"] = (

        details["amount_cents"] / 100

    )

    details["variance"] = (

        details["projected"]
        - details["baseline"]

    ).round(2)

    details["profit_impact"] = np.where(

        details["account_type"] == "Expense",

        -details["variance"],

        details["variance"]

    )

    details = details.drop(

        columns=[
            "baseline_cents",
            "amount_cents"
        ]

    ).sort_values(

        "profit_impact",

        ascending=False

    ).reset_index(drop=True)


    # ======================================
    # FINANCIAL VALIDATION
    # ======================================

    assert 0 <= scenario["sold_rooms"] <= capacity

    assert (modeled["amount_cents"] >= 0).all()

    np.testing.assert_allclose(

        scenario["ebitda_change"],

        scenario["revenue_change"]
        - scenario["expense_change"],

        atol=0.01,
        rtol=0

    )

    np.testing.assert_allclose(

        details["profit_impact"].sum(),

        scenario["ebitda_change"],

        atol=0.01,
        rtol=0

    )

    return scenario, details


# ==========================================
# PREDEFINED STRATEGIES
# ==========================================

PRESET_STRATEGIES = {

    "Baseline": {},

    "Occupancy Growth": {

        "occupancy_change_pp": 5

    },

    "ADR Growth": {

        "adr_change_pct": 5

    },

    "Distribution Optimization": {

        "commission_change_pct": -10

    },

    "Labor Productivity": {

        "variable_labor_hours_change_pct": -5

    },

    "Ancillary Revenue Growth": {

        "ancillary_spend_change_pct": 10

    },

    "Cost Control": {

        "other_cost_change_pct": -5

    },

    "Combined Strategy": {

        "occupancy_change_pp": 3,

        "adr_change_pct": 3,

        "ancillary_spend_change_pct": 5,

        "commission_change_pct": -10,

        "variable_labor_hours_change_pct": -3,

        "other_cost_change_pct": -2

    },

    "Downside Stress Test": {

        "occupancy_change_pp": -10,

        "adr_change_pct": -5,

        "labor_rate_change_pct": 5,

        "other_cost_change_pct": 5

    }

}


# ==========================================
# COMPARE PROFITABILITY STRATEGIES
# ==========================================

def compare_strategies(entries, activity):

    records = []

    for name, parameters in (

        PRESET_STRATEGIES.items()

    ):

        scenario, details = (

            simulate_profitability(

                entries,

                activity,

                **parameters

            )

        )

        records.append({

            "strategy": name,

            "occupancy": scenario["occupancy"],

            "adr": scenario["adr"],

            "total_revenue": scenario["total_revenue"],

            "total_expenses": scenario["total_expenses"],

            "gop": scenario["gop"],

            "gop_margin": scenario["gop_margin"],

            "ebitda": scenario["ebitda"],

            "ebitda_margin": scenario["ebitda_margin"],

            "ebitda_change": scenario["ebitda_change"],

            "ebitda_change_pct":
                scenario["ebitda_change_pct"]

        })

    result = pd.DataFrame(records)

    result["rank"] = (

        result["ebitda"]

        .rank(
            ascending=False,
            method="min"
        )

        .astype(int)

    )

    return result.sort_values(

        "rank"

    ).reset_index(drop=True)


# ==========================================
# VALIDATION AND OUTPUT
# ==========================================

if __name__ == "__main__":

    entries, activity = load_financial_data()

    actual_entries, actual_activity = filter_period(

        entries,

        activity,

        "2026-01-01",

        "2026-11-30",

        "Actual"

    )

    baseline = calculate_pnl(

        actual_entries,

        actual_activity

    )


    # ======================================
    # BASELINE RECONCILIATION
    # ======================================

    unchanged, details = simulate_profitability(

        actual_entries,

        actual_activity

    )

    for key, value in baseline.items():

        np.testing.assert_allclose(

            unchanged[key],

            value,

            atol=0.01,
            rtol=0

        )

    assert unchanged["ebitda_change"] == 0


    # ======================================
    # CAPACITY VALIDATION
    # ======================================

    full_capacity, _ = simulate_profitability(

        actual_entries,

        actual_activity,

        occupancy_change_pp=50

    )

    assert full_capacity["occupancy"] == 100

    zero_occupancy, _ = simulate_profitability(

        actual_entries,

        actual_activity,

        occupancy_change_pp=-100

    )

    assert zero_occupancy["total_revenue"] == 0

    np.testing.assert_allclose(

        zero_occupancy["ebitda"],

        -baseline["fixed_costs"],

        atol=0.01,
        rtol=0

    )


    # ======================================
    # COMMISSION SAVINGS VALIDATION
    # ======================================

    commission_test, _ = simulate_profitability(

        actual_entries,

        actual_activity,

        commission_change_pct=-10

    )

    original_commission = (

        actual_entries.loc[

            actual_entries["account_code"] == "2000",

            "amount_cents"

        ].sum() / 100

    )

    np.testing.assert_allclose(

        commission_test["ebitda_change"],

        original_commission * 0.10,

        atol=0.01,
        rtol=0

    )


    # ======================================
    # STRATEGY COMPARISON
    # ======================================

    comparison = compare_strategies(

        actual_entries,

        actual_activity

    )

    assert len(comparison) == 9

    assert comparison["occupancy"].between(

        0, 100

    ).all()

    print("=" * 65)
    print("TITAN | PROFITABILITY STRATEGIES")
    print("=" * 65)

    for row in comparison.itertuples(

        index=False

    ):

        print()

        print(

            f"{row.rank}. {row.strategy}"

        )

        print(

            f"Occupancy: "

            f"{row.occupancy:.2f}%"

        )

        print(

            f"ADR: EUR "

            f"{row.adr:.2f}"

        )

        print(

            f"Total revenue: EUR "

            f"{row.total_revenue:,.2f}"

        )

        print(

            f"GOP: EUR "

            f"{row.gop:,.2f}"

        )

        print(

            f"EBITDA: EUR "

            f"{row.ebitda:,.2f}"

        )

        print(

            f"EBITDA margin: "

            f"{row.ebitda_margin:.2f}%"

        )

        print(

            f"EBITDA impact: EUR "

            f"{row.ebitda_change:+,.2f}"

        )


    # ======================================
    # COMBINED STRATEGY DETAILS
    # ======================================

    combined, impacts = simulate_profitability(

        actual_entries,

        actual_activity,

        **PRESET_STRATEGIES["Combined Strategy"]

    )

    print()
    print("=" * 65)
    print("TITAN | COMBINED STRATEGY")
    print("=" * 65)

    print(

        f"Baseline EBITDA: EUR "

        f"{baseline['ebitda']:,.2f}"

    )

    print(

        f"Projected EBITDA: EUR "

        f"{combined['ebitda']:,.2f}"

    )

    print(

        f"EBITDA improvement: EUR "

        f"{combined['ebitda_change']:+,.2f}"

    )

    print(

        f"EBITDA improvement: "

        f"{combined['ebitda_change_pct']:+.2f}%"

    )

    print(

        f"Projected EBITDA margin: "

        f"{combined['ebitda_margin']:.2f}%"

    )

    print()

    print("TOP 5 POSITIVE FINANCIAL DRIVERS")

    for row in impacts[

        impacts["profit_impact"] > 0

    ].head(5).itertuples(index=False):

        print(

            f"{row.department_name} "

            f"| {row.account_name}: "

            f"EUR {row.profit_impact:+,.2f}"

        )

    print()
    print("Baseline reconciliation: passed")
    print("Capacity constraints: passed")
    print("Zero occupancy validation: passed")
    print("Commission savings validation: passed")
    print("Financial impact reconciliation: passed")
    print("TITAN profitability simulator validation passed.")
