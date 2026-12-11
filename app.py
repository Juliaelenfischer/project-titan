
import logging

from datetime import date

import numpy as np
import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go


# ==========================================
# PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="TITAN | Profitability Intelligence",
    page_icon="💸",
    layout="wide"
)

GREEN = "#34D399"
MINT = "#6EE7B7"
FOREST = "#245440"
ORANGE = "#FB923C"
RED = "#F87171"
GRAY = "#94A3B8"

PALETTE = [
    GREEN,
    MINT,
    ORANGE,
    GRAY,
    "#059669",
    "#A7F3D0"
]

START_DATE = date(2026, 1, 1)
END_DATE = date(2026, 11, 30)


# ==========================================
# DATABASE INITIALIZATION
# ==========================================

from generate_data import generate_data


@st.cache_resource
def initialize_titan():

    generate_data()

    return True


try:

    with st.spinner("Initializing TITAN financial database..."):

        initialize_titan()

except Exception:

    logging.exception("TITAN initialization failed")

    st.error(
        "Unable to initialize TITAN. "
        "Check the database and source dataset."
    )

    st.stop()


# ==========================================
# IMPORT FINANCIAL ENGINES
# ==========================================

from pnl import (
    load_financial_data,
    filter_period,
    calculate_pnl,
    monthly_pnl,
    compare_pnl
)

from department_analysis import (
    department_summary,
    compare_departments,
    compare_accounts,
    cost_breakdown
)

from labor_analysis import (
    load_labor_data,
    filter_labor,
    labor_summary,
    hotel_labor_kpis,
    compare_labor,
    labor_variance_summary
)

from budget_analysis import (
    monthly_budget_analysis,
    build_ebitda_bridge,
    budget_performance
)

from break_even import (
    calculate_break_even,
    build_break_even_curve
)

from profitability_simulator import (
    simulate_profitability,
    compare_strategies,
    PRESET_STRATEGIES
)


# ==========================================
# DATA CACHE
# ==========================================

@st.cache_data(show_spinner=False)
def load_data():

    entries, activity = load_financial_data()

    labor = load_labor_data()

    return entries, activity, labor


with st.spinner("Loading financial intelligence..."):

    entries, activity, labor = load_data()


# ==========================================
# HELPERS
# ==========================================

def money(value):

    return f"€{value:,.2f}"


def compact_money(value):

    sign = "-" if value < 0 else ""

    value = abs(value)

    if value >= 1_000_000:

        return f"{sign}€{value / 1_000_000:.2f}M"

    if value >= 1_000:

        return f"{sign}€{value / 1_000:.1f}K"

    return f"{sign}€{value:,.2f}"


def signed_money(value):

    sign = "+" if value >= 0 else "-"

    return f"{sign}€{abs(value):,.2f}"


def pct(value):

    return f"{value:.2f}%"


def format_label(column):

    return (
        column.replace("_", " ")
        .title()
        .replace("Ebitda", "EBITDA")
        .replace("Goppar", "GOPPAR")
        .replace("Gop", "GOP")
        .replace("Trevpar", "TRevPAR")
        .replace("Revpar", "RevPAR")
        .replace("Adr", "ADR")
        .replace("Pct", "%")
        .replace("Pp", "pp")
    )


def show_table(data, labels=None):

    table = data.copy()

    numeric = table.select_dtypes(
        include="number"
    ).columns

    table[numeric] = (
        table[numeric].round(2)
    )

    table = table.rename(
        columns={
            column: format_label(column)
            for column in table.columns
        }
    ) if labels is None else table.rename(
        columns=labels
    )

    st.dataframe(
        table,
        hide_index=True,
        width="stretch"
    )


def download_report(data, filename):

    csv = data.round(2).to_csv(
        index=False,
        sep=";",
        decimal=","
    ).encode("utf-8-sig")

    st.download_button(
        "Download CSV report",
        data=csv,
        file_name=filename,
        mime="text/csv",
        key=filename
    )


def render_chart(fig):

    fig.update_layout(
        legend_title_text="",
        margin=dict(
            l=15,
            r=15,
            t=35,
            b=15
        )
    )

    st.plotly_chart(fig)


