
# TITAN | Hotel Profitability Intelligence

## Live Demo

[Launch TITAN | Hotel Profitability Intelligence](https://titan-profitability-intelligence.streamlit.app/)

**Financial Analytics · Hotel Controlling · Profitability Optimization**

TITAN is an interactive hotel financial intelligence platform designed to help hotel executives understand financial performance, identify cost inefficiencies, monitor departmental profitability and simulate strategic business decisions.

Developed by Julia Fischer, combining hotel operations management, revenue management, financial analysis and software development.

## Business Objectives

- Monitor hotel financial performance.
- Analyze departmental profitability.
- Identify budget deviations and cost overruns.
- Evaluate labor productivity and efficiency.
- Calculate operational and financial break-even points.
- Simulate strategic decisions and their impact on profitability.
- Support data-driven hotel management.

## Platform Modules

### 1. Executive Overview
- Total operating revenue
- Gross Operating Profit (GOP)
- Simplified EBITDA
- EBITDA and GOP margins
- Occupancy, ADR and RevPAR
- TRevPAR and GOPPAR
- Labor cost ratios
- Monthly financial performance

### 2. Profit & Loss
- USALI-inspired financial reporting
- Departmental revenue and expenses
- Undistributed operating expenses
- Management fees and property expenses
- Actual vs. Budget comparison
- Interactive financial waterfall charts

### 3. Department Profitability
- Rooms
- Food & Beverage
- Spa & Wellness
- Other operated departments
- Support department expenses
- Departmental profit margins
- Budget variance analysis

### 4. Cost Control
- Fixed and variable cost analysis
- Departmental cost structures
- Account-level expense monitoring
- Top 10 cost overruns
- Interactive financial filters

### 5. Labor Productivity
- Labor hours and costs by department
- Average hourly labor cost
- Revenue per labor hour
- Labor cost per occupied room
- Flexible labor budgeting
- Activity, efficiency and hourly rate variances

### 6. Budget vs. Actual
- Monthly financial performance
- Budget achievement indicators
- Cumulative EBITDA analysis
- EBITDA variance bridge
- Financial variance reconciliation

### 7. Break-even Analysis
- GOP break-even occupancy
- EBITDA break-even occupancy
- Contribution margin
- Minimum occupied room nights
- Margin of safety
- Interactive profitability curves

### 8. Profitability Simulator
- Occupancy adjustments
- ADR optimization scenarios
- Ancillary revenue growth
- Distribution commission adjustments
- Labor cost and productivity scenarios
- Operating cost optimization
- Combined strategies
- Downside stress testing

## Dataset

TITAN uses a synthetic financial dataset representing a fictional 180-room hotel in Lisbon.

| Dataset Attribute | Value |
|---|---:|
| Hotel capacity | 180 rooms |
| Analysis period | January - November 2026 |
| Analysis days | 334 |
| Available room nights | 60,120 |
| Occupied room nights | 47,940 |
| Departments | 11 |
| Financial accounts | 50 |
| Financial records | 33,400 |
| Labor records | 5,344 |
| Financial scenarios | Actual and Budget |

Room revenue and operational activity are derived from the synthetic ATLAS Revenue Intelligence dataset.

TITAN includes an independent budget and simulated ancillary revenues, operating expenses and labor costs.

## Financial Performance

| KPI | Actual |
|---|---:|
| Occupancy | 79.74% |
| ADR | EUR 146.67 |
| RevPAR | EUR 116.96 |
| Room Revenue | EUR 7,031,430.14 |
| Total Operating Revenue | EUR 9,213,643.97 |
| Total Expenses | EUR 7,240,524.16 |
| Gross Operating Profit | EUR 2,972,229.09 |
| GOP Margin | 32.26% |
| GOPPAR | EUR 49.44 |
| TRevPAR | EUR 153.25 |
| Simplified EBITDA | EUR 1,973,119.81 |
| EBITDA Margin | 21.42% |
| Labor Cost Ratio | 33.63% |

## Key Analytical Findings

### Budget Performance

Despite exceeding the revenue budget by EUR 45,534.67, the hotel generated an unfavorable EBITDA variance of EUR 243,626.92.

Total modeled expenses exceeded the budget by EUR 289,161.59.

### Labor Cost Analysis

The flexible labor budget explains the total labor cost overrun of EUR 155,416.49 through three components:

| Variance Driver | Financial Impact |
|---|---:|
| Activity variance | EUR 17,360.03 |
| Efficiency variance | EUR 18,891.25 |
| Hourly rate variance | EUR 119,165.21 |

Approximately 76.7% of the labor cost deviation is attributable to changes in hourly labor costs.

### Break-even Analysis

| Indicator | Result |
|---|---:|
| GOP Break-even Occupancy | 38.60% |
| EBITDA Break-even Occupancy | 51.05% |
| Actual Occupancy | 79.74% |
| EBITDA Occupancy Safety Buffer | 28.69 pp |
| Minimum Occupied Room Nights | 30,694 |
| EBITDA Break-even Revenue | EUR 5,899,017.88 |

### Profitability Optimization

The combined strategy evaluates the financial impact of:

- Increasing occupancy by 3 percentage points.
- Increasing ADR by 3%.
- Increasing ancillary spending by 5%.
- Reducing distribution commission costs by 10%.
- Reducing variable labor hours per unit of activity by 3%.
- Reducing other modeled operating costs by 2%.

| Indicator | Baseline | Combined Strategy |
|---|---:|---:|
| Occupancy | 79.74% | 82.74% |
| ADR | EUR 146.67 | EUR 151.07 |
| GOP | EUR 2,972,229.09 | EUR 3,628,866.90 |
| EBITDA | EUR 1,973,119.81 | EUR 2,609,393.32 |
| EBITDA Margin | 21.42% | 26.38% |

**Simulated EBITDA improvement: EUR 636,273.51 (+32.25%).**

These results represent illustrative financial scenarios rather than guaranteed commercial outcomes.

## Technology Stack

- Python
- Pandas
- NumPy
- SQLite
- Streamlit
- Plotly
- Git and GitHub

## Technical Architecture

- `app.py` - Interactive Streamlit dashboard
- `init_db.py` - Relational database architecture
- `export_atlas.py` - ATLAS data integration
- `generate_data.py` - Synthetic financial data generation
- `pnl.py` - Profit and Loss engine
- `department_analysis.py` - Departmental profitability and cost control
- `labor_analysis.py` - Labor productivity and flexible budgeting
- `budget_analysis.py` - Budget performance and EBITDA bridge
- `break_even.py` - Break-even analysis engine
- `profitability_simulator.py` - Financial scenario simulation
- `data/atlas_daily.csv` - Synthetic operational source dataset
- `.streamlit/config.toml` - Visual configuration

## Financial Data Integrity

TITAN implements automated validation for:

- ATLAS revenue reconciliation
- Database integrity
- Foreign key constraints
- Departmental financial reconciliation
- Monthly financial reconciliation
- Labor cost reconciliation
- Flexible budget variance decomposition
- EBITDA bridge reconciliation
- Break-even calculations
- Scenario baseline consistency
- Inventory capacity constraints
- Financial impact reconciliation

Monetary values are stored as integer cents to maintain financial precision.

## Installation

Clone the repository:

```bash
git clone https://github.com/Juliaelenfischer/project-titan.git
cd project-titan
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Launch the application:

```bash
python -m streamlit run app.py
```

The application automatically initializes its database using the included synthetic dataset.

## Model Limitations

TITAN is a hospitality technology portfolio project.

All data is synthetic and does not represent confidential hotel information.

Financial reporting uses a simplified USALI-inspired structure rather than a complete accounting implementation.

Profitability scenarios assume proportional relationships between activity and modeled variable costs. Demand elasticity, implementation costs and daily staffing constraints are excluded.

The break-even model is not a cash-flow forecast.

## Hospitality Technology Portfolio

TITAN is part of a broader hospitality technology ecosystem:

- **ATLAS** - Revenue Intelligence
- **ORION** - Forecasting & Pricing Intelligence
- **TITAN** - Hotel Profitability Intelligence
- **NEXUS** - Smart Hotel Operations (planned)
- **GIP** - Guest Identity Platform (planned)

## Author

**Julia Fischer**

Hotel Operations Manager | Hospitality Technology | Revenue Management | Financial Analytics

Combining hospitality expertise with technology to develop intelligent, data-driven solutions for the hotel industry.

GitHub: https://github.com/Juliaelenfischer
