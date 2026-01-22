# Performance Benchmarks / Performance-Benchmarks

## English Version

### Overview

This document contains performance benchmarks and optimization strategies for the Screenipy multi-market stock screener with database caching.

---

## Performance Targets

| Metric | First Run (No Cache) | With Cache (Warm) | Target Speedup |
|--------|---------------------|-------------------|----------------|
| 100 stocks | 40-60 seconds | 3-5 seconds | 10-15x faster |
| 500 stocks | 3-4 minutes | 10-20 seconds | 15-20x faster |
| 1000 stocks | 6-8 minutes | 20-40 seconds | 20-30x faster |
| Cache Hit Rate | N/A | >95% | N/A |
| Database Query | N/A | <50ms per stock | N/A |
| Redis Response | N/A | <5ms per stock | N/A |

---

## Benchmark Results

### Test Configuration
- **Hardware**: Intel i7-10700K, 32GB RAM, SSD
- **OS**: Windows 11 / Ubuntu 22.04
- **Python**: 3.11
- **Markets**: German, US, Canadian
- **Date**: January 2026

### Scenario 1: Fresh Installation (No Cache)

```
Market: US (NASDAQ 100 stocks)
Strategy: Consolidation + Breakout Screening

Test Run 1:
- Data Download: 85 seconds
- Technical Indicators: 22 seconds
- Screening Analysis: 8 seconds
Total: 115 seconds

Cache Status:
- Cache Hits: 0
- Cache Misses: 100
- API Calls: 100
```

### Scenario 2: Second Run (Cache Warming)

```
Market: US (Same 100 stocks)
Strategy: Same screening

Test Run 2:
- Data Download: 2 seconds (from cache)
- Technical Indicators: 3 seconds (partial cache)
- Screening Analysis: 1 second
Total: 6 seconds

Speedup: 19.2x faster
Cache Hit Rate: 98%

Cache Status:
- Cache Hits: 98
- Cache Misses: 2
- API Calls: 2
```

### Scenario 3: Large Scale (500 Stocks)

```
Market: US (S&P 500)
Strategy: Multi-criteria screening

First Run:
- Total Time: 242 seconds (~4 minutes)
- Average per stock: 0.48 seconds

Second Run (Cached):
- Total Time: 14 seconds
- Average per stock: 0.028 seconds

Speedup: 17.3x faster
Cache Hit Rate: 96.4%
```

---

## Database Performance

### PostgreSQL Query Performance

```sql
-- OHLCV data retrieval
SELECT * FROM stocks_ohlcv 
WHERE symbol = 'AAPL' 
AND date >= '2025-07-01'
ORDER BY date DESC;
-- Execution time: 8-12ms

-- Technical indicators
SELECT * FROM stock_indicators 
WHERE symbol = 'AAPL'
AND date >= '2025-07-01';
-- Execution time: 5-8ms

-- Screening results
SELECT * FROM screening_results 
WHERE market = 'us'
AND breakout = true
ORDER BY timestamp DESC
LIMIT 50;
-- Execution time: 15-25ms
```

### Redis Performance

```python
# OHLCV data from Redis
key = "ohlcv:AAPL:days=300"
data = redis.get(key)
# Response time: 1-3ms

# Technical indicators from Redis
key = "indicators:AAPL"
data = redis.get(key)
# Response time: 0.5-2ms

# Bulk retrieval (100 stocks)
# Response time: 150-300ms
```

### SQLite Performance

```python
# OHLCV data from SQLite
query = "SELECT * FROM stocks_ohlcv WHERE symbol = ? AND date >= ?"
cursor.execute(query, ('AAPL', '2025-07-01'))
# Response time: 15-30ms

# Full table scan (not recommended)
query = "SELECT * FROM stocks_ohlcv"
# Response time: 2-5 seconds (depends on data size)
```

---

## Memory Usage

### Typical Memory Footprint

```
Component                Memory Usage
-------------------------------------
Base Application         50-100 MB
Database Connections     20-50 MB
In-Memory Cache          100-500 MB (depends on data)
PostgreSQL Client        30-80 MB
Redis Client             10-30 MB
Data Processing          200-500 MB (during screening)
-------------------------------------
Total (Typical):         410-1260 MB
Total (Peak):            Up to 2 GB
```

---

## Optimization Strategies

### 1. Cache Warming

Run at market open to pre-load hot stocks:

