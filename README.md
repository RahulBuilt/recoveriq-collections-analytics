# RecoverIQ: Collections Portfolio Analytics

**Live demo:** [recoveriq.streamlit.app](https://recoveriq.streamlit.app)

**Which borrower segments drive charge-offs, and where should collections effort go first?**

An end-to-end analytics project: 2.9 million Lending Club loans loaded into PostgreSQL, cleaned and modelled in SQL, and served through an interactive Streamlit dashboard with an opportunity simulator.

![RecoverIQ overview](docs/overview.png)

## Headline findings

Scope: 826,616 loans issued 2012-2015 with a final outcome (fully paid or charged off), $12.25B funded.

| Metric | Value |
|---|---|
| Charge-off rate | 18.3% |
| Charged-off balance | $1.56B |
| Net recovered after fees | $180M (11.6% of charged-off balance) |
| **Net loss** | **$1.38B** |

1. **Loss is concentrated.** Two segments (grades D and E, 60-month term, FICO 660-699) are 9% of loans but 25% of net loss. The top 10 segments carry 76%.
2. **Recovery is flat while risk is not.** Charge-off rate climbs from 5.5% (grade A) to 45.5% (grade G), yet net recovery stays between 11.4% and 12.0% for every grade. A single collections strategy is applied to very different borrowers.
3. **Long loans drive losses.** 60-month loans are 29% of loans but 62% of net loss.
4. **Sizing the prize.** Each +1 percentage point of recovery is worth about $15.6M on this portfolio. Lifting lagging states to the 75th-percentile state is worth about $8.4M.

## Architecture

```
Kaggle CSV (2.9M rows, 142 cols)
        |  psql \copy
        v
  raw.loans            all columns as text, nothing lost
        |  sql/02_clean_loans.sql
        v
  clean.loans          typed, standardised, derived fields (vintage, FICO/DTI bands, balances)
        |  sql/03, sql/04
        v
  analytics.* views    KPIs, vintages, segments, priority ranking, heatmap, state gaps
        |  psql \copy -> CSV
        v
  dashboard/data/*.csv        76 KB of aggregates
        |
        v
  Streamlit + Plotly dashboard
```

The dashboard reads only pre-aggregated outputs, so it deploys on a free host without the 1.7 GB source file.

## Repository layout

```
sql/
  01_raw_schema.sql          raw table, 142 text columns
  01b_fix_raw_columns.sql    fixes a hidden carriage return on the last column name
  02_clean_loans.sql         typing, cleaning, derived fields
  03_analytics_views.sql     mature-loan scope, vintages, segments, KPIs, delinquency
  04_opportunity_views.sql   priority segments, grade x DTI heatmap, state gaps, headlines
dashboard/
  app.py                     Streamlit app (5 pages)
  data/                      exported aggregates used by the app
  requirements.txt
  .streamlit/config.toml
```

## Dashboard pages

- **Overview:** KPIs, risk versus recovery by grade, key findings.
- **Vintage and delinquency:** charge-off and recovery by issue year, share of loans still active, active balance by delinquency status.
- **Segment prioritiser:** grade x DTI heatmap, ranked priority segments, free segment explorer.
- **Opportunity simulator:** choose a recovery lift and scope, see the dollar impact and compare with the state-gap opportunity.
- **Methodology:** definitions, scope and limits.

## Run it

Dashboard only (no database needed):

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r dashboard/requirements.txt
streamlit run dashboard/app.py
```

Rebuild from raw data:

1. Download the dataset from Kaggle (`ethon0426/lending-club-20072020q1`) into `data/loan_status.csv`.
2. Create a PostgreSQL database and run the SQL files in order: `01_raw_schema.sql`, `01b_fix_raw_columns.sql`.
3. Load the file: `\copy raw.loans FROM 'data/loan_status.csv' WITH (FORMAT csv, HEADER true)`
4. Run `02_clean_loans.sql`, `03_analytics_views.sql`, `04_opportunity_views.sql`.
5. Export each `analytics` view to `dashboard/data/` as CSV (`kpis`, `headlines`, `vintage`, `segments`, `priority`, `heatmap`, `states`, `funnel`) and start the dashboard.

## Definitions

- **Charge-off rate** = charged-off loans / (fully paid + charged-off loans).
- **Charged-off balance** = funded amount minus principal repaid (an approximation of principal lost at charge-off).
- **Net recovery** = post-charge-off recoveries minus collection fees. **Net recovery rate** = net recovery / charged-off balance.
- **Net loss** = charged-off balance minus net recovery. Lost interest income is not counted.

## Design decisions

- **Mature vintages only (2012-2015).** Later loans are still running, so their charge-off and recovery rates are incomplete. Including them would understate risk.
- **Layered schemas** (`raw`, `clean`, `analytics`) keep the original data untouched and make every number traceable to a view.
- **Aggregates in the app.** Nothing is computed from raw rows at runtime, so the dashboard is fast and reproducible.

## Limitations

- One snapshot per loan, not monthly history, so true roll rates and time-to-recovery curves cannot be computed.
- No contact data (calls, messages, promises to pay), so channel and timing strategy cannot be evaluated.
- Some 2015 five-year loans were still active when the data was cut, which slightly overstates that vintage's charge-off rate.
- Segment and state differences are associations, not proven causes. The simulator is a sizing exercise on historical loans, not a forecast; real lift should be proven in a controlled test.

## Stack

PostgreSQL 16, SQL, Python, pandas, Plotly, Streamlit.

Built by [Rahul Kumar Yadav](https://github.com/RahulBuilt). Data: Lending Club public loan data (Kaggle).
