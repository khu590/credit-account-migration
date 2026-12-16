DROP TABLE IF EXISTS accounts;
DROP TABLE IF EXISTS customers;

CREATE TABLE customers (
    customer_id   TEXT PRIMARY KEY,
    first_name    TEXT NOT NULL,
    last_name     TEXT NOT NULL,
    date_of_birth TEXT NOT NULL,
    email         TEXT,
    phone         TEXT
);

-- One customer can have many accounts.
CREATE TABLE accounts (
    account_id    TEXT PRIMARY KEY,
    customer_id   TEXT NOT NULL REFERENCES customers (customer_id),
    product       TEXT NOT NULL,
    balance_cents INTEGER NOT NULL,
    opened_on     TEXT NOT NULL,
    status        TEXT NOT NULL CHECK (status IN ('Active', 'Rescheduled', 'Closed'))
);
