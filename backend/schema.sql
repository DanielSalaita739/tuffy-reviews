PRAGMA foreign_keys = ON;


CREATE TABLE IF NOT EXISTS products (
    product_id TEXT PRIMARY KEY,
    product_name TEXT NOT NULL,
    brand TEXT,
    retailer TEXT,
    product_url TEXT,
    image_path TEXT,
    price REAL CHECK (price >= 0),
    currency TEXT,
    rating REAL CHECK (rating BETWEEN 0 AND 5),
    is_demo INTEGER NOT NULL DEFAULT 1
        CHECK (is_demo IN (0, 1))
);

CREATE TABLE IF NOT EXISTS price_records (
    id TEXT PRIMARY KEY,

    product_id TEXT NOT NULL
        REFERENCES products(product_id)
        ON DELETE CASCADE,

    retailer_id TEXT NOT NULL,

    price REAL NOT NULL
        CHECK (price >= 0),

    currency TEXT NOT NULL,

    captured_at TEXT NOT NULL
);


CREATE TABLE IF NOT EXISTS reviews (
    review_id TEXT PRIMARY KEY,

    product_id TEXT NOT NULL
        REFERENCES products(product_id)
        ON DELETE CASCADE,

    reviewer_name TEXT,

    rating REAL
        CHECK (rating BETWEEN 0 AND 5),

    review_title TEXT,
    is_excerpt INTEGER NOT NULL DEFAULT 0 CHECK (is_excerpt IN (0, 1)),

    review_text TEXT NOT NULL
        CHECK (length(trim(review_text)) > 0),

    review_date TEXT,

    verified_purchase INTEGER
        CHECK (
            verified_purchase IS NULL
            OR verified_purchase IN (0, 1)
        ),

    source_retailer TEXT,

    source_url TEXT,

    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);


CREATE INDEX IF NOT EXISTS idx_reviews_product_id
ON reviews(product_id);


CREATE TABLE IF NOT EXISTS analyses (
    product_id TEXT PRIMARY KEY
        REFERENCES products(product_id)
        ON DELETE CASCADE,

    trust_score INTEGER NOT NULL
        CHECK (trust_score BETWEEN 0 AND 100),

    suspicious_review_percentage INTEGER NOT NULL
        CHECK (
            suspicious_review_percentage
            BETWEEN 0 AND 100
        ),

    total_reviews INTEGER NOT NULL
        CHECK (total_reviews >= 0),

    confidence TEXT NOT NULL
        CHECK (
            confidence IN ('low', 'medium', 'high')
        ),

    sentiment TEXT CHECK (sentiment IN ('positive', 'negative', 'neutral', 'mixed')),

    summary TEXT NOT NULL,

    pros_json TEXT NOT NULL,

    cons_json TEXT NOT NULL
);