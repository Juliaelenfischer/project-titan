
import numpy as np
import pandas as pd

from pnl import (
    load_financial_data,
    filter_period,
    calculate_pnl
)


# ==========================================
# DEPARTMENT PROFITABILITY
# ==========================================

def department_summary(entries):

    df = entries.copy()

    if df["scenario"].nunique() != 1:

        raise ValueError(
            "Select one financial scenario."
        )

    is_revenue = df["account_type"] == "Revenue"

    is_expense = df["account_type"] == "Expense"

    is_labor = df["account_name"].isin([
        "Fixed Labor Costs",
        "Variable Labor Costs"
    ])

    df["revenue"] = np.where(
        is_revenue,
        df["amount_cents"],
        0
    )

    df["expenses"] = np.where(
        is_expense,
        df["amount_cents"],
        0
    )

    df["labor_cost"] = np.where(
        is_expense & is_labor,
        df["amount_cents"],
        0
    )

    df["fixed_costs"] = np.where(
        is_expense
        & (df["cost_behavior"] == "Fixed"),
        df["amount_cents"],
        0
    )

    df["variable_costs"] = np.where(
        is_expense
        & (df["cost_behavior"] == "Variable"),
        df["amount_cents"],
        0
    )

    summary = df.groupby(
        [
            "department_id",
            "department_name",
            "department_type"
        ],
        as_index=False
    ).agg(

        revenue=("revenue", "sum"),

        expenses=("expenses", "sum"),

        labor_cost=("labor_cost", "sum"),

        fixed_costs=("fixed_costs", "sum"),

        variable_costs=("variable_costs", "sum")
    )

    summary["profit"] = (
        summary["revenue"]
        - summary["expenses"]
    )

    summary["profit_margin"] = (
        summary["profit"]
        / summary["revenue"].replace(
            0, np.nan
        )
        * 100
    )

    summary["labor_cost_pct"] = (
        summary["labor_cost"]
        / summary["revenue"].replace(
            0, np.nan
        )
        * 100
    )

    summary["labor_expense_share"] = (
        summary["labor_cost"]
        / summary["expenses"].replace(
            0, np.nan
        )
        * 100
    )

    summary["expense_share"] = (
        summary["expenses"]
        / summary["expenses"].sum()
        * 100
    )

    monetary_columns = [

        "revenue",
        "expenses",
        "labor_cost",
        "fixed_costs",
        "variable_costs",
        "profit"
    ]

    summary[monetary_columns] = (
        summary[monetary_columns] / 100
    )

    return summary


# ==========================================
# DEPARTMENT BUDGET VARIANCES
# ==========================================

def compare_departments(
    actual_entries,
    budget_entries
):

    actual = department_summary(
        actual_entries
    )

    budget = department_summary(
        budget_entries
    )

    keys = [

        "department_id",
        "department_name",
        "department_type"
    ]

    comparison = actual.merge(

        budget,

        on=keys,

        suffixes=("_actual", "_budget"),

        validate="one_to_one"
    )

    comparison["revenue_variance"] = (
        comparison["revenue_actual"]
        - comparison["revenue_budget"]
    ).round(2)

    comparison["expense_variance"] = (
        comparison["expenses_actual"]
        - comparison["expenses_budget"]
    ).round(2)

    comparison["profit_variance"] = (
        comparison["profit_actual"]
        - comparison["profit_budget"]
    ).round(2)

    comparison["labor_variance"] = (
        comparison["labor_cost_actual"]
        - comparison["labor_cost_budget"]
    ).round(2)

    comparison["margin_variance_pp"] = (
        comparison["profit_margin_actual"]
        - comparison["profit_margin_budget"]
    )

    comparison["status"] = np.select(

        [
            comparison["profit_variance"] > 0.005,

            comparison["profit_variance"] < -0.005
        ],

        [
            "Favorable",
            "Unfavorable"
        ],

        default="On Budget"
    )

    return comparison.sort_values(
        "profit_variance"
    ).reset_index(drop=True)


# ==========================================
# ACCOUNT-LEVEL COST CONTROL
# ==========================================

def compare_accounts(
    actual_entries,
    budget_entries
):

    keys = [

        "account_code",
        "account_name",
        "account_type",
        "cost_behavior",
        "department_id",
        "department_name"
    ]

    actual = actual_entries.groupby(
        keys,
        as_index=False
    )["amount_cents"].sum()

    budget = budget_entries.groupby(
        keys,
        as_index=False
    )["amount_cents"].sum()

    comparison = actual.merge(

        budget,

        on=keys,

        how="outer",

        suffixes=("_actual", "_budget"),

        validate="one_to_one"
    )

    comparison["actual"] = (
        comparison["amount_cents_actual"]
        .fillna(0) / 100
    )

    comparison["budget"] = (
        comparison["amount_cents_budget"]
        .fillna(0) / 100
    )

    comparison["variance"] = (
        comparison["actual"]
        - comparison["budget"]
    ).round(2)

    comparison["variance_pct"] = (
        comparison["variance"]
        / comparison["budget"].replace(
            0, np.nan
        )
        * 100
    )

    comparison["financial_impact"] = np.where(

        comparison["account_type"] == "Expense",

        -comparison["variance"],

        comparison["variance"]
    )

    comparison["status"] = np.select(

        [
            comparison["financial_impact"] > 0.005,

            comparison["financial_impact"] < -0.005
        ],

        [
            "Favorable",
            "Unfavorable"
        ],

        default="On Budget"
    )

    comparison = comparison.drop(
        columns=[
            "amount_cents_actual",
            "amount_cents_budget"
        ]
    )

    return comparison.sort_values(
        "financial_impact"
    ).reset_index(drop=True)


# ==========================================
# FIXED AND VARIABLE COST ANALYSIS
# ==========================================

def cost_breakdown(entries):

    expenses = entries[
        entries["account_type"] == "Expense"
    ]

    summary = expenses.groupby(

        [
            "department_name",
            "cost_behavior"
        ],

        as_index=False

    )["amount_cents"].sum()

    summary["cost"] = (
        summary["amount_cents"] / 100
    )

    total_cost = summary["cost"].sum()

    summary["cost_share"] = (

        summary["cost"] / total_cost * 100

        if total_cost > 0

        else 0.0
    )

    return summary.drop(
        columns="amount_cents"
    ).sort_values(
        "cost",
        ascending=False
    )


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

    departments = department_summary(
        actual_entries
    )

    comparison = compare_departments(
        actual_entries,
        budget_entries
    )

    accounts = compare_accounts(
        actual_entries,
        budget_entries
    )

    costs = cost_breakdown(
        actual_entries
    )

    operated = departments[
        departments["department_type"]
        == "Operated"
    ]

    support = departments[
        departments["department_type"]
        == "Support"
    ]

    below_gop = departments[
        departments["department_type"]
        == "Below GOP"
    ]


    # ======================================
    # FINANCIAL RECONCILIATION
    # ======================================

    def assert_money(actual_value, expected):

        assert round(
            actual_value * 100
        ) == round(expected * 100)


    assert len(departments) == 11

    assert len(accounts) == 50

    assert_money(

        departments["revenue"].sum(),

        actual["total_revenue"]
    )

    assert_money(

        departments["expenses"].sum(),

        actual["total_expenses"]
    )

    assert_money(

        operated["profit"].sum(),

        actual["departmental_profit"]
    )

    assert_money(

        support["expenses"].sum(),

        actual["undistributed_expenses"]
    )

    assert_money(

        below_gop["expenses"].sum(),

        actual["management_fees"]
        + actual["property_expenses"]
    )

    assert_money(

        departments["labor_cost"].sum(),

        actual["labor_cost"]
    )

    assert_money(

        departments["profit"].sum(),

        actual["ebitda"]
    )

    assert_money(

        comparison["profit_variance"].sum(),

        actual["ebitda"] - budget["ebitda"]
    )

    assert_money(

        accounts["financial_impact"].sum(),

        actual["ebitda"] - budget["ebitda"]
    )

    assert_money(

        costs["cost"].sum(),

        actual["total_expenses"]
    )


    # ======================================
    # DEPARTMENT PERFORMANCE
    # ======================================

    print("=" * 60)
    print("TITAN | DEPARTMENT PROFITABILITY")
    print("=" * 60)

    for row in operated.sort_values(
        "profit",
        ascending=False
    ).itertuples(index=False):

        print()
        print(row.department_name.upper())

        print(
            f"Revenue: EUR "
            f"{row.revenue:,.2f}"
        )

        print(
            f"Expenses: EUR "
            f"{row.expenses:,.2f}"
        )

        print(
            f"Department profit: EUR "
            f"{row.profit:,.2f}"
        )

        print(
            f"Profit margin: "
            f"{row.profit_margin:.2f}%"
        )

        print(
            f"Labor costs: EUR "
            f"{row.labor_cost:,.2f}"
        )


    # ======================================
    # DEPARTMENT VARIANCES
    # ======================================

    print()
    print("=" * 60)
    print("TITAN | DEPARTMENT BUDGET VARIANCES")
    print("=" * 60)

    for row in comparison.itertuples(
        index=False
    ):

        print(
            f"{row.department_name}: "
            f"EUR {row.profit_variance:+,.2f}"
            f" | {row.status}"
        )


    # ======================================
    # TOP COST OVERRUNS
    # ======================================

    expense_accounts = accounts[
        (accounts["account_type"] == "Expense")
        & (accounts["variance"] > 0)
    ]

    top_overruns = expense_accounts.sort_values(

        "variance",

        ascending=False

    ).head(10)

    print()
    print("=" * 60)
    print("TITAN | TOP 10 COST OVERRUNS")
    print("=" * 60)

    for row in top_overruns.itertuples(
        index=False
    ):

        print()
        print(
            f"{row.department_name} "
            f"| {row.account_name}"
        )

        print(
            f"Actual: EUR "
            f"{row.actual:,.2f}"
        )

        print(
            f"Budget: EUR "
            f"{row.budget:,.2f}"
        )

        print(
            f"Cost overrun: EUR "
            f"{row.variance:+,.2f}"
        )


    # ======================================
    # COST STRUCTURE
    # ======================================

    print()
    print("=" * 60)
    print("TITAN | COST STRUCTURE")
    print("=" * 60)

    for behavior in ["Fixed", "Variable"]:

        value = costs.loc[

            costs["cost_behavior"] == behavior,

            "cost"

        ].sum()

        share = (
            value / actual["total_expenses"]
            * 100
        )

        print(
            f"{behavior} costs: EUR "
            f"{value:,.2f} ({share:.2f}%)"
        )

    print()
    print("Department reconciliation: passed")
    print("Account variance reconciliation: passed")
    print("Labor reconciliation: passed")
    print("Cost structure reconciliation: passed")
    print("TITAN department analysis validation passed.")
