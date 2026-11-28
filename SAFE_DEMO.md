# Run the budgeting flow with synthetic data

The input needs the columns `date,transaction_details,withdrawal_amt,deposit_amt,balance_amt`.

```bash
python "clean_data_&_load_to_postgres.py" --input demo.csv --output demo-clean.csv
```

The cleaner normalizes dates and amounts, applies the existing categorization rules and writes to a new file. For an optional SQL load, set `BUDGET_DATABASE_URL` to a dedicated test destination and add `--load`. It creates a new `transactions` table and fails if that table already exists. The validation used three synthetic transactions and confirmed their categories in the output and their row count in a new SQLite database. The Tableau workbook and original spreadsheet were outside this test.