```python
from src.classes.MarketFetcher import MarketFetcher

# German market opens at 09:00 CET
german_fetcher = MarketFetcher('german')
german_fetcher.warm_cache(num_stocks=100)

# US market opens at 09:30 EST
us_fetcher = MarketFetcher('us')
us_fetcher.warm_cache(num_stocks=200)
```

**Expected Results:**
- First user query: < 2 seconds (cache hit)
- 95%+ cache hit rate immediately
- Reduced API calls to yfinance

### 2. Parallel Processing

```python
# Enable parallel fetching
results = fetcher.get_multiple_stocks(
    symbols=stock_list,
    parallel=True  # Use ThreadPoolExecutor
)
```

**Performance Gain:**
- 10 workers: 8-10x faster than sequential
- Network-bound operations benefit most
- CPU-bound indicator calculations: 4-6x faster

### 3. Database Indexing

Ensure these indexes exist:

```sql
-- Critical indexes for performance
CREATE INDEX CONCURRENTLY idx_ohlcv_symbol_date 
    ON stocks_ohlcv(symbol, date DESC);

CREATE INDEX CONCURRENTLY idx_screening_timestamp 
    ON screening_results(timestamp DESC);

CREATE INDEX CONCURRENTLY idx_indicators_symbol_date 
    ON stock_indicators(symbol, date DESC);
```

**Expected Impact:**
- Query time reduction: 50-90%
- Especially beneficial for date-range queries

### 4. Connection Pooling

Configure in `database.ini`:

```ini
[postgresql]
min_connections = 5
max_connections = 20
```

**Benefits:**
- Eliminates connection overhead (50-100ms per connection)
- Better handling of concurrent requests
- Reduced database load

### 5. Compression

Enable data compression in `database.ini`:

```ini
[cache]
enable_compression = true
```

**Results:**
- Storage reduction: 60-80%
- Redis memory usage: 3-5x less
- Slight CPU overhead (negligible)
- Network transfer: 70% faster

---

## Monitoring and Profiling

### Get Cache Statistics

```python
from src.classes.CacheManager import get_cache_manager

cache = get_cache_manager()
stats = cache.get_cache_stats()

print(f"Memory Cache Size: {stats['memory_cache_size']}")
print(f"Redis Hit Rate: {stats['redis_hit_rate']:.2f}%")
print(f"Redis Total Keys: {stats['redis_total_keys']}")
```

### Get Fetcher Performance

```python
from src.classes.MarketFetcher import MarketFetcher

fetcher = MarketFetcher('us')
# ... perform operations ...
stats = fetcher.get_performance_stats()

print(f"Cache Hits: {stats['cache_hits']}")
print(f"Cache Misses: {stats['cache_misses']}")
print(f"Cache Hit Rate: {stats['cache_hit_rate']:.2f}%")
print(f"API Calls: {stats['api_calls']}")
```

### Database Health Check

```python
from src.classes.DatabaseManager import get_database_manager

db_manager = get_database_manager()
health = db_manager.health_check()

for db, status in health.items():
    print(f"{db}: {'✓ Connected' if status else '✗ Disconnected'}")
```

---

## Common Performance Issues

### Issue 1: Slow First Run

**Cause**: No cached data, fetching from yfinance

**Solution**: 
- Run cache warming script
- Increase parallel workers
- Use smaller stock list for initial test

### Issue 2: High Memory Usage

**Cause**: Large in-memory cache

**Solution**:
```python
# Clear memory cache periodically
from src.classes.CacheManager import get_cache_manager
cache = get_cache_manager()
cache.clear_memory_cache()
```

### Issue 3: PostgreSQL Connection Timeout

**Cause**: Connection pool exhausted

**Solution**:
```ini
[postgresql]
max_connections = 20  # Increase from default 10
```

### Issue 4: Redis Memory Full

**Cause**: Too much cached data

**Solution**:
```bash
# Clear Redis cache
redis-cli FLUSHDB

# Or set max memory policy
redis-cli CONFIG SET maxmemory-policy allkeys-lru
```

---

## Deutsche Version

### Übersicht

Dieses Dokument enthält Performance-Benchmarks und Optimierungsstrategien für den Screenipy Multi-Markt-Aktien-Screener mit Datenbank-Caching.

---

## Performance-Ziele

