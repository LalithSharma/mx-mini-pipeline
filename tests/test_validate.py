import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from validate import validate

REF = {
    "counterparties": {"CLIENT_ACME"},
    "portfolios": {"FX_PARIS_DESK1"},
    "currencies": {"EUR", "USD"},
    "external_refs": {"OMS-DUP"},
}

def good():
    return {
        "externalRef": "OMS-1", "instrument": "FX_FORWARD",
        "portfolio": "FX_PARIS_DESK1", "counterparty": "CLIENT_ACME",
        "buyCurrency": "EUR", "buyAmount": "5000000",
        "sellCurrency": "USD", "rate": "1.0850",
        "tradeDate": "2026-12-07", "maturityDate": "2027-03-09",
    }

def test_good_trade():
    errors, trade = validate(good(), REF)
    assert errors == []
    assert str(trade["sell_amount"]) == "5425000.00"

def test_unknown_counterparty():
    raw = good(); raw["counterparty"] = "CLIENT_UNKNOWN"
    errors, _ = validate(raw, REF)
    assert any("counterparty" in e for e in errors)

def test_duplicate_ref():
    raw = good(); raw["externalRef"] = "OMS-DUP"
    errors, _ = validate(raw, REF)
    assert any("Duplicate" in e for e in errors)

def test_weekend_maturity():
    raw = good(); raw["maturityDate"] = "2027-03-07"  # a Sunday
    errors, _ = validate(raw, REF)
    assert any("business day" in e for e in errors)