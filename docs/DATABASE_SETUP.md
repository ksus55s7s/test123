# Database Setup Guide / Datenbank-Setup-Anleitung

## English Version

### Overview
This guide covers the setup of the multi-tier database system for Screenipy, including PostgreSQL, Redis, and SQLite fallback.

### Prerequisites
- Python 3.8+
- PostgreSQL 12+ (optional but recommended)
- Redis 6+ (optional but recommended)
- SQLite 3 (included with Python)

---

## PostgreSQL Setup

### 1. Installation

#### Windows:
```powershell
# Download from https://www.postgresql.org/download/windows/
# Or use Chocolatey:
choco install postgresql

# Start PostgreSQL service
net start postgresql-x64-14
```

#### Linux (Ubuntu/Debian):
```bash
sudo apt update
sudo apt install postgresql postgresql-contrib
sudo systemctl start postgresql
sudo systemctl enable postgresql
```

#### macOS:
```bash
brew install postgresql@14
brew services start postgresql@14
```

### 2. Database Creation

```bash
# Connect as postgres user
psql -U postgres

# In PostgreSQL prompt:
CREATE DATABASE screenipy;
CREATE USER screenipy_user WITH PASSWORD 'your_secure_password';
GRANT ALL PRIVILEGES ON DATABASE screenipy TO screenipy_user;
\q
```

### 3. Run Schema Creation

```bash
# Navigate to project directory
cd Screeni-py-main

# Run schema script
psql -U screenipy_user -d screenipy -f sql/schema_postgresql.sql
```

### 4. Configure Connection

Edit `src/config/database.ini`:

```ini
[postgresql]
host = localhost
port = 5432
database = screenipy
user = screenipy_user
password = your_secure_password
min_connections = 2
max_connections = 10
```

---

## Redis Setup

### 1. Installation

#### Windows:
```powershell
# Download from https://github.com/microsoftarchive/redis/releases
# Or use WSL2 with Ubuntu

# Start Redis
redis-server
```

#### Linux:
```bash
sudo apt update
sudo apt install redis-server
sudo systemctl start redis
sudo systemctl enable redis
```

#### macOS:
```bash
brew install redis
brew services start redis
```

### 2. Test Connection

```bash
redis-cli ping
# Should return: PONG
```

### 3. Configure Connection

Edit `src/config/database.ini`:

```ini
[redis]
host = localhost
port = 6379
db = 0
password = 
socket_timeout = 5
```

### 4. Optional: Secure Redis

```bash
# Edit Redis config
sudo nano /etc/redis/redis.conf

# Add password:
requirepass your_redis_password

# Restart Redis
sudo systemctl restart redis
```

---

## SQLite Setup

SQLite requires no installation and is used as automatic fallback.

Configuration in `src/config/database.ini`:

```ini
[sqlite]
database = screenipy_cache.db
timeout = 30
```

Database will be created automatically in `data/` directory.

---

## Performance Tuning

### PostgreSQL Optimization

Edit `postgresql.conf`:

```conf
# Memory settings
shared_buffers = 256MB
effective_cache_size = 1GB
work_mem = 16MB
maintenance_work_mem = 128MB

# Parallelism
max_worker_processes = 4
max_parallel_workers_per_gather = 2
max_parallel_workers = 4

# Autovacuum
autovacuum = on
autovacuum_vacuum_scale_factor = 0.1
autovacuum_analyze_scale_factor = 0.05
```

### Redis Optimization

Edit `redis.conf`:

```conf
# Memory
maxmemory 512mb
maxmemory-policy allkeys-lru

# Persistence (optional)
save 900 1
save 300 10
save 60 10000

# Performance
tcp-backlog 511
timeout 0
tcp-keepalive 300
```

---

## Migration

Run the migration script to set up everything:

```bash
python scripts/migrate_to_multi_market.py --markets us german canadian
```

This will:
1. Check prerequisites
2. Backup existing data
3. Initialize databases
4. Populate stock lists
5. Test data fetching
6. Finalize setup

---

## Verification

### Check Database Connections

```python
from src.classes.DatabaseManager import get_database_manager

db_manager = get_database_manager()
health = db_manager.health_check()
print(health)
# Expected: {'postgresql': True, 'redis': True, 'sqlite': True}
```

### Test Data Fetching

```python
from src.classes.MarketFetcher import MarketFetcher

fetcher = MarketFetcher('us')
data = fetcher.get_stock_data('AAPL', period='5d')
print(f"Fetched {len(data)} rows for AAPL")
```

### Check Cache Performance

```python
from src.classes.CacheManager import get_cache_manager

cache = get_cache_manager()
stats = cache.get_cache_stats()
print(stats)
```

---

## Troubleshooting

### PostgreSQL Connection Issues

```bash
# Check if PostgreSQL is running
sudo systemctl status postgresql

# Check port
sudo netstat -tlnp | grep 5432

# Check logs
sudo tail -f /var/log/postgresql/postgresql-14-main.log
```

### Redis Connection Issues

```bash
# Check if Redis is running
redis-cli ping

# Check logs
sudo tail -f /var/log/redis/redis-server.log
```