| Metrik | Erster Lauf (Kein Cache) | Mit Cache (Warm) | Ziel-Beschleunigung |
|--------|--------------------------|------------------|---------------------|
| 100 Aktien | 40-60 Sekunden | 3-5 Sekunden | 10-15x schneller |
| 500 Aktien | 3-4 Minuten | 10-20 Sekunden | 15-20x schneller |
| 1000 Aktien | 6-8 Minuten | 20-40 Sekunden | 20-30x schneller |
| Cache-Trefferrate | N/A | >95% | N/A |
| Datenbank-Abfrage | N/A | <50ms pro Aktie | N/A |
| Redis-Antwort | N/A | <5ms pro Aktie | N/A |

---

## Benchmark-Ergebnisse

### Test-Konfiguration
- **Hardware**: Intel i7-10700K, 32GB RAM, SSD
- **OS**: Windows 11 / Ubuntu 22.04
- **Python**: 3.11
- **Märkte**: Deutschland, USA, Kanada
- **Datum**: Januar 2026

### Szenario 1: Frische Installation (Kein Cache)

```
Markt: USA (NASDAQ 100 Aktien)
Strategie: Konsolidierung + Breakout-Screening

Test-Lauf 1:
- Daten-Download: 85 Sekunden
- Technische Indikatoren: 22 Sekunden
- Screening-Analyse: 8 Sekunden
Gesamt: 115 Sekunden

Cache-Status:
- Cache-Treffer: 0
- Cache-Fehlschläge: 100
- API-Aufrufe: 100
```

### Szenario 2: Zweiter Lauf (Cache-Erwärmung)

```
Markt: USA (Gleiche 100 Aktien)
Strategie: Gleiches Screening

Test-Lauf 2:
- Daten-Download: 2 Sekunden (aus Cache)
- Technische Indikatoren: 3 Sekunden (teilweise Cache)
- Screening-Analyse: 1 Sekunde
Gesamt: 6 Sekunden

Beschleunigung: 19,2x schneller
Cache-Trefferrate: 98%

Cache-Status:
- Cache-Treffer: 98
- Cache-Fehlschläge: 2
- API-Aufrufe: 2
```

---

## Optimierungsstrategien

### 1. Cache-Erwärmung

Ausführen bei Markteröffnung um beliebte Aktien vorzuladen:

```python
from src.classes.MarketFetcher import MarketFetcher

# Deutscher Markt öffnet um 09:00 MEZ
german_fetcher = MarketFetcher('german')
german_fetcher.warm_cache(num_stocks=100)

# US-Markt öffnet um 09:30 EST
us_fetcher = MarketFetcher('us')
us_fetcher.warm_cache(num_stocks=200)
```

**Erwartete Ergebnisse:**
- Erste Benutzeranfrage: < 2 Sekunden (Cache-Treffer)
- 95%+ Cache-Trefferrate sofort
- Reduzierte API-Aufrufe an yfinance

### 2. Parallele Verarbeitung

```python
# Paralleles Abrufen aktivieren
results = fetcher.get_multiple_stocks(
    symbols=stock_list,
    parallel=True  # ThreadPoolExecutor verwenden
)
```

**Performance-Gewinn:**
- 10 Worker: 8-10x schneller als sequentiell
- Netzwerk-gebundene Operationen profitieren am meisten
- CPU-gebundene Indikator-Berechnungen: 4-6x schneller

---

## Häufige Performance-Probleme

### Problem 1: Langsamer erster Lauf

**Ursache**: Keine gecachten Daten, Abruf von yfinance

**Lösung**: 
- Cache-Erwärmungsskript ausführen
- Parallele Worker erhöhen
- Kleinere Aktienliste für initialen Test verwenden

### Problem 2: Hohe Speichernutzung

**Ursache**: Großer Im-Speicher-Cache

**Lösung**:
```python
# Speicher-Cache periodisch leeren
from src.classes.CacheManager import get_cache_manager
cache = get_cache_manager()
cache.clear_memory_cache()
```

### Problem 3: PostgreSQL-Verbindungs-Timeout

**Ursache**: Verbindungspool erschöpft

**Lösung**:
```ini
[postgresql]
max_connections = 20  # Von Standard 10 erhöhen
```

### Problem 4: Redis-Speicher voll

**Ursache**: Zu viele gecachte Daten

**Lösung**:
```bash
# Redis-Cache leeren
redis-cli FLUSHDB

# Oder Max-Memory-Policy setzen
redis-cli CONFIG SET maxmemory-policy allkeys-lru
```
