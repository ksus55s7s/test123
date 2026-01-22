-- PostgreSQL Database Schema for Screenipy
-- Multi-market stock screening with caching
-- ==========================================
-- PostgreSQL-Datenbankschema für Screenipy
-- Multi-Markt-Aktien-Screening mit Caching

-- Create database (run as superuser)
-- Datenbank erstellen (als Superuser ausführen)
-- CREATE DATABASE screenipy;
-- CREATE USER screenipy_user WITH PASSWORD 'your_password';
-- GRANT ALL PRIVILEGES ON DATABASE screenipy TO screenipy_user;

-- Connect to database
-- Mit Datenbank verbinden
-- \c screenipy

-- Enable required extensions
-- Erforderliche Erweiterungen aktivieren
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";

-- ==================== Stock OHLCV Data ====================
-- Aktien-OHLCV-Daten

CREATE TABLE IF NOT EXISTS stocks_ohlcv (
    id BIGSERIAL PRIMARY KEY,
    symbol VARCHAR(20) NOT NULL,
    date DATE NOT NULL,
    open NUMERIC(12, 4),
    high NUMERIC(12, 4),
    low NUMERIC(12, 4),
    close NUMERIC(12, 4),
    volume BIGINT,
    market VARCHAR(20) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(symbol, date, market)
);

-- Indexes for performance / Indizes für Performance
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_ohlcv_symbol_date 
    ON stocks_ohlcv(symbol, date DESC);
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_ohlcv_market_symbols 
    ON stocks_ohlcv(market, symbol);
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_ohlcv_date 
    ON stocks_ohlcv(date DESC);

-- ==================== Technical Indicators ====================
-- Technische Indikatoren

CREATE TABLE IF NOT EXISTS stock_indicators (
    id BIGSERIAL PRIMARY KEY,
    symbol VARCHAR(20) NOT NULL,
    date DATE NOT NULL,
    sma20 NUMERIC(12, 4),
    sma50 NUMERIC(12, 4),
    sma200 NUMERIC(12, 4),
    ema20 NUMERIC(12, 4),
    ema50 NUMERIC(12, 4),
    ema200 NUMERIC(12, 4),
    rsi14 NUMERIC(6, 2),
    macd NUMERIC(12, 4),
    macd_signal NUMERIC(12, 4),
    macd_histogram NUMERIC(12, 4),
    bb_upper NUMERIC(12, 4),
    bb_middle NUMERIC(12, 4),
    bb_lower NUMERIC(12, 4),
    atr NUMERIC(12, 4),
    adx NUMERIC(6, 2),
    trend VARCHAR(20),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(symbol, date)
);

CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_indicators_symbol_date 
    ON stock_indicators(symbol, date DESC);
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_indicators_trend 
    ON stock_indicators(trend);

-- ==================== Pattern Recognition ====================
-- Mustererkennung

