"""Create a synthetic legacy extract with deliberate data quality problems.

Every person and account here is invented. The script also writes control
totals, which is what a client would normally send alongside a data file.
"""
import csv
import random
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIELDS = ["CUST_NO", "FULL_NAME", "DOB", "EMAIL", "PHONE",
          "ACC_REF", "PROD_CD", "BAL", "OPEN_DT", "STAT_CD"]
FIRST = ["Aoife", "Conor", "Niamh", "Sean", "Priya", "Marek", "Grace", "Liam", "Sofia", "Daniel"]
LAST = ["Murphy", "Walsh", "Byrne", "Kelly", "Nowak", "Sharma", "Doyle", "Ryan", "Costa", "Lynch"]


def messy_date(rng, d):
    return d.strftime(rng.choice(["%d/%m/%Y", "%Y-%m-%d", "%d-%b-%Y"]))


def messy_money(rng, amount):
    return rng.choice([f"{amount:.2f}", f"€{amount:,.2f}", f" {amount:,.2f} "])


def build_rows(seed=42, customers=400):
    rng = random.Random(seed)
    rows, acc_no = [], 100000
    for i in range(customers):
        first, last = rng.choice(FIRST), rng.choice(LAST)
        dob = date(1955, 1, 1) + timedelta(days=rng.randrange(17000))
        phone = f"02091{rng.randrange(10000, 99999)}"
        person = {
            "CUST_NO": f"C{i + 1:05d}",
            "FULL_NAME": rng.choice([f"{first} {last}", f"{first.upper()} {last.upper()}", f"  {first}  {last} "]),
            "DOB": messy_date(rng, dob),
            "EMAIL": f"{first}.{last}{i}@Example.com",
            "PHONE": rng.choice([phone, f"+353 {phone[1:3]} {phone[3:]}", f"{phone[:3]}-{phone[3:]}"]),
        }
        for _ in range(rng.choice([1, 1, 2])):
            acc_no += 1
            amount = Decimal(rng.randrange(5000, 2500000)) / 100
            rows.append({**person,
                         "ACC_REF": f"A{acc_no}",
                         "PROD_CD": rng.choice(["PL", "CC", "MTG"]),
                         "BAL": messy_money(rng, amount),
                         "OPEN_DT": messy_date(rng, date(2012, 1, 1) + timedelta(days=rng.randrange(4500))),
                         "STAT_CD": rng.choice(["A", "A", "A", "R", "C"]),
                         "_amount": amount})

    # Plant defects in separate rows so each one has a single clear cause.
    picks = rng.sample(range(len(rows)), 45)
    for n in picks[:10]:
        rows[n]["EMAIL"] = "not-an-email"          # optional field: blank it, keep the row
    for n in picks[10:16]:
        rows[n]["BAL"], rows[n]["_amount"] = "N/A", None
    for n in picks[16:21]:
        rows[n]["STAT_CD"] = "X"                   # code that is not in the mapping
    for n in picks[21:25]:
        rows[n]["OPEN_DT"] = "31/02/2020"          # impossible date
    extra = [dict(rows[n]) for n in picks[25:37]]  # exact duplicates
    for n in picks[37:40]:                         # same account, different balance
        clash = dict(rows[n])
        clash["_amount"] += Decimal("100.00")
        clash["BAL"] = f"{clash['_amount']:.2f}"
        extra.append(clash)
    rows += extra
    rng.shuffle(rows)
    return rows


def main():
    rows = build_rows()
    out = ROOT / "data"
    out.mkdir(exist_ok=True)
    with open(out / "legacy_accounts.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, FIELDS, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    total = sum(r["_amount"] for r in rows if r["_amount"] is not None)
    with open(out / "control_totals.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["row_count", "balance_total"])
        w.writerow([len(rows), total])
    print(f"Created {len(rows)} rows, balance total {total:,.2f}")


if __name__ == "__main__":
    main()
