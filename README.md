# Credit Account Data Migration

A small, complete data migration: legacy credit accounts are mapped, cleansed, loaded into a new database and reconciled against control totals.

All data is synthetic. No real people or accounts are included.

## Result

| | Rows |
|---|---|
| Received | 552 |
| Loaded | 519 |
| Exact duplicates removed | 12 |
| Rejected for review | 21 |

Every row and every cent is accounted for. See `output/reconciliation_report.md`.

## How it works

1. **Map:** `mapping/data_map.csv` links each legacy field to its target table, field, type and rule.
2. **Cleanse:** `src/transforms.py` standardises dates, money, names, emails and phone numbers.
3. **Validate:** invalid required values are rejected, and every problem is written to `output/issue_log.csv`.
4. **Load:** customers and accounts load into SQLite in one transaction, with primary and foreign keys.
5. **Reconcile:** row counts and balances are compared with the control totals.
6. **Protect:** `output/masked_extract.csv` gives reporting users the data without names or contact details.

## Run it

```
pip install -r requirements.txt
python src/generate_data.py
python src/migrate.py
python -m pytest
```

## Design decisions

- **Conflicting duplicates are never guessed.** If one account has two balances, both rows go to review.
- **Money is stored as whole cents**, so totals match exactly.
- **The issue log holds no names or contact details**, only the row, account reference, field and problem.

## Limits

This is a learning project. A production version would also need encryption, access control, an approved retention policy and sign-off from the data owner. SQLite stands in for a server database.
