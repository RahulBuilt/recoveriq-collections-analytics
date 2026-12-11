CREATE SCHEMA IF NOT EXISTS analytics;

-- Mature scope: 2012-2015 vintages, resolved outcomes only
CREATE OR REPLACE VIEW analytics.v_mature_loans AS
SELECT * FROM clean.loans
WHERE issue_year BETWEEN 2012 AND 2015
  AND status_group IN ('Fully Paid', 'Charged Off');

-- Vintage performance across all issue years
CREATE OR REPLACE VIEW analytics.v_vintage_performance AS
SELECT
  issue_year,
  count(*)                                                         AS loans,
  round(sum(funded_amnt) / 1e6, 1)                                 AS funded_musd,
  count(*) FILTER (WHERE status_group IN ('Fully Paid','Charged Off')) AS resolved_loans,
  count(*) FILTER (WHERE status_group = 'Charged Off')             AS charged_off_loans,
  round(100.0 * count(*) FILTER (WHERE status_group = 'Charged Off')
        / NULLIF(count(*) FILTER (WHERE status_group IN ('Fully Paid','Charged Off')), 0), 2)
                                                                   AS chargeoff_rate_resolved_pct,
  round(100.0 * count(*) FILTER (WHERE status_group NOT IN ('Fully Paid','Charged Off'))
        / count(*), 1)                                             AS still_active_pct,
  round(100.0 * sum(recoveries) FILTER (WHERE status_group = 'Charged Off')
        / NULLIF(sum(charged_off_balance), 0), 2)                  AS recovery_rate_pct,
  round(100.0 * sum(net_recoveries) FILTER (WHERE status_group = 'Charged Off')
        / NULLIF(sum(charged_off_balance), 0), 2)                  AS net_recovery_rate_pct
FROM clean.loans
GROUP BY issue_year;

-- Segment summary on the mature scope
CREATE OR REPLACE VIEW analytics.v_segment_summary AS
WITH seg AS (
  SELECT 'grade' AS dimension, grade AS segment, funded_amnt, status_group, charged_off_balance, net_recoveries FROM analytics.v_mature_loans
  UNION ALL SELECT 'dti_band',       dti_band,                funded_amnt, status_group, charged_off_balance, net_recoveries FROM analytics.v_mature_loans
  UNION ALL SELECT 'fico_band',      fico_band,               funded_amnt, status_group, charged_off_balance, net_recoveries FROM analytics.v_mature_loans
  UNION ALL SELECT 'purpose',        purpose,                 funded_amnt, status_group, charged_off_balance, net_recoveries FROM analytics.v_mature_loans
  UNION ALL SELECT 'term',           term_months::text || ' months', funded_amnt, status_group, charged_off_balance, net_recoveries FROM analytics.v_mature_loans
  UNION ALL SELECT 'state',          addr_state,              funded_amnt, status_group, charged_off_balance, net_recoveries FROM analytics.v_mature_loans
  UNION ALL SELECT 'home_ownership', home_ownership,          funded_amnt, status_group, charged_off_balance, net_recoveries FROM analytics.v_mature_loans
)
SELECT
  dimension,
  COALESCE(segment, 'Unknown')                                     AS segment,
  count(*)                                                         AS loans,
  round(sum(funded_amnt) / 1e6, 2)                                 AS funded_musd,
  count(*) FILTER (WHERE status_group = 'Charged Off')             AS charged_off_loans,
  round(100.0 * count(*) FILTER (WHERE status_group = 'Charged Off') / count(*), 2)
                                                                   AS chargeoff_rate_pct,
  round(sum(charged_off_balance) / 1e6, 2)                         AS chargeoff_balance_musd,
  round(sum(net_recoveries) / 1e6, 2)                              AS net_recovered_musd,
  round(100.0 * sum(net_recoveries) / NULLIF(sum(charged_off_balance), 0), 2)
                                                                   AS net_recovery_rate_pct,
  round((sum(charged_off_balance) - sum(net_recoveries)) / 1e6, 2) AS net_loss_musd
FROM seg
GROUP BY dimension, COALESCE(segment, 'Unknown');

-- Headline KPIs on the mature scope
CREATE OR REPLACE VIEW analytics.v_portfolio_kpis AS
SELECT
  count(*)                                                         AS loans,
  round(sum(funded_amnt) / 1e6, 1)                                 AS funded_musd,
  count(*) FILTER (WHERE status_group = 'Charged Off')             AS charged_off_loans,
  round(100.0 * count(*) FILTER (WHERE status_group = 'Charged Off') / count(*), 2)
                                                                   AS chargeoff_rate_pct,
  round(sum(charged_off_balance) / 1e6, 1)                         AS chargeoff_balance_musd,
  round(sum(net_recoveries) / 1e6, 1)                              AS net_recovered_musd,
  round(100.0 * sum(net_recoveries) / NULLIF(sum(charged_off_balance), 0), 2)
                                                                   AS net_recovery_rate_pct,
  round((sum(charged_off_balance) - sum(net_recoveries)) / 1e6, 1) AS net_loss_musd
FROM analytics.v_mature_loans;

-- Delinquency funnel on the full portfolio
CREATE OR REPLACE VIEW analytics.v_delinquency_funnel AS
SELECT
  status_group,
  count(*)                                   AS loans,
  round(sum(funded_amnt) / 1e6, 1)           AS funded_musd,
  round(sum(out_prncp) / 1e6, 1)             AS outstanding_principal_musd
FROM clean.loans
GROUP BY status_group;
