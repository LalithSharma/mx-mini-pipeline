import shutil
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import psycopg2

from db import get_conn
from validate import ParseError, parse_trade, validate

BASE = Path(__file__).resolve().parent.parent / "data"
INBOX, PROCESSED = BASE / "inbox", BASE / "processed"
REJECTED, OUTBOX = BASE / "rejected", BASE / "outbox"

def load_ref(cur):
    cur.execute("SELECT cpty_code FROM counterparty WHERE active")
    cpties = {r[0] for r in cur.fetchall()}
    cur.execute("SELECT pf_code FROM portfolio WHERE open")
    pfs = {r[0] for r in cur.fetchall()}
    cur.execute("SELECT ccy_code FROM currency")
    ccys = {r[0] for r in cur.fetchall()}
    cur.execute("SELECT external_ref FROM trade")
    refs = {r[0] for r in cur.fetchall()}
    return {"counterparties": cpties, "portfolios": pfs,
            "currencies": ccys, "external_refs": refs}

def write_ack(external_ref, status, trade_no=None, reasons=None):
    root = ET.Element("ack")
    ET.SubElement(root, "externalRef").text = external_ref or "UNKNOWN"
    ET.SubElement(root, "status").text = status
    if trade_no:
        ET.SubElement(root, "tradeNo").text = f"MX-{trade_no}"
    for r in reasons or []:
        ET.SubElement(root, "reason").text = r
    name = f"ack_{external_ref or 'unknown'}_{status}.xml"
    ET.ElementTree(root).write(OUTBOX / name, encoding="utf-8",
                               xml_declaration=True)

def reject(conn, path, external_ref, errors):
    with conn.cursor() as cur:
        cur.execute(
            "INSERT INTO trade_reject (file_name, external_ref, reason) "
            "VALUES (%s, %s, %s)",
            (path.name, external_ref, "; ".join(errors)),
        )
    conn.commit()
    write_ack(external_ref, "REJECTED", reasons=errors)
    shutil.move(str(path), REJECTED / path.name)
    print(f"REJECTED {path.name}: {'; '.join(errors)}")

INSERT_SQL = """
INSERT INTO trade (external_ref, instrument, pf_code, cpty_code,
                   buy_ccy, buy_amount, sell_ccy, sell_amount, rate,
                   trade_date, maturity_date)
VALUES (%(external_ref)s, %(instrument)s, %(pf_code)s, %(cpty_code)s,
        %(buy_ccy)s, %(buy_amount)s, %(sell_ccy)s, %(sell_amount)s,
        %(rate)s, %(trade_date)s, %(maturity_date)s)
RETURNING trade_no
"""

def process_file(conn, path):
    try:
        raw = parse_trade(path)
    except ParseError as e:
        reject(conn, path, None, [str(e)])
        return

    ext_ref = raw.get("externalRef")
    with conn.cursor() as cur:
        ref = load_ref(cur)
    errors, trade = validate(raw, ref)
    if errors:
        reject(conn, path, ext_ref, errors)
        return

    try:
        with conn.cursor() as cur:
            cur.execute(INSERT_SQL, trade)
            trade_no = cur.fetchone()[0]
        conn.commit()
    except psycopg2.IntegrityError as e:
        conn.rollback()
        reject(conn, path, ext_ref, [f"Database constraint: {e.pgerror}"])
        return

    write_ack(ext_ref, "ACCEPTED", trade_no=trade_no)
    shutil.move(str(path), PROCESSED / path.name)
    print(f"BOOKED {path.name} -> MX-{trade_no}")

def main():
    for d in (INBOX, PROCESSED, REJECTED, OUTBOX):
        d.mkdir(parents=True, exist_ok=True)
    files = sorted(INBOX.glob("*.xml"))
    if not files:
        print("Inbox empty")
        return
    conn = get_conn()
    try:
        for f in files:
            process_file(conn, f)
    finally:
        conn.close()

if __name__ == "__main__":
    sys.exit(main())