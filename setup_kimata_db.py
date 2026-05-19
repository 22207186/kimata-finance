import sqlite3

connection = sqlite3.connect("finance.db")
db = connection.cursor()

# Remove old trading-related tables if they exist
db.execute("DROP TABLE IF EXISTS transactions")
db.execute("DROP TABLE IF EXISTS holdings")
db.execute("DROP TABLE IF EXISTS assets")
db.execute("DROP TABLE IF EXISTS financials")

# Create assets table
db.execute("""
CREATE TABLE assets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    symbol TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    asset_type TEXT NOT NULL,
    sector TEXT,
    current_price NUMERIC NOT NULL,
    dividend_per_share NUMERIC DEFAULT 0,
    last_updated TEXT
)
""")

# Create financial indicators table
db.execute("""
CREATE TABLE financials (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    symbol TEXT NOT NULL,
    year INTEGER NOT NULL,
    eps NUMERIC,
    book_value_per_share NUMERIC,
    roe NUMERIC,
    profit_margin NUMERIC,
    revenue_growth NUMERIC,
    debt_ratio NUMERIC,
    pe_ratio NUMERIC,
    pb_ratio NUMERIC,
    dividend_yield NUMERIC,
    FOREIGN KEY(symbol) REFERENCES assets(symbol)
)
""")

# Create user holdings table
db.execute("""
CREATE TABLE holdings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    symbol TEXT NOT NULL,
    shares NUMERIC NOT NULL,
    average_buy_price NUMERIC NOT NULL,
    added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(user_id) REFERENCES users(id),
    FOREIGN KEY(symbol) REFERENCES assets(symbol)
)
""")

# Insert sample Tanzanian market assets
assets = [
    ("CRDB", "CRDB Bank Plc", "Stock", "Banking", 2750, 50, "2026-05-19"),
    ("NMB", "NMB Bank Plc", "Stock", "Banking", 5500, 300, "2026-05-19"),
    ("DSE", "Dar es Salaam Stock Exchange Plc", "Stock", "Financial Services", 1900, 100, "2026-05-19"),
    ("TBL", "Tanzania Breweries Limited", "Stock", "Consumer Goods", 11000, 400, "2026-05-19"),
    ("TPCC", "Tanzania Portland Cement Company", "Stock", "Industrial", 4200, 150, "2026-05-19"),
    ("VODA", "Vodacom Tanzania Plc", "Stock", "Telecommunications", 800, 30, "2026-05-19"),
]

db.executemany("""
INSERT INTO assets (symbol, name, asset_type, sector, current_price, dividend_per_share, last_updated)
VALUES (?, ?, ?, ?, ?, ?, ?)
""", assets)

# Insert sample financial indicators
financials = [
    ("CRDB", 2025, 400, 1800, 22, 28, 12, 78, 6.9, 1.5, 1.8),
    ("NMB", 2025, 700, 2500, 24, 30, 15, 76, 7.9, 2.2, 5.5),
    ("DSE", 2025, 180, 1200, 15, 35, 8, 20, 10.6, 1.6, 5.3),
    ("TBL", 2025, 900, 5000, 18, 22, 6, 45, 12.2, 2.2, 3.6),
    ("TPCC", 2025, 350, 3000, 14, 18, 5, 40, 12.0, 1.4, 3.6),
    ("VODA", 2025, 60, 500, 12, 15, 7, 55, 13.3, 1.6, 3.8),
]

db.executemany("""
INSERT INTO financials (
    symbol, year, eps, book_value_per_share, roe, profit_margin,
    revenue_growth, debt_ratio, pe_ratio, pb_ratio, dividend_yield
)
VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
""", financials)

connection.commit()
connection.close()

print("Kimata Finance database setup completed successfully.")