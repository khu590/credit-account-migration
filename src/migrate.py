"""Extract, map, cleanse, load and reconcile legacy credit accounts."""
import sqlite3
import sys
from decimal import Decimal
from pathlib import Path

import pandas as pd

from transforms import TRANSFORMS

ROOT = Path(__file__).resolve().parents[1]


def read_csv(path):
    # Read everything as text so pandas does not guess types or turn "N/A" into blank.
    return pd.read_csv(path, dtype=str, keep_default_na=False)


def apply_mapping(source, mapping):
    """Return clean rows, plus a log of every invalid value."""
    missing = set(mapping.source_field) - set(source.columns)
    if missing:
        raise ValueError(f"Source file is missing mapped fields: {sorted(missing)}")
    clean, issues = pd.DataFrame(index=source.index), []
    for m in mapping.itertuples():
        column = f"{m.target_table}.{m.target_field}"
        clean[column] = pd.Series([TRANSFORMS[m.transform](v) for v in source[m.source_field]],
                                  index=source.index, dtype=object)
        for row in clean.index[clean[column].isna()]:
            issues.append({"source_row": row + 2,  # +2: header row, and counting from 1
                           "account_ref": source.at[row, "ACC_REF"],
                           "field": m.source_field,
                           "issue": "missing or invalid",
                           "action": "rejected" if m.required == "Y" else "set to blank"})
    return clean, issues


def split_rows(source, clean, issues):
    """Put every source row into exactly one group: load, duplicate or rejected."""
    outcome = pd.Series("load", index=source.index)
    rejected_rows = {i["source_row"] - 2 for i in issues if i["action"] == "rejected"}
    outcome[list(rejected_rows)] = "rejected"

    account_cols = [c for c in clean if c.startswith("accounts.")]
    valid = clean[outcome == "load"]
    for ref, group in valid.groupby("accounts.account_id"):
        if len(group) == 1:
            continue
        if len(group[account_cols].drop_duplicates()) == 1:
            outcome[group.index[1:]] = "duplicate"
            rows, issue, action = group.index[1:], "exact duplicate", "removed"
        else:
            # Two versions of the truth: a person must decide, so load neither.
            outcome[group.index] = "rejected"
            rows, issue, action = group.index, "conflicting duplicate", "rejected"
        issues += [{"source_row": r + 2, "account_ref": ref, "field": "ACC_REF",
                    "issue": issue, "action": action} for r in rows]
    return outcome


def load(clean, outcome, db):
    good = clean[outcome == "load"]
    tables = {}
    for table in ("customers", "accounts"):
        cols = [c for c in good if c.startswith(table + ".")]
        tables[table] = good[cols].rename(columns=lambda c: c.split(".")[1])
    # first() takes the first non-blank value, so one bad email does not hide a good one.
    customers = tables["customers"].groupby("customer_id", as_index=False).first()
    db.executescript((ROOT / "sql" / "schema.sql").read_text(encoding="utf-8"))
    db.execute("PRAGMA foreign_keys = ON")
    with db:  # one transaction: everything loads, or nothing does
        for table, frame in (("customers", customers), ("accounts", tables["accounts"])):
            frame = frame.astype(object).where(frame.notna(), None)
            marks = ",".join("?" * len(frame.columns))
            db.executemany(f"INSERT INTO {table} ({','.join(frame.columns)}) VALUES ({marks})",
                           frame.values.tolist())


def reconcile(clean, outcome, control, db):
    """Prove that nothing was lost. Returns (check, expected, actual) rows."""
    cents = clean["accounts.balance_cents"]

    def held_back(kind):
        return int(sum(v for v in cents[outcome == kind] if pd.notna(v)))

    loaded_rows, loaded_cents = db.execute(
        "SELECT COUNT(*), COALESCE(SUM(balance_cents), 0) FROM accounts").fetchone()
    orphans = db.execute("""SELECT COUNT(*) FROM accounts a LEFT JOIN customers c
                            ON c.customer_id = a.customer_id
                            WHERE c.customer_id IS NULL""").fetchone()[0]
    not_loaded = int((outcome != "load").sum())
    return [
        ("Rows received vs client control total", int(control.row_count), len(outcome)),
        ("Rows loaded + duplicates + rejected", int(control.row_count), loaded_rows + not_loaded),
        ("Balance in cents, all groups", int(Decimal(control.balance_total) * 100),
         loaded_cents + held_back("duplicate") + held_back("rejected")),
        ("Accounts without a customer", 0, orphans),
    ]


def masked_extract(db):
    """Extract for reporting with personal data removed or reduced."""
    return pd.read_sql("""
        SELECT a.account_id, substr(c.first_name, 1, 1) || '***' AS customer,
               substr(c.date_of_birth, 1, 4) AS birth_year,
               a.product, a.balance_cents / 100.0 AS balance, a.status
        FROM accounts a JOIN customers c USING (customer_id)
        ORDER BY a.account_id""", db)


def run(data_dir=ROOT / "data", out_dir=ROOT / "output"):
    out_dir.mkdir(exist_ok=True)
    source = read_csv(data_dir / "legacy_accounts.csv")
    mapping = read_csv(ROOT / "mapping" / "data_map.csv")
    control = read_csv(data_dir / "control_totals.csv").iloc[0]

    clean, issues = apply_mapping(source, mapping)
    outcome = split_rows(source, clean, issues)
    db = sqlite3.connect(out_dir / "target.db")
    try:
        load(clean, outcome, db)
        checks = reconcile(clean, outcome, control, db)
        masked_extract(db).to_csv(out_dir / "masked_extract.csv", index=False)
    finally:
        db.close()

    pd.DataFrame(issues).sort_values("source_row").to_csv(out_dir / "issue_log.csv", index=False)
    counts = outcome.value_counts()
    lines = ["# Reconciliation report", "", "| Outcome | Rows |", "|---|---|"]
    lines += [f"| {k} | {counts.get(k, 0)} |" for k in ("load", "duplicate", "rejected")]
    lines += ["", "| Check | Expected | Actual | Result |", "|---|---|---|---|"]
    lines += [f"| {n} | {e} | {a} | {'PASS' if e == a else 'FAIL'} |" for n, e, a in checks]
    report = "\n".join(lines) + "\n"
    (out_dir / "reconciliation_report.md").write_text(report, encoding="utf-8")
    print(report)
    return counts, checks


if __name__ == "__main__":
    _, results = run()
    sys.exit(0 if all(e == a for _, e, a in results) else 1)
