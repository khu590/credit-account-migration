"""Cleansing rules. Each takes a raw value and returns a clean one, or None if invalid."""
import re
from datetime import datetime
from decimal import Decimal, InvalidOperation

DATE_FORMATS = ("%d/%m/%Y", "%Y-%m-%d", "%d-%b-%Y")
PRODUCTS = {"PL": "Personal Loan", "CC": "Credit Card", "MTG": "Mortgage"}
STATUSES = {"A": "Active", "R": "Rescheduled", "C": "Closed"}


def clean_text(value):
    return " ".join(str(value).split()) or None


def first_name(value):
    parts = str(value).split()
    return parts[0].title() if len(parts) >= 2 else None


def last_name(value):
    parts = str(value).split()
    return " ".join(parts[1:]).title() if len(parts) >= 2 else None


def parse_date(value):
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(str(value).strip(), fmt).date().isoformat()
        except ValueError:
            continue
    return None


def clean_email(value):
    email = str(value).strip().lower()
    return email if re.fullmatch(r"[^@\s]+@[^@\s]+\.[a-z]{2,}", email) else None


def clean_phone(value):
    digits = re.sub(r"\D", "", str(value))
    if digits.startswith("353"):
        digits = digits[3:]
    digits = digits.lstrip("0")
    return f"+353{digits}" if 7 <= len(digits) <= 10 else None


def parse_cents(value):
    try:
        amount = Decimal(re.sub(r"[€,\s]", "", str(value)))
        return int(amount * 100) if amount.is_finite() else None
    except InvalidOperation:
        return None


def map_product(value):
    return PRODUCTS.get(str(value).strip().upper())


def map_status(value):
    return STATUSES.get(str(value).strip().upper())


TRANSFORMS = {f.__name__: f for f in (
    clean_text, first_name, last_name, parse_date, clean_email,
    clean_phone, parse_cents, map_product, map_status)}