### Permission Issues

```sql
-- Grant all privileges
GRANT ALL PRIVILEGES ON DATABASE screenipy TO screenipy_user;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO screenipy_user;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO screenipy_user;
```

---

## Maintenance

### Regular Tasks

```bash
# Weekly: Vacuum and analyze PostgreSQL
psql -U screenipy_user -d screenipy -c "VACUUM ANALYZE;"

# Weekly: Check database size
psql -U screenipy_user -d screenipy -c "SELECT pg_size_pretty(pg_database_size('screenipy'));"

# Monthly: Full vacuum
psql -U screenipy_user -d screenipy -c "VACUUM FULL;"

# Daily: Clear Redis cache if needed
redis-cli FLUSHDB
```

---

## Deutsche Version

### Übersicht
Diese Anleitung behandelt die Einrichtung des mehrstufigen Datenbanksystems für Screenipy, einschließlich PostgreSQL, Redis und SQLite-Fallback.

### Voraussetzungen
- Python 3.8+
- PostgreSQL 12+ (optional aber empfohlen)
- Redis 6+ (optional aber empfohlen)
- SQLite 3 (in Python enthalten)

---

## PostgreSQL-Einrichtung

### 1. Installation

#### Windows:
```powershell
# Von https://www.postgresql.org/download/windows/ herunterladen
# Oder Chocolatey verwenden:
choco install postgresql

# PostgreSQL-Service starten
net start postgresql-x64-14
```

#### Linux (Ubuntu/Debian):
```bash
sudo apt update
sudo apt install postgresql postgresql-contrib
sudo systemctl start postgresql
sudo systemctl enable postgresql
```

### 2. Datenbank-Erstellung

```bash
# Als postgres-Benutzer verbinden
psql -U postgres

# In PostgreSQL-Prompt:
CREATE DATABASE screenipy;
CREATE USER screenipy_user WITH PASSWORD 'ihr_sicheres_passwort';
GRANT ALL PRIVILEGES ON DATABASE screenipy TO screenipy_user;
\q
```

### 3. Schema ausführen

```bash
# Zum Projektverzeichnis navigieren
cd Screeni-py-main

# Schema-Skript ausführen
psql -U screenipy_user -d screenipy -f sql/schema_postgresql.sql
```

### 4. Verbindung konfigurieren

Bearbeite `src/config/database.ini`:

```ini
[postgresql]
host = localhost
port = 5432
database = screenipy
user = screenipy_user
password = ihr_sicheres_passwort
min_connections = 2
max_connections = 10
```

---

## Redis-Einrichtung

### 1. Installation

#### Windows:
```powershell
# Von https://github.com/microsoftarchive/redis/releases herunterladen
# Oder WSL2 mit Ubuntu verwenden

# Redis starten
redis-server
```

#### Linux:
```bash
sudo apt update
sudo apt install redis-server
sudo systemctl start redis
sudo systemctl enable redis
```

### 2. Verbindung testen

```bash
redis-cli ping
# Sollte zurückgeben: PONG
```

### 3. Verbindung konfigurieren

Bearbeite `src/config/database.ini`:

```ini
[redis]
host = localhost
port = 6379
db = 0
password = 
socket_timeout = 5
```

---

## SQLite-Einrichtung

SQLite erfordert keine Installation und wird als automatischer Fallback verwendet.

Konfiguration in `src/config/database.ini`:

```ini
[sqlite]
database = screenipy_cache.db
timeout = 30
```

Datenbank wird automatisch im `data/`-Verzeichnis erstellt.

---

## Migration

Führe das Migrations-Skript aus, um alles einzurichten:

```bash
python scripts/migrate_to_multi_market.py --markets us german canadian
```

Dies wird:
1. Voraussetzungen prüfen
2. Vorhandene Daten sichern
3. Datenbanken initialisieren
4. Aktienlisten füllen
5. Datenabruf testen
6. Setup abschließen

---

## Fehlerbehebung

### PostgreSQL-Verbindungsprobleme

```bash
# Prüfen ob PostgreSQL läuft
sudo systemctl status postgresql

# Port prüfen
sudo netstat -tlnp | grep 5432

# Logs prüfen
sudo tail -f /var/log/postgresql/postgresql-14-main.log
```

### Redis-Verbindungsprobleme

```bash
# Prüfen ob Redis läuft
redis-cli ping

# Logs prüfen
sudo tail -f /var/log/redis/redis-server.log
```

---

## Wartung

### Regelmäßige Aufgaben

```bash
# Wöchentlich: PostgreSQL vacuumen und analysieren
psql -U screenipy_user -d screenipy -c "VACUUM ANALYZE;"

# Wöchentlich: Datenbankgröße prüfen
psql -U screenipy_user -d screenipy -c "SELECT pg_size_pretty(pg_database_size('screenipy'));"

# Monatlich: Full Vacuum
psql -U screenipy_user -d screenipy -c "VACUUM FULL;"

# Täglich: Redis-Cache bei Bedarf leeren
redis-cli FLUSHDB
```
