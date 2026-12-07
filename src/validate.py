import xml.etree.ElementTree as ET
from datetime import date
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

REQUIRED = [
    "externalRef", "instrument", "portfolio", "counterparty",
    "buyCurrency", "buyAmount", "sellCurrency", "rate",
    "tradeDate", "maturityDate",
]

class ParseError(Exception):
    pass

def parse_trade(path):
    """Read the XML file into a dict of raw strings."""
    try:
        root = ET.parse(path).getroot()
    except ET.ParseError as e:
        raise ParseError(f"Invalid XML: {e}")
    raw = {}
    for tag in REQUIRED:
        el = root.find(tag)
        raw[tag] = el.text.strip() if el is not None and el.text else None
    return raw

def is_business_day(d):
    return d.weekday() < 5  # weekends only for now; add a holiday table later

def validate(raw, ref):
    """
    raw: dict from parse_trade
    ref: {"counterparties": set, "portfolios": set,
          "currencies": set, "external_refs": set}
    Returns (errors, trade). trade is None if there are errors.
    """
    errors = []

    for tag in REQUIRED:
        if not raw.get(tag):
            errors.append(f"Missing field: {tag}")
    if errors:
        return errors, None

    # Numbers
    try:
        buy_amount = Decimal(raw["buyAmount"])
        rate = Decimal(raw["rate"])
    except InvalidOperation:
        return ["buyAmount or rate is not numeric"], None
    if buy_amount <= 0:
        errors.append("buyAmount must be positive")
    if rate <= 0:
        errors.append("rate must be positive")

    # Dates
    try:
        trade_date = date.fromisoformat(raw["tradeDate"])
        maturity = date.fromisoformat(raw["maturityDate"])
    except ValueError:
        errors.append("Dates must be in YYYY-MM-DD format")
        return errors, None
    if maturity <= trade_date:
        errors.append("maturityDate must be after tradeDate")
    if not is_business_day(maturity):
        errors.append("maturityDate is not a business day")

    # Static data
    if raw["counterparty"] not in ref["counterparties"]:
        errors.append(f"Unknown or inactive counterparty: {raw['counterparty']}")
    if raw["portfolio"] not in ref["portfolios"]:
        errors.append(f"Unknown or closed portfolio: {raw['portfolio']}")
    for tag in ("buyCurrency", "sellCurrency"):
        if raw[tag] not in ref["currencies"]:
            errors.append(f"Unknown currency in {tag}: {raw[tag]}")
    if raw["buyCurrency"] == raw["sellCurrency"]:
        errors.append("buyCurrency and sellCurrency must differ")

    # Duplicate check
    if raw["externalRef"] in ref["external_refs"]:
        errors.append(f"Duplicate externalRef: {raw['externalRef']}")

    if errors:
        return errors, None

    sell_amount = (buy_amount * rate).quantize(Decimal("0.01"), ROUND_HALF_UP)
    trade = {
        "external_ref": raw["externalRef"],
        "instrument": raw["instrument"],
        "pf_code": raw["portfolio"],
        "cpty_code": raw["counterparty"],
        "buy_ccy": raw["buyCurrency"],
        "buy_amount": buy_amount,
        "sell_ccy": raw["sellCurrency"],
        "sell_amount": sell_amount,
        "rate": rate,
        "trade_date": trade_date,
        "maturity_date": maturity,
    }
    return [], trade