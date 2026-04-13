-- ────────────────────────────────────────────────────────────
-- FACT TABLE  (one row = one line item in one transaction)
-- ────────────────────────────────────────────────────────────

CREATE TABLE IF NOT EXISTS sales (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    -- POS keys
    transaction_id  TEXT NOT NULL,
    payment_id      TEXT,

    -- Denormalized columns for zero-join analytics queries (stores raw text fields from the CSV export)
    item_name       TEXT NOT NULL,
    dish_type       TEXT NOT NULL DEFAULT 'Other', -- no strict CHECK constraint — unexpected POS categories should not block writes
    category_name   TEXT,
    price_point     TEXT,

    -- Financials
    price           NUMERIC(10,2) NOT NULL, -- no > 0 constraint — POS may have $0 complimentary items
    qty             NUMERIC(8,2)  NOT NULL DEFAULT 1,
    revenue         NUMERIC(10,2) GENERATED ALWAYS AS (price * qty) STORED,
    cost            NUMERIC(10,2),
    tax             TEXT,

    -- Customer identity
    user_id         TEXT NOT NULL DEFAULT 'Unknown_Guest',
    card_brand      TEXT,
    pan_suffix      TEXT,

    -- Time dimensions (stored as timezone-naive TIMESTAMP)
    timestamp       TIMESTAMP NOT NULL,
    txn_date        DATE     GENERATED ALWAYS AS (timestamp::DATE)                        STORED,
    txn_hour        SMALLINT GENERATED ALWAYS AS (EXTRACT(HOUR   FROM timestamp)::SMALLINT) STORED,
    txn_dow         SMALLINT GENERATED ALWAYS AS (EXTRACT(ISODOW FROM timestamp)::SMALLINT) STORED,
    -- txn_dow: 1=Monday … 7=Sunday (ISO day of week)

    -- Ingestion audit
    uploaded_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    upload_batch_id UUID,

    -- Idempotency: same line item in same transaction is unique (idempotent re-uploads will not error)
    UNIQUE (transaction_id, item_name)
);

-- Analytics indexes (speed up Next.js frontend chart queries)
CREATE INDEX IF NOT EXISTS idx_sales_txn_date       ON sales(txn_date);
CREATE INDEX IF NOT EXISTS idx_sales_hour_dow       ON sales(txn_hour, txn_dow);
CREATE INDEX IF NOT EXISTS idx_sales_user_id        ON sales(user_id);
CREATE INDEX IF NOT EXISTS idx_sales_item_name      ON sales(item_name);
CREATE INDEX IF NOT EXISTS idx_sales_dish_type      ON sales(dish_type);
CREATE INDEX IF NOT EXISTS idx_sales_timestamp      ON sales(timestamp);
CREATE INDEX IF NOT EXISTS idx_sales_transaction_id ON sales(transaction_id);
CREATE INDEX IF NOT EXISTS idx_sales_user_date      ON sales(user_id, txn_date);

-- Audit table for upload batches (optional — tracks how many records each API call inserted)
CREATE TABLE IF NOT EXISTS upload_batches (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    uploaded_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    records_inserted INT NOT NULL,
    file_name       TEXT
);
