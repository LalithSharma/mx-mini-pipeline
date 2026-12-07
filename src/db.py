# import os
# import psycopg2

# def get_conn():
#     return psycopg2.connect(os.getenv("MX_DSN", "dbname=mxmini"))

import os
import time
import psycopg2

def get_conn(retries=3, delay=2):
    dsn = os.getenv("MX_DSN")
    if not dsn:
        raise RuntimeError(
            "MX_DSN is not set. Example: "
            "dbname=mxmini user=postgres password=... host=localhost"
        )
    for attempt in range(1, retries + 1):
        try:
            return psycopg2.connect(dsn)
        except psycopg2.OperationalError:
            if attempt == retries:
                raise
            time.sleep(delay * attempt)