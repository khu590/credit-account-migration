import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import migrate  # noqa: E402
import transforms as t  # noqa: E402


@pytest.mark.parametrize("raw", ["05/03/2020", "2020-03-05", "05-Mar-2020"])
def test_all_date_formats_give_the_same_result(raw):
    assert t.parse_date(raw) == "2020-03-05"


def test_impossible_date_is_invalid():
    assert t.parse_date("31/02/2020") is None


@pytest.mark.parametrize("raw,expected", [("€1,234.50", 123450), (" 99.99 ", 9999), ("N/A", None), ("", None)])
def test_money(raw, expected):
    assert t.parse_cents(raw) == expected


@pytest.mark.parametrize("raw", ["0209112345", "+353 20 9112345", "020-9112345"])
def test_phone_formats(raw):
    assert t.clean_phone(raw) == "+353209112345"


def test_unknown_status_is_invalid():
    assert t.map_status("X") is None


def test_full_run_reconciles(tmp_path):
    counts, checks = migrate.run(out_dir=tmp_path)
    assert counts["duplicate"] == 12
    assert counts["rejected"] == 21  # 6 balances + 5 statuses + 4 dates + 3 conflicting pairs
    assert all(expected == actual for _, expected, actual in checks)


def test_reconciliation_notices_a_lost_row(tmp_path):
    data = tmp_path / "data"
    data.mkdir()
    lines = (ROOT / "data" / "legacy_accounts.csv").read_text(encoding="utf-8").splitlines()
    (data / "legacy_accounts.csv").write_text("\n".join(lines[:-1]), encoding="utf-8")
    (data / "control_totals.csv").write_text((ROOT / "data" / "control_totals.csv").read_text())
    _, checks = migrate.run(data_dir=data, out_dir=tmp_path / "out")
    assert any(expected != actual for _, expected, actual in checks)
