CREATE SCHEMA IF NOT EXISTS clean;

-- Safe text->number converter: strips %, commas, spaces; returns NULL if not numeric
CREATE OR REPLACE FUNCTION clean.to_num(t text) RETURNS numeric
LANGUAGE sql IMMUTABLE AS $$
  SELECT CASE
    WHEN regexp_replace(t, '[%,\s]', '', 'g') ~ '^-?[0-9]+(\.[0-9]+)?$'
    THEN regexp_replace(t, '[%,\s]', '', 'g')::numeric
  END
$$;

DROP TABLE IF EXISTS clean.loans;
CREATE TABLE clean.loans AS
WITH base AS (
  SELECT
    r.id::bigint                                              AS loan_id,
    clean.to_num(r.loan_amnt)                                 AS loan_amnt,
    clean.to_num(r.funded_amnt)                               AS funded_amnt,
    NULLIF(regexp_replace(r.term, '[^0-9]', '', 'g'), '')::int AS term_months,
    clean.to_num(r.int_rate)                                  AS int_rate_pct,
    clean.to_num(r.installment)                               AS installment,
    NULLIF(trim(r.grade), '')                                 AS grade,
    NULLIF(trim(r.sub_grade), '')                             AS sub_grade,
    NULLIF(trim(r.emp_length), '')                            AS emp_length,
    NULLIF(trim(r.home_ownership), '')                        AS home_ownership,
    clean.to_num(r.annual_inc)                                AS annual_inc,
    NULLIF(trim(r.verification_status), '')                   AS verification_status,
    CASE WHEN r.issue_d ~ '^[A-Za-z]{3}-[0-9]{4}$'
         THEN to_date(r.issue_d, 'Mon-YYYY') END              AS issue_date,
    trim(r.loan_status)                                       AS loan_status_raw,
    NULLIF(trim(r.purpose), '')                               AS purpose,
    NULLIF(trim(r.addr_state), '')                            AS addr_state,
    clean.to_num(r.dti)                                       AS dti,
    clean.to_num(r.delinq_2yrs)                               AS delinq_2yrs,
    clean.to_num(r.fico_range_low)                            AS fico_low,
    clean.to_num(r.fico_range_high)                           AS fico_high,
    clean.to_num(r.revol_util)                                AS revol_util_pct,
    clean.to_num(r.out_prncp)                                 AS out_prncp,
    clean.to_num(r.total_pymnt)                               AS total_pymnt,
    clean.to_num(r.total_rec_prncp)                           AS total_rec_prncp,
    clean.to_num(r.total_rec_int)                             AS total_rec_int,
    clean.to_num(r.total_rec_late_fee)                        AS total_rec_late_fee,
    clean.to_num(r.recoveries)                                AS recoveries,
    clean.to_num(r.collection_recovery_fee)                   AS collection_recovery_fee,
    CASE WHEN r.last_pymnt_d ~ '^[A-Za-z]{3}-[0-9]{4}$'
         THEN to_date(r.last_pymnt_d, 'Mon-YYYY') END         AS last_pymnt_date,
    clean.to_num(r.last_pymnt_amnt)                           AS last_pymnt_amnt,
    NULLIF(trim(r.application_type), '')                      AS application_type,
    NULLIF(trim(r.hardship_flag), '')                         AS hardship_flag,
    NULLIF(trim(r.debt_settlement_flag), '')                  AS debt_settlement_flag
  FROM raw.loans r
  WHERE r.id ~ '^[0-9]+$'
    AND NULLIF(trim(r.loan_status), '') IS NOT NULL
)
SELECT
  b.*,
  EXTRACT(YEAR FROM b.issue_date)::int                        AS issue_year,
  (b.fico_low + b.fico_high) / 2.0                            AS fico_mid,
  CASE
    WHEN b.loan_status_raw IN ('Fully Paid', 'Does not meet the credit policy. Status:Fully Paid') THEN 'Fully Paid'
    WHEN b.loan_status_raw IN ('Charged Off', 'Does not meet the credit policy. Status:Charged Off') THEN 'Charged Off'
    WHEN b.loan_status_raw = 'Default'            THEN 'Default'
    WHEN b.loan_status_raw = 'Late (31-120 days)' THEN 'Late 31-120'
    WHEN b.loan_status_raw = 'Late (16-30 days)'  THEN 'Late 16-30'
    WHEN b.loan_status_raw = 'In Grace Period'    THEN 'Grace Period'
    WHEN b.loan_status_raw = 'Current'            THEN 'Current'
    WHEN b.loan_status_raw = 'Issued'             THEN 'Issued'
    ELSE 'Other'
  END                                                         AS status_group,
  CASE
    WHEN b.dti IS NULL OR b.dti < 0 THEN 'Unknown'
    WHEN b.dti < 10 THEN '00-10'
    WHEN b.dti < 20 THEN '10-20'
    WHEN b.dti < 30 THEN '20-30'
    ELSE '30+'
  END                                                         AS dti_band,
  CASE
    WHEN b.fico_low IS NULL THEN 'Unknown'
    WHEN (b.fico_low + b.fico_high) / 2.0 < 660 THEN '<660'
    WHEN (b.fico_low + b.fico_high) / 2.0 < 700 THEN '660-699'
    WHEN (b.fico_low + b.fico_high) / 2.0 < 740 THEN '700-739'
    ELSE '740+'
  END                                                         AS fico_band
FROM base b;

-- Recovery fields (charged-off loans only)
ALTER TABLE clean.loans
  ADD COLUMN charged_off_balance numeric,
  ADD COLUMN net_recoveries numeric;

UPDATE clean.loans
SET charged_off_balance = GREATEST(funded_amnt - total_rec_prncp, 0),
    net_recoveries      = recoveries - collection_recovery_fee
WHERE status_group = 'Charged Off';

CREATE INDEX idx_loans_issue_year   ON clean.loans (issue_year);
CREATE INDEX idx_loans_status_group ON clean.loans (status_group);
CREATE INDEX idx_loans_grade        ON clean.loans (grade);
CREATE INDEX idx_loans_state        ON clean.loans (addr_state);
ANALYZE clean.loans;