CREATE TABLE IF NOT EXISTS stock_patterns (
    id BIGSERIAL PRIMARY KEY,
    symbol VARCHAR(20) NOT NULL,
    date DATE NOT NULL,
    pattern_type VARCHAR(50) NOT NULL,
    pattern_name VARCHAR(100) NOT NULL,
    confidence NUMERIC(5, 2),
    description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_patterns_symbol_date 
    ON stock_patterns(symbol, date DESC);
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_patterns_type 
    ON stock_patterns(pattern_type);

-- ==================== Screening Results ====================
-- Screening-Ergebnisse

CREATE TABLE IF NOT EXISTS screening_results (
    id BIGSERIAL PRIMARY KEY,
    symbol VARCHAR(20) NOT NULL,
    market VARCHAR(20) NOT NULL,
    timestamp TIMESTAMP NOT NULL,
    consolidating BOOLEAN,
    breakout BOOLEAN,
    ma_signal VARCHAR(20),
    volume_ratio NUMERIC(6, 2),
    ltp NUMERIC(12, 4),
    rsi NUMERIC(6, 2),
    trend VARCHAR(20),
    pattern VARCHAR(100),
    score NUMERIC(5, 2),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_screening_timestamp 
    ON screening_results(timestamp DESC);
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_screening_symbol_market 
    ON screening_results(symbol, market);
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_screening_breakout 
    ON screening_results(breakout) WHERE breakout = true;

-- ==================== Stock Metadata ====================
-- Aktien-Metadaten

CREATE TABLE IF NOT EXISTS stock_metadata (
    symbol VARCHAR(20) PRIMARY KEY,
    name VARCHAR(200),
    sector VARCHAR(100),
    industry VARCHAR(100),
    market_cap BIGINT,
    market VARCHAR(20) NOT NULL,
    ticker_suffix VARCHAR(10),
    exchange VARCHAR(50),
    currency VARCHAR(10),
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_metadata_market 
    ON stock_metadata(market);
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_metadata_sector 
    ON stock_metadata(sector);

-- ==================== Market Information ====================
-- Marktinformationen

CREATE TABLE IF NOT EXISTS market_info (
    market_name VARCHAR(50) PRIMARY KEY,
    timezone VARCHAR(50) NOT NULL,
    market_open TIME NOT NULL,
    market_close TIME NOT NULL,
    trading_days TEXT,
    currency VARCHAR(10),
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Insert default market data / Standard-Marktdaten einfügen
INSERT INTO market_info (market_name, timezone, market_open, market_close, currency) VALUES
    ('german', 'Europe/Berlin', '09:00', '17:30', 'EUR'),
    ('us', 'America/New_York', '09:30', '16:00', 'USD'),
    ('canadian', 'America/Toronto', '09:30', '16:00', 'CAD')
ON CONFLICT (market_name) DO NOTHING;

-- ==================== Cache Statistics ====================
-- Cache-Statistiken

CREATE TABLE IF NOT EXISTS cache_stats (
    id BIGSERIAL PRIMARY KEY,
    date DATE NOT NULL,
    cache_hits BIGINT DEFAULT 0,
    cache_misses BIGINT DEFAULT 0,
    api_calls BIGINT DEFAULT 0,
    avg_response_time_ms NUMERIC(8, 2),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_cache_stats_date 
    ON cache_stats(date DESC);

-- ==================== Functions and Triggers ====================
-- Funktionen und Trigger

-- Auto-update updated_at column / Automatisches Update der updated_at-Spalte
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Apply trigger to tables / Trigger auf Tabellen anwenden
CREATE TRIGGER update_stocks_ohlcv_updated_at 
    BEFORE UPDATE ON stocks_ohlcv
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_stock_indicators_updated_at 
    BEFORE UPDATE ON stock_indicators
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_stock_metadata_updated_at 
    BEFORE UPDATE ON stock_metadata
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- ==================== Partitioning (Optional for large datasets) ====================
-- Partitionierung (Optional für große Datensätze)

-- Uncomment to enable partitioning by date
-- Kommentiere aus um Partitionierung nach Datum zu aktivieren

-- ALTER TABLE stocks_ohlcv RENAME TO stocks_ohlcv_old;
-- CREATE TABLE stocks_ohlcv (LIKE stocks_ohlcv_old INCLUDING ALL) PARTITION BY RANGE (date);
-- CREATE TABLE stocks_ohlcv_2024 PARTITION OF stocks_ohlcv FOR VALUES FROM ('2024-01-01') TO ('2025-01-01');
-- CREATE TABLE stocks_ohlcv_2025 PARTITION OF stocks_ohlcv FOR VALUES FROM ('2025-01-01') TO ('2026-01-01');
-- CREATE TABLE stocks_ohlcv_2026 PARTITION OF stocks_ohlcv FOR VALUES FROM ('2026-01-01') TO ('2027-01-01');

-- ==================== Grants ====================
-- Berechtigungen

GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO screenipy_user;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO screenipy_user;

-- ==================== Maintenance ====================
-- Wartung

-- Vacuum and analyze / Vacuum und Analyze
-- Run regularly for optimal performance / Regelmäßig ausführen für optimale Performance
-- VACUUM ANALYZE stocks_ohlcv;
-- VACUUM ANALYZE stock_indicators;
-- VACUUM ANALYZE screening_results;
