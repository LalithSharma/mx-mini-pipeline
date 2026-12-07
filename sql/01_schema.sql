CREATE TABLE counterparty (
    cpty_code   VARCHAR(30) PRIMARY KEY,
    name        VARCHAR(100) NOT NULL,
    active      BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE portfolio (
    pf_code     VARCHAR(30) PRIMARY KEY,
    desk        VARCHAR(50) NOT NULL,
    open        BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE currency (
    ccy_code    CHAR(3) PRIMARY KEY
);

CREATE SEQUENCE trade_no_seq START 1000000;

CREATE TABLE trade (
    trade_no       BIGINT PRIMARY KEY DEFAULT nextval('trade_no_seq'),
    external_ref   VARCHAR(50) NOT NULL UNIQUE,   -- blocks duplicates
    instrument     VARCHAR(30) NOT NULL,
    pf_code        VARCHAR(30) NOT NULL REFERENCES portfolio(pf_code),
    cpty_code      VARCHAR(30) NOT NULL REFERENCES counterparty(cpty_code),
    buy_ccy        CHAR(3) NOT NULL REFERENCES currency(ccy_code),
    buy_amount     NUMERIC(18,2) NOT NULL CHECK (buy_amount > 0),
    sell_ccy       CHAR(3) NOT NULL REFERENCES currency(ccy_code),
    sell_amount    NUMERIC(18,2) NOT NULL CHECK (sell_amount > 0),
    rate           NUMERIC(12,6) NOT NULL,
    trade_date     DATE NOT NULL,
    maturity_date  DATE NOT NULL,
    status         VARCHAR(20) NOT NULL DEFAULT 'VALIDATED',
    created_at     TIMESTAMP NOT NULL DEFAULT now(),
    CHECK (maturity_date > trade_date),
    CHECK (buy_ccy <> sell_ccy)
);

CREATE TABLE trade_reject (
    reject_id     SERIAL PRIMARY KEY,
    file_name     VARCHAR(200) NOT NULL,
    external_ref  VARCHAR(50),
    reason        TEXT NOT NULL,
    created_at    TIMESTAMP NOT NULL DEFAULT now()
);

CREATE TABLE trade_export_log (
    trade_no     BIGINT NOT NULL REFERENCES trade(trade_no),
    target       VARCHAR(30) NOT NULL,            -- e.g. 'ACCOUNTING'
    exported_at  TIMESTAMP NOT NULL DEFAULT now(),
    PRIMARY KEY (trade_no, target)                -- prevents double export
);

CREATE INDEX idx_trade_pf ON trade(pf_code);
CREATE INDEX idx_trade_maturity ON trade(maturity_date);