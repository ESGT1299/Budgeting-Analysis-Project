"""Clean a user-selected budgeting CSV and optionally append to a database."""
import argparse
import os
from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine

AMOUNTS = ["withdrawal_amt", "deposit_amt", "balance_amt"]
COLUMNS = ["date", "transaction_details", *AMOUNTS]


def categorize_transaction(detail, withdrawal, deposit):
    text = str(detail).lower()
    rules = (
        (("trf from", "trf frm"), "Incoming Transfer"),
        (("internal fund", "fdrl"), "Internal Fund Transfer"),
        (("remi",), "Remittance Fee"),
        (("gibl",), "Bank Charges"),
    )
    for patterns, category in rules:
        if any(pattern in text for pattern in patterns):
            return category
    if deposit > 0 and withdrawal == 0:
        return "Deposit"
    if withdrawal > 0 and deposit == 0:
        return "Withdrawal"
    return "Other"


def clean_transactions(data):
    data = data.copy()
    data.columns = data.columns.str.strip().str.lower().str.replace(" ", "_")
    data = data[COLUMNS].copy()
    data["date"] = pd.to_datetime(data["date"], errors="raise")
    if data["date"].isna().any():
        raise ValueError("Transaction dates are required.")
    for column in AMOUNTS:
        cleaned = data[column].astype("string").str.replace(",", "", regex=False).str.strip()
        data[column] = pd.to_numeric(cleaned.replace("", pd.NA), errors="raise").fillna(0)
    data["category"] = [
        categorize_transaction(detail, withdrawal, deposit)
        for detail, withdrawal, deposit in data[
            ["transaction_details", "withdrawal_amt", "deposit_amt"]
        ].itertuples(index=False, name=None)
    ]
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--load", action="store_true", help="Create a new transactions table")
    args = parser.parse_args()
    if args.input.resolve() == args.output.resolve():
        parser.error("Use distinct input and output paths.")
    database_url = os.environ.get("BUDGET_DATABASE_URL")
    if args.load and not database_url:
        parser.error("Set BUDGET_DATABASE_URL to an isolated destination.")
    if args.output.exists():
        parser.error("Output already exists. Use a new path.")
    result = clean_transactions(pd.read_csv(args.input))
    if args.load:
        engine = create_engine(database_url, hide_parameters=True)
        try:
            with engine.begin() as connection:
                result.to_sql("transactions", connection, if_exists="fail", index=False)
        finally:
            engine.dispose()
    result.to_csv(args.output, index=False, mode="x")
    print(f"Processed {len(result)} transactions.")


if __name__ == "__main__":
    main()
