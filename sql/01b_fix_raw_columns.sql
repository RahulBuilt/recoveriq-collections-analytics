DO $$
DECLARE c text;
BEGIN
  SELECT column_name INTO c
  FROM information_schema.columns
  WHERE table_schema = 'raw' AND table_name = 'loans'
    AND column_name LIKE 'debt_settlement_flag%';
  IF c <> 'debt_settlement_flag' THEN
    EXECUTE format('ALTER TABLE raw.loans RENAME COLUMN %I TO debt_settlement_flag', c);
  END IF;
END $$;
