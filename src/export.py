import csv
from datetime import datetime
from pathlib import Path

from db import get_conn

OUTBOX = Path(__file__).resolve().parent.parent / "data" / "outbox"
TARGET = "ACCOUNTING"

SELECT_SQL = """
SELECT t.trade_no, t.external_ref, t.pf_code, t.cpty_code,
       t.buy_ccy, t.buy_amount, t.sell_ccy, t.sell_amount,
       t.rate, t.trade_date, t.maturity_date
FROM trade t
LEFT JOIN trade_export_log l
       ON l.trade_no = t.trade_no AND l.target = %s
WHERE l.trade_no IS NULL AND t.status = 'VALIDATED'
ORDER BY t.trade_no
"""

def main():
    OUTBOX.mkdir(parents=True, exist_ok=True)
    conn = get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute(SELECT_SQL, (TARGET,))
            rows = cur.fetchall()
            if not rows:
                print("Nothing new to export")
                return
            name = f"export_{TARGET}_{datetime.now():%Y%m%d_%H%M%S}.csv"
            with open(OUTBOX / name, "w", newline="", encoding="utf-8") as f:
                w = csv.writer(f)
                w.writerow([d[0] for d in cur.description])
                w.writerows(rows)
            for r in rows:
                cur.execute(
                    "INSERT INTO trade_export_log (trade_no, target) "
                    "VALUES (%s, %s)", (r[0], TARGET))
        conn.commit()
        print(f"Exported {len(rows)} trade(s) to {name}")
    finally:
        conn.close()

if __name__ == "__main__":
    main()