from db import get_conn

REFRESH_SQL = """
TRUNCATE dm_position;
INSERT INTO dm_position
    (pf_code, ccy_pair, maturity_month, trade_count,
     buy_notional, sell_notional)
SELECT pf_code,
       buy_ccy || '/' || sell_ccy,
       date_trunc('month', maturity_date)::date,
       COUNT(*),
       SUM(buy_amount),
       SUM(sell_amount)
FROM trade
WHERE status IN ('VALIDATED', 'CONFIRMED')
GROUP BY pf_code, buy_ccy, sell_ccy, date_trunc('month', maturity_date);
"""

def main():
    conn = get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute(REFRESH_SQL)
            cur.execute("SELECT COUNT(*) FROM dm_position")
            rows = cur.fetchone()[0]
        conn.commit()
        print(f"Datamart refreshed: {rows} rows")
    finally:
        conn.close()

if __name__ == "__main__":
    main()