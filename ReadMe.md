# mx-mini-pipeline

A small practice project that mimics a **trade interface flow in a capital markets platform** (the kind of integration work done around systems like Murex MX.3): trade messages come in, get validated and booked, rejects are tracked, acknowledgements go back, and a reporting layer feeds downstream systems.

> **Disclaimer:** This is an independent learning project. It does not use Murex software, code, or schemas. The XML format is simplified and invented for practice. It is not real MXML.

## What it does

```
OMS (XML files)  ->  validate  ->  book in PostgreSQL  ->  ack file back
                        |
                        +-> reject table (with reasons) + rejected ack

trade table  ->  datamart (intraday + end-of-day refresh)  ->  reports / SQL
trade table  ->  end-of-day CSV export for a fake accounting system
```

## Features

- **Ingestion:** reads trade XML files from an inbox folder (acting as a message queue)
- **Validation:** required fields, numeric and date checks, business-day maturity, static data (counterparty, portfolio, currency), duplicate detection on the external reference
- **Booking:** inserts into a `trade` table with a generated trade number (`MX-1000000`, ...)
- **Reject handling:** failed messages go to `trade_reject` with the reason, and a rejected ack is written
- **Acknowledgements:** XML ack files written to an outbox folder
- **Export:** end-of-day CSV for a fake accounting system, with an export log so reruns never send a trade twice
- **Datamart:** `dm_position` with notional by portfolio, currency pair and maturity month
- **Refresh modes:** `--mode intraday` (incremental, can loop) and `--mode full` (end-of-day rebuild)
- **Window-function reporting:** running totals, share of total, change versus previous month
- **Operations:** logging to file, reject monitoring queries, connection retries, unit tests

## Tech

Python 3.10+, PostgreSQL, psycopg2, pytest. No other frameworks.

## Project structure

```
mx-mini-pipeline/
├── sql/            schema, seed data, datamart table
├── src/            ingest, validate, export, datamart refresh, db, logging
├── samples/        good and bad example trade files
├── tests/          unit tests for validation
└── data/           inbox / processed / rejected / outbox (runtime folders)
```

## Setup

1. Install Python 3.10+ and PostgreSQL.
2. Create a database named `mxmini` and run the SQL files in order:
   `sql/01_schema.sql`, `sql/02_seed.sql`, `sql/03_datamart.sql`
   (with pgAdmin's Query Tool, or `psql`).
3. Create a virtual environment and install dependencies:

   ```powershell
   python -m venv .venv
   .venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

4. Set the database connection (PowerShell):

   ```powershell
   $env:MX_DSN="dbname=mxmini user=postgres password=YOURPASSWORD host=localhost"
   ```

   On Mac/Linux: `export MX_DSN="dbname=mxmini user=postgres password=... host=localhost"`

## Usage

```powershell
pytest tests/

copy samples\good_trade.xml data\inbox\
copy samples\bad_trade_unknown_cpty.xml data\inbox\
python src\ingest.py

python src\refresh_datamart.py --mode full
python src\refresh_datamart.py --mode intraday --loop 60
python src\export.py
```

Expected ingest output:

```
BOOKED good_trade.xml -> MX-1000000
REJECTED bad_trade_unknown_cpty.xml: Unknown or inactive counterparty: CLIENT_UNKNOWN
```

## Example trade message

```xml
<trade>
  <externalRef>OMS-884213</externalRef>
  <instrument>FX_FORWARD</instrument>
  <portfolio>FX_PARIS_DESK1</portfolio>
  <counterparty>CLIENT_ACME</counterparty>
  <buyCurrency>EUR</buyCurrency>
  <buyAmount>5000000</buyAmount>
  <sellCurrency>USD</sellCurrency>
  <rate>1.0850</rate>
  <tradeDate>2026-12-07</tradeDate>
  <maturityDate>2027-03-09</maturityDate>
</trade>
```

## Design notes

- **Idempotency:** a unique constraint on `external_ref` stops double booking. The primary key on `trade_export_log (trade_no, target)` stops double export.
- **Validation is a pure function:** no database access, so it is easy to unit test. Static data is loaded once per file and passed in.
- **Why a separate datamart:** reporting queries run on `dm_position`, not on the live `trade` table, the same separation used in production trading platforms.
- **Why a full rebuild at end of day:** the intraday refresh is incremental and can miss late commits, so the full rebuild is the source of truth.

## Useful queries

```sql
-- Rejects per hour by reason
SELECT date_trunc('hour', created_at) AS hr, reason, COUNT(*)
FROM trade_reject GROUP BY 1, 2 ORDER BY hr DESC;

-- Running total per portfolio and currency pair
SELECT pf_code, ccy_pair, maturity_month, buy_notional,
       SUM(buy_notional) OVER (PARTITION BY pf_code, ccy_pair
                               ORDER BY maturity_month) AS running_buy
FROM dm_position;
```

## Limitations and next steps

- Weekends-only business day check, no holiday calendar yet
- Single instrument type (FX forward), single trade status flow
- Files stand in for a message queue (MQ/JMS in real systems)
- Ideas: holiday table, trade lifecycle workflow (VALIDATED, CONFIRMED, SETTLED), cancel/amend messages, Docker Compose setup, Linux cron scripts

## License

MIT