def line_chart(data, x, y, y_label="EUR"):

    chart_data = data.rename(
        columns={
            column: format_label(column)
            for column in y
        }
    )

    chart_y = [
        format_label(column)
        for column in y
    ]

    fig = px.line(
        chart_data,
        x=x,
        y=chart_y,
        markers=True,
        color_discrete_sequence=PALETTE,
        labels={
            x: format_label(x),
            "value": y_label
        }
    )

    render_chart(fig)


def variance_chart(data, x, y, favorable_positive=True):

    chart_data = data.copy()

    if favorable_positive:

        favorable = chart_data[y] >= 0

    else:

        favorable = chart_data[y] <= 0

    chart_data["Status"] = np.where(
        favorable,
        "Favorable / On Budget",
        "Unfavorable"
    )

    fig = px.bar(
        chart_data,
        x=x,
        y=y,
        color="Status",
        color_discrete_map={
            "Favorable / On Budget": GREEN,
            "Unfavorable": RED
        },
        labels={
            x: format_label(x),
            y: "Variance (EUR)"
        }
    )

    fig.add_hline(
        y=0,
        line_color=GRAY
    )

    render_chart(fig)


# ==========================================
# SIDEBAR
# ==========================================

st.sidebar.title("TITAN")

st.sidebar.caption(
    "HOTEL FINANCIAL INTELLIGENCE"
)

st.sidebar.divider()

page = st.sidebar.radio(
    "Navigation",
    [
        "Executive Overview",
        "Profit & Loss",
        "Department Profitability",
        "Cost Control",
        "Labor Productivity",
        "Budget vs. Actual",
        "Break-even Analysis",
        "Profitability Simulator"
    ]
)

st.sidebar.divider()

st.sidebar.subheader("Filters")

date_range = st.sidebar.date_input(
    "Financial period",
    value=(START_DATE, END_DATE),
    min_value=START_DATE,
    max_value=END_DATE
)

if len(date_range) != 2:

    st.info("Please select a complete date range.")

    st.stop()

start, end = date_range

st.sidebar.divider()

st.sidebar.caption(
    "The Atlas Hotel | Lisbon"
)

st.sidebar.caption(
    "180 rooms · Synthetic financial data"
)

st.sidebar.caption(
    "TITAN v0.1 | Financial Intelligence"
)


# ==========================================
# FILTER DATA
# ==========================================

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

period_entries = pd.concat(
    [
        actual_entries,
        budget_entries
    ],
    ignore_index=True
)

period_activity = pd.concat(
    [
        actual_activity,
        budget_activity
    ],
    ignore_index=True
)

if actual_entries.empty or actual_activity.empty:

    st.warning("No data available for this period.")

    st.stop()

actual = calculate_pnl(
    actual_entries,
    actual_activity
)

budget = calculate_pnl(
    budget_entries,
    budget_activity
)


# ==========================================
# GLOBAL EXECUTIVE METRICS
# ==========================================

st.title("TITAN | Hotel Profitability Intelligence")

st.caption(
    "Financial Analytics · Hotel Controlling "
    "· Profitability Optimization"
)

st.caption(
    f"{start.strftime('%d %b %Y')} – "
    f"{end.strftime('%d %b %Y')} "
    "| All financial data is synthetic."
)

grid = st.grid(
    4,
    min_column_width=250
)

grid.metric(
    "Total Operating Revenue",
    compact_money(actual["total_revenue"]),
    delta=signed_money(
        actual["total_revenue"]
        - budget["total_revenue"]
    ),
    border=True
)

grid.metric(
    "Gross Operating Profit",
    compact_money(actual["gop"]),
    delta=signed_money(
        actual["gop"] - budget["gop"]
    ),
    border=True
)

grid.metric(
    "Simplified EBITDA",
    compact_money(actual["ebitda"]),
    delta=signed_money(
        actual["ebitda"] - budget["ebitda"]
    ),
    border=True
)

grid.metric(
    "EBITDA Margin",
    pct(actual["ebitda_margin"]),
    delta=(
        f"{actual['ebitda_margin'] - budget['ebitda_margin']:+.2f} pp"
    ),
    border=True
)

st.caption(
    "Executive KPI variations are calculated "
    "against the selected period's budget."
)

st.divider()


# ==========================================
# EXECUTIVE OVERVIEW
# ==========================================

if page == "Executive Overview":

    st.header("Executive Overview")

    grid = st.grid(
        4,
        min_column_width=180
    )

    grid.metric(
        "Occupancy",
        pct(actual["occupancy"])
    )

    grid.metric(
        "ADR",
        money(actual["adr"])
    )

    grid.metric(
        "RevPAR",
        money(actual["revpar"])
    )

    grid.metric(
        "GOPPAR",
        money(actual["goppar"])
    )

    grid.metric(
        "TRevPAR",
        money(actual["trevpar"])
    )

    grid.metric(
        "GOP Margin",
        pct(actual["gop_margin"])
    )

    grid.metric(
        "Labor Cost Ratio",
        pct(actual["labor_cost_pct"])
    )

    grid.metric(
        "Operating Cost per Occupied Room",
        money(actual["cost_per_occupied_room"])
    )

    st.subheader("Monthly Financial Performance")

    monthly = monthly_pnl(
        actual_entries,
        actual_activity,
        "Actual"
    )

    line_chart(
        monthly,
        "month",
        [
            "total_revenue",
            "total_expenses",
            "ebitda"
        ]
    )

    st.subheader("Revenue Composition")

    composition = pd.DataFrame({

        "Department": [
            "Rooms",
            "Food & Beverage",
            "Spa & Wellness",
            "Other Departments"
        ],

        "Revenue": [
            actual["room_revenue"],
            actual["fb_revenue"],
            actual["spa_revenue"],
            actual["other_revenue"]
        ]
    })

    fig = px.pie(
        composition,
        names="Department",
        values="Revenue",
        hole=0.55,
        color_discrete_sequence=PALETTE
    )

    render_chart(fig)

    st.subheader("Budget Performance")

    performance = budget_performance(
        actual,
        budget
    )

    show_table(performance)

    download_report(
        performance,
        "titan_executive_performance.csv"
    )


# ==========================================
# PROFIT AND LOSS
# ==========================================

elif page == "Profit & Loss":

    st.header("Hotel Profit & Loss Statement")

    st.caption(
        "Simplified USALI-inspired financial "
        "reporting structure. Amounts in EUR."
    )

    comparison = compare_pnl(
        actual,
        budget
    )

    show_table(
        comparison[
            [
                "line_item",
                "actual",
                "budget",
                "variance",
                "variance_pct",
                "status"
            ]
        ]
    )

    st.subheader("Profit & Loss Waterfall")

    fig = go.Figure(
        go.Waterfall(
            measure=[
                "absolute",
                "relative",
                "total",
                "relative",
                "total",
                "relative",
                "relative",
                "total"
            ],

            x=[
                "Revenue",
                "Departmental Expenses",
                "Departmental Profit",
                "Undistributed Expenses",
                "GOP",
                "Management Fees",
                "Property Expenses",
                "EBITDA"
            ],

            y=[
                actual["total_revenue"],
                -actual["departmental_expenses"],
                actual["departmental_profit"],
                -actual["undistributed_expenses"],
                actual["gop"],
                -actual["management_fees"],
                -actual["property_expenses"],
                actual["ebitda"]
            ],

            increasing={
                "marker": {"color": GREEN}
            },

            decreasing={
                "marker": {"color": ORANGE}
            },

            totals={
                "marker": {"color": MINT}
            },

            connector={
                "line": {"color": GRAY}
            }
        )
    )

    fig.update_yaxes(
        title="EUR"
    )

    render_chart(fig)

    st.subheader("Monthly P&L")

    monthly = monthly_pnl(
        actual_entries,
        actual_activity,
        "Actual"
    )

    show_table(
        monthly[
            [
                "month",
                "total_revenue",
                "departmental_profit",
                "gop",
                "total_expenses",
                "ebitda",
                "ebitda_margin"
            ]
        ]
    )

    download_report(
        comparison,
        "titan_profit_and_loss.csv"
    )


# ==========================================
# DEPARTMENT PROFITABILITY
# ==========================================

elif page == "Department Profitability":

    st.header("Department Profitability")

    departments = department_summary(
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

    st.subheader("Revenue-generating Departments")

    fig = px.bar(
        operated,
        x="department_name",
        y=[
            "revenue",
            "expenses",
            "profit"
        ],
        barmode="group",
        color_discrete_sequence=[
            GREEN,
            ORANGE,
            MINT
        ],
        labels={
            "department_name": "Department",
            "value": "EUR"
        }
    )

    render_chart(fig)

    fig = px.bar(
        operated.sort_values(
            "profit_margin"
        ),
        x="profit_margin",
        y="department_name",
        orientation="h",
        text_auto=".2f",
        color_discrete_sequence=[GREEN],
        labels={
            "profit_margin": "Profit Margin (%)",
            "department_name": "Department"
        }
    )

    render_chart(fig)

    show_table(
        operated[
            [
                "department_name",
                "revenue",
                "expenses",
                "profit",
                "profit_margin",
                "labor_cost"
            ]
        ]
    )

    st.subheader("Support Department Costs")

    fig = px.bar(
        support.sort_values("expenses"),
        x="expenses",
        y="department_name",
        orientation="h",
        color_discrete_sequence=[ORANGE],
        labels={
            "expenses": "Expenses (EUR)",
            "department_name": "Department"
        }
    )

    render_chart(fig)

    st.subheader("Department Budget Variances")

    comparison = compare_departments(
        actual_entries,
        budget_entries
    )

    variance_chart(
        comparison,
        "department_name",
        "profit_variance"
    )

    show_table(
        comparison[
            [
                "department_name",
                "revenue_variance",
                "expense_variance",
                "labor_variance",
                "profit_variance",
                "status"
            ]
        ]
    )

    download_report(
        comparison,
        "titan_department_profitability.csv"
    )


# ==========================================
# COST CONTROL
# ==========================================

elif page == "Cost Control":

    st.header("Cost Control")

    grid = st.grid(
        3,
        min_column_width=200
    )

    grid.metric(
        "Total Modeled Expenses",
        compact_money(actual["total_expenses"])
    )

    grid.metric(
        "Fixed Costs",
        compact_money(actual["fixed_costs"])
    )

    grid.metric(
        "Variable Costs",
        compact_money(actual["variable_costs"])
    )

    costs = cost_breakdown(
        actual_entries
    )

    st.subheader("Fixed vs. Variable Costs")

    structure = costs.groupby(
        "cost_behavior",
        as_index=False
    )["cost"].sum()

    fig = px.pie(
        structure,
        names="cost_behavior",
        values="cost",
        hole=0.55,
        color_discrete_sequence=[
            GREEN,
            ORANGE
        ]
    )

    render_chart(fig)

    st.subheader("Department Cost Structure")

    fig = px.bar(
        costs,
        x="department_name",
        y="cost",
        color="cost_behavior",
        barmode="stack",
        color_discrete_sequence=[
            GREEN,
            ORANGE
        ],
        labels={
            "department_name": "Department",
            "cost": "Cost (EUR)",
            "cost_behavior": "Cost Behavior"
        }
    )

    render_chart(fig)

    accounts = compare_accounts(
        actual_entries,
        budget_entries
    )

    expense_accounts = accounts[
        accounts["account_type"] == "Expense"
    ].copy()

    expense_accounts["account"] = (
        expense_accounts["department_name"]
        + " | "
        + expense_accounts["account_name"]
    )

    top_overruns = expense_accounts[
        expense_accounts["variance"] > 0
    ].nlargest(
        10,
        "variance"
    ).sort_values(
        "variance"
    )

    st.subheader("Top 10 Cost Overruns")

    if top_overruns.empty:

        st.success(
            "No cost overruns in this period."
        )

    else:

        fig = px.bar(
            top_overruns,
            x="variance",
            y="account",
            orientation="h",
            color_discrete_sequence=[RED],
            labels={
                "variance": "Cost Overrun (EUR)",
                "account": "Financial Account"
            }
        )

        render_chart(fig)

    st.subheader("Account-level Cost Analysis")

    department = st.selectbox(
        "Filter by department",
        ["All"] + sorted(
            expense_accounts[
                "department_name"
            ].unique().tolist()
        )
    )

    behavior = st.selectbox(
        "Cost behavior",
        [
            "All",
            "Fixed",
            "Variable"
        ]
    )

    filtered = expense_accounts.copy()

    if department != "All":

        filtered = filtered[
            filtered["department_name"]
            == department
        ]

    if behavior != "All":

        filtered = filtered[
            filtered["cost_behavior"]
            == behavior
        ]

    columns = [
        "account_code",
        "department_name",
        "account_name",
        "cost_behavior",
        "actual",
        "budget",
        "variance",
        "variance_pct",
        "status"
    ]

    show_table(filtered[columns])

    download_report(
        filtered[columns],
        "titan_cost_control.csv"
    )


# ==========================================
# LABOR PRODUCTIVITY
# ==========================================

elif page == "Labor Productivity":

    st.header("Labor Productivity & Flexible Budget")

    kpis = hotel_labor_kpis(
        actual_labor,
        actual_activity,
        actual
    )

    grid = st.grid(
        3,
        min_column_width=200
    )

    grid.metric(
        "Total Labor Cost",
        compact_money(kpis["labor_cost"])
    )

    grid.metric(
        "Total Labor Hours",
        f"{kpis['total_hours']:,.1f}"
    )

    grid.metric(
        "Labor Cost Ratio",
        pct(kpis["labor_cost_pct"])
    )

    grid.metric(
        "Average Hourly Cost",
        money(kpis["hourly_cost"])
    )

    grid.metric(
        "Revenue per Labor Hour",
        money(kpis["revenue_per_labor_hour"])
    )

    grid.metric(
        "Labor Cost per Occupied Room",
        money(
            kpis["labor_cost_per_occupied_room"]
        )
    )

    summary = labor_summary(
        actual_labor,
        actual_activity
    )

    st.subheader("Labor Cost by Department")

    fig = px.bar(
        summary,
        x="department_name",
        y=[
            "fixed_cost",
            "variable_cost"
        ],
        barmode="stack",
        color_discrete_sequence=[
            GREEN,
            MINT
        ],
        labels={
            "department_name": "Department",
            "value": "Labor Cost (EUR)"
        }
    )

    render_chart(fig)

    show_table(
        summary[
            [
                "department_name",
                "total_hours",
                "labor_cost",
                "hourly_cost",
                "hours_per_occupied_room",
                "hours_per_guest_night"
            ]
        ]
    )

    st.subheader("Flexible Labor Budget")

    comparison = compare_labor(
        actual_labor,
        budget_labor,
        actual_activity,
        budget_activity
    )

    variances = labor_variance_summary(
        comparison
    )

    grid = st.grid(
        3,
        min_column_width=220
    )

    grid.metric(
        "Original Budget",
        compact_money(
            comparison["budget_cost"].sum()
        )
    )

    grid.metric(
        "Flexible Budget",
        compact_money(
            comparison["flexible_budget"].sum()
        )
    )

    grid.metric(
        "Actual Labor Cost",
        compact_money(
            comparison["actual_cost"].sum()
        ),
        delta=signed_money(
            comparison["total_variance"].sum()
        ),
        delta_color="inverse"
    )

    drivers = pd.DataFrame({

        "Driver": [
            "Activity",
            "Efficiency",
            "Hourly Rate"
        ],

        "Variance": [
            comparison["activity_variance"].sum(),
            comparison["efficiency_variance"].sum(),
            comparison["rate_variance"].sum()
        ]
    })

    variance_chart(
        drivers,
        "Driver",
        "Variance",
        favorable_positive=False
    )

    st.caption(
        "Positive cost variances indicate higher "
        "spending. Activity variance is not "
        "necessarily an operational inefficiency."
    )

    st.subheader("Labor Variance by Department")

    show_table(variances)

    download_report(
        comparison,
        "titan_labor_productivity.csv"
    )


# ==========================================
# BUDGET VS ACTUAL
# ==========================================

elif page == "Budget vs. Actual":

    st.header("Budget vs. Actual Intelligence")

    performance = budget_performance(
        actual,
        budget
    )

    show_table(performance)

    monthly = monthly_budget_analysis(
        period_entries,
        period_activity
    )

    st.subheader("Monthly EBITDA Performance")

    fig = px.bar(
        monthly,
        x="month",
        y=[
            "ebitda_actual",
            "ebitda_budget"
        ],
        barmode="group",
        color_discrete_sequence=[
            GREEN,
            GRAY
        ],
        labels={
            "month": "Month",
            "value": "EBITDA (EUR)"
        }
    )

    render_chart(fig)

    st.subheader("Monthly EBITDA Variance")

    variance_chart(
        monthly,
        "month",
        "ebitda_variance"
    )

    st.subheader("Cumulative EBITDA")

    line_chart(
        monthly,
        "month",
        [
            "cumulative_ebitda_actual",
            "cumulative_ebitda_budget"
        ]
    )

    st.subheader("EBITDA Variance Bridge")

    bridge = build_ebitda_bridge(
        actual,
        budget
    )

    fig = go.Figure(
        go.Waterfall(
            measure=bridge["measure"],
            x=bridge["driver"],
            y=bridge["amount"],
            increasing={
                "marker": {"color": GREEN}
            },
            decreasing={
                "marker": {"color": RED}
            },
            totals={
                "marker": {"color": MINT}
            },
            connector={
                "line": {"color": GRAY}
            }
        )
    )

    fig.update_yaxes(
        title="EUR"
    )

    render_chart(fig)

    show_table(
        bridge[
            [
                "driver",
                "amount",
                "cumulative"
            ]
        ]
    )

    download_report(
        monthly,
        "titan_budget_analysis.csv"
    )


# ==========================================
# BREAK-EVEN ANALYSIS
# ==========================================

elif page == "Break-even Analysis":

    st.header("Break-even Analysis")

    scenario_name = st.radio(
        "Financial scenario",
        ["Actual", "Budget"],
        horizontal=True
    )

    scope = st.radio(
        "Profitability scope",
        ["GOP", "EBITDA"],
        index=1,
        horizontal=True
    )

    if scenario_name == "Actual":

        selected_entries = actual_entries
        selected_activity = actual_activity

    else:

        selected_entries = budget_entries
        selected_activity = budget_activity

    summary = calculate_break_even(
        selected_entries,
        selected_activity,
        scope
    )

    grid = st.grid(
        3,
        min_column_width=220
    )

    grid.metric(
        "Period Occupancy",
        pct(summary["actual_occupancy"])
    )

    grid.metric(
        "Break-even Occupancy",
        (
            pct(summary["break_even_occupancy"])

            if np.isfinite(
                summary["break_even_occupancy"]
            )

            else "Not attainable"
        )
    )

    grid.metric(
        "Occupancy Safety Buffer",
        (
            f"{summary['occupancy_buffer_pp']:.2f} pp"

            if np.isfinite(
                summary["occupancy_buffer_pp"]
            )

            else "N/A"
        )
    )

    grid.metric(
        "Fixed Costs",
        compact_money(summary["fixed_costs"])
    )

    grid.metric(
        "Contribution per Occupied Room",
        money(summary["contribution_per_room"])
    )

    grid.metric(
        "Minimum Occupied Room Nights",
        (
            f"{summary['minimum_rooms']:,.0f}"

            if np.isfinite(
                summary["minimum_rooms"]
            )

            else "N/A"
        )
    )

    if not summary["feasible"]:

        st.warning(
            "Break-even is not attainable "
            "within the modeled inventory."
        )

    st.subheader("Revenue and Cost Intersection")

    curve = build_break_even_curve(
        summary
    )

    fig = go.Figure()

    for column, label, color in [

        ("revenue", "Revenue", MINT),

        ("total_costs", "Total Costs", ORANGE),

        ("fixed_costs", "Fixed Costs", GRAY)

    ]:

        fig.add_trace(
            go.Scatter(
                x=curve["occupancy"],
                y=curve[column],
                mode="lines",
                name=label,
                line={
                    "color": color,
                    "width": 3
                }
            )
        )

    if summary["feasible"]:

        fig.add_vline(
            x=summary["break_even_occupancy"],
            line_dash="dash",
            line_color=ORANGE,
            annotation_text="Break-even"
        )

    fig.add_vline(
        x=summary["actual_occupancy"],
        line_dash="dot",
        line_color=GREEN,
        annotation_text="Period Occupancy",
        annotation_position="bottom right"
    )

    fig.update_layout(
        xaxis_title="Occupancy (%)",
        yaxis_title="EUR"
    )

    render_chart(fig)

    st.subheader("Profitability Curve")

    fig = px.line(
        curve,
        x="occupancy",
        y="profit",
        color_discrete_sequence=[GREEN],
        labels={
            "occupancy": "Occupancy (%)",
            "profit": f"{scope} (EUR)"
        }
    )

    fig.add_hline(
        y=0,
        line_color=RED,
        line_dash="dash"
    )

    render_chart(fig)

    st.caption(
        "Linear break-even model with constant "
        "unit revenue and variable costs. "
        "This is not a cash-flow forecast."
    )

    show_table(
        pd.DataFrame([summary])
    )

    download_report(
        curve,
        "titan_break_even_curve.csv"
    )


# ==========================================
# PROFITABILITY SIMULATOR
# ==========================================

elif page == "Profitability Simulator":

    st.header("Profitability Simulator")

    st.caption(
        "Evaluate strategic decisions and their "
        "potential impact on hotel profitability."
    )

    strategy = st.selectbox(
        "Select strategy",
        list(PRESET_STRATEGIES.keys())
        + ["Custom Strategy"]
    )

    if strategy == "Custom Strategy":

        st.subheader("Scenario Parameters")

        c1, c2 = st.columns(2)

        with c1:

            occupancy_change = st.slider(
                "Occupancy change (pp)",
                -30.0,
                20.0,
                0.0,
                0.5
            )

            adr_change = st.slider(
                "ADR change (%)",
                -30.0,
                30.0,
                0.0,
                1.0
            )

            ancillary_change = st.slider(
                "Ancillary spending change (%)",
                -30.0,
                30.0,
                0.0,
                1.0
            )

            commission_change = st.slider(
                "Commission cost change (%)",
                -30.0,
                30.0,
                0.0,
                1.0
            )

        with c2:

            labor_rate_change = st.slider(
                "Labor hourly cost change (%)",
                -10.0,
                20.0,
                0.0,
                1.0
            )

            variable_hours_change = st.slider(
                "Variable labor hours change (%)",
                -20.0,
                20.0,
                0.0,
                1.0
            )

            other_cost_change = st.slider(
                "Other operating cost change (%)",
                -20.0,
                20.0,
                0.0,
                1.0
            )

        parameters = {

            "occupancy_change_pp":
                occupancy_change,

            "adr_change_pct":
                adr_change,

            "ancillary_spend_change_pct":
                ancillary_change,

            "commission_change_pct":
                commission_change,

            "labor_rate_change_pct":
                labor_rate_change,

            "variable_labor_hours_change_pct":
                variable_hours_change,

            "other_cost_change_pct":
                other_cost_change
        }

    else:

        parameters = PRESET_STRATEGIES[
            strategy
        ].copy()

        with st.expander(
            "View strategy assumptions"
        ):

            if parameters:

                for key, value in parameters.items():

                    st.write(
                        f"{format_label(key)}: "
                        f"{value:+.1f}"
                    )

            else:

                st.write(
                    "No changes to baseline."
                )

    projected, impacts = simulate_profitability(
        actual_entries,
        actual_activity,
        **parameters
    )

    st.subheader("Projected Financial Results")

    grid = st.grid(
        3,
        min_column_width=220
    )

    grid.metric(
        "Projected EBITDA",
        compact_money(projected["ebitda"]),
        delta=signed_money(
            projected["ebitda_change"]
        ),
        border=True
    )

    grid.metric(
        "Projected GOP",
        compact_money(projected["gop"]),
        delta=signed_money(
            projected["gop_change"]
        ),
        border=True
    )

    grid.metric(
        "Projected EBITDA Margin",
        pct(projected["ebitda_margin"]),
        delta=(
            f"{projected['ebitda_margin_change_pp']:+.2f} pp"
        ),
        border=True
    )

    grid.metric(
        "Projected Revenue",
        compact_money(
            projected["total_revenue"]
        ),
        delta=signed_money(
            projected["revenue_change"]
        )
    )

    grid.metric(
        "Projected Occupancy",
        pct(projected["occupancy"]),
        delta=(
            f"{projected['occupancy_change_pp']:+.2f} pp"
        )
    )

    grid.metric(
        "Projected ADR",
        money(projected["adr"])
    )

    st.subheader("Baseline vs. Projected Results")

    comparison = pd.DataFrame({

        "Indicator": [
            "Total Revenue",
            "Total Expenses",
            "GOP",
            "EBITDA"
        ],

        "Baseline": [
            actual["total_revenue"],
            actual["total_expenses"],
            actual["gop"],
            actual["ebitda"]
        ],

        "Projected": [
            projected["total_revenue"],
            projected["total_expenses"],
            projected["gop"],
            projected["ebitda"]
        ]
    })

    fig = px.bar(
        comparison,
        x="Indicator",
        y=[
            "Baseline",
            "Projected"
        ],
        barmode="group",
        color_discrete_sequence=[
            GRAY,
            GREEN
        ],
        labels={
            "value": "EUR"
        }
    )

    render_chart(fig)

    st.subheader("Financial Impact by Account")

    impacts["account"] = (
        impacts["department_name"]
        + " | "
        + impacts["account_name"]
    )

    top_impacts = impacts.loc[
        impacts["profit_impact"].abs()
        .nlargest(10).index
    ].sort_values(
        "profit_impact"
    )

    top_impacts = top_impacts.copy()

    top_impacts["Direction"] = np.where(
        top_impacts["profit_impact"] >= 0,
        "Positive",
        "Negative"
    )

    fig = px.bar(
        top_impacts,
        x="profit_impact",
        y="account",
        orientation="h",
        color="Direction",
        color_discrete_map={
            "Positive": GREEN,
            "Negative": RED
        },
        labels={
            "profit_impact": "EBITDA Impact (EUR)",
            "account": "Financial Account"
        }
    )

    render_chart(fig)

    st.subheader("Compare Predefined Strategies")

    strategies = compare_strategies(
        actual_entries,
        actual_activity
    )

    strategies["Direction"] = np.where(
        strategies["ebitda_change"] >= 0,
        "Positive",
        "Negative"
    )

    fig = px.bar(
        strategies.sort_values(
            "ebitda_change"
        ),
        x="ebitda_change",
        y="strategy",
        orientation="h",
        color="Direction",
        color_discrete_map={
            "Positive": GREEN,
            "Negative": RED
        },
        labels={
            "ebitda_change": "EBITDA Impact (EUR)",
            "strategy": "Strategy"
        }
    )

    render_chart(fig)

    show_table(
        strategies[
            [
                "rank",
                "strategy",
                "occupancy",
                "adr",
                "total_revenue",
                "gop",
                "ebitda",
                "ebitda_margin",
                "ebitda_change",
                "ebitda_change_pct"
            ]
        ]
    )

    download_report(
        impacts,
        "titan_custom_scenario.csv"
    )

    download_report(
        strategies.drop(columns="Direction"),
        "titan_strategy_comparison.csv"
    )

    st.caption(
        "Scenarios are illustrative financial "
        "simulations, not commercial forecasts. "
        "Occupancy and ADR are modeled independently. "
        "Implementation costs and daily staffing "
        "constraints are excluded."
    )


# ==========================================
# FOOTER
# ==========================================

st.divider()

st.caption(
    "TITAN | Developed by Julia Fischer "
    "· Hospitality Technology Portfolio"
)

st.caption(
    "Room revenue and operational activity are "
    "derived from the synthetic ATLAS dataset. "
    "Additional revenues, expenses and budgets "
    "are simulated. Financial reporting follows "
    "a simplified USALI-inspired structure."
)
