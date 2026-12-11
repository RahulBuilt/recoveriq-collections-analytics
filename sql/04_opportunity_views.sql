-- Priority segments: grade x term x FICO band, ranked by net loss
CREATE OR REPLACE VIEW analytics.v_priority_segments AS
WITH agg AS (
  SELECT
    grade, term_months, fico_band,
    count(*)                                              AS loans,
    sum(funded_amnt)                                      AS funded,
    count(*) FILTER (WHERE status_group = 'Charged Off')  AS charged_off_loans,
    sum(charged_off_balance)                              AS co_balance,
    sum(net_recoveries)                                   AS net_rec
  FROM analytics.v_mature_loans
  WHERE fico_band <> 'Unknown'
  GROUP BY grade, term_months, fico_band
), scored AS (
  SELECT *,
    (co_balance - net_rec) AS net_loss
  FROM agg
)
SELECT
  grade, term_months, fico_band, loans,
  round(funded / 1e6, 2)                                           AS funded_musd,
  round(100.0 * charged_off_loans / loans, 2)                      AS chargeoff_rate_pct,
  round(co_balance / 1e6, 2)                                       AS chargeoff_balance_musd,
  round(100.0 * net_rec / NULLIF(co_balance, 0), 2)                AS net_recovery_rate_pct,
  round(net_loss / 1e6, 2)                                         AS net_loss_musd,
  round(100.0 * net_loss / sum(net_loss) OVER (), 2)               AS share_of_net_loss_pct,
  rank() OVER (ORDER BY net_loss DESC)                             AS loss_rank,
  round(100.0 * sum(net_loss) OVER (ORDER BY net_loss DESC
        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)
        / sum(net_loss) OVER (), 1)                                AS cumulative_share_pct
FROM scored;

-- Heatmap: grade x DTI band
CREATE OR REPLACE VIEW analytics.v_grade_dti_heatmap AS
SELECT
  grade, dti_band,
  count(*)                                                         AS loans,
  round(100.0 * count(*) FILTER (WHERE status_group = 'Charged Off') / count(*), 2)
                                                                   AS chargeoff_rate_pct,
  round(100.0 * sum(net_recoveries) / NULLIF(sum(charged_off_balance), 0), 2)
                                                                   AS net_recovery_rate_pct,
  round((sum(charged_off_balance) - sum(net_recoveries)) / 1e6, 2) AS net_loss_musd
FROM analytics.v_mature_loans
WHERE dti_band <> 'Unknown'
GROUP BY grade, dti_band;

-- State recovery gap vs the 75th-percentile state
CREATE OR REPLACE VIEW analytics.v_state_recovery_gap AS
WITH st AS (
  SELECT
    addr_state AS state,
    count(*) FILTER (WHERE status_group = 'Charged Off') AS charged_off_loans,
    sum(charged_off_balance)                             AS co_balance,
    sum(net_recoveries)                                  AS net_rec
  FROM analytics.v_mature_loans
  WHERE addr_state IS NOT NULL
  GROUP BY addr_state
  HAVING count(*) FILTER (WHERE status_group = 'Charged Off') >= 1000
), rated AS (
  SELECT *, 100.0 * net_rec / co_balance AS rate FROM st
), bench AS (
  SELECT percentile_cont(0.75) WITHIN GROUP (ORDER BY rate) AS p75 FROM rated
)
SELECT
  r.state,
  r.charged_off_loans,
  round(r.co_balance / 1e6, 2)                          AS chargeoff_balance_musd,
  round(r.rate::numeric, 2)                             AS net_recovery_rate_pct,
  round(b.p75::numeric, 2)                              AS benchmark_p75_pct,
  round((GREATEST(b.p75 - r.rate, 0)::numeric / 100) * r.co_balance / 1e6, 2)
                                                        AS uplift_to_benchmark_musd
FROM rated r CROSS JOIN bench b;

-- Headline opportunity numbers
CREATE OR REPLACE VIEW analytics.v_opportunity_headlines AS
SELECT
  round(sum(charged_off_balance) / 1e6, 1)              AS chargeoff_balance_musd,
  round(sum(charged_off_balance) / 100 / 1e6, 2)        AS value_of_1pt_recovery_musd,
  (SELECT round(sum(uplift_to_benchmark_musd), 1) FROM analytics.v_state_recovery_gap)
                                                        AS state_gap_uplift_musd
FROM analytics.v_mature_loans;
