INSERT INTO currency VALUES ('EUR'), ('USD'), ('GBP'), ('JPY'), ('CHF');

INSERT INTO counterparty VALUES
 ('CLIENT_ACME', 'Acme Corp', TRUE),
 ('CLIENT_BETA', 'Beta Industries', TRUE),
 ('CLIENT_OLD',  'Closed Client', FALSE);

INSERT INTO portfolio VALUES
 ('FX_PARIS_DESK1', 'FX Paris', TRUE),
 ('FX_PARIS_DESK2', 'FX Paris', TRUE),
 ('FX_LONDON_OLD',  'FX London', FALSE);