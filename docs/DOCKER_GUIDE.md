# Docker Setup Guide / Docker-Setup-Anleitung

## English Version

### 🐳 Quick Start

The easiest way to run Screenipy with all databases is using Docker:

```bash
# Windows
docker-start.bat

# Linux/macOS
chmod +x docker-start.sh
./docker-start.sh
```

This will automatically:
1. ✓ Check Docker installation
2. ✓ Build all images
3. ✓ Start PostgreSQL database
4. ✓ Start Redis cache
5. ✓ Initialize Screenipy application
6. ✓ Set up management interfaces

---

## What's Included

### Services

1. **PostgreSQL Database**
   - Port: 5432
   - Database: screenipy
   - Username: screenipy_user
   - Password: screenipy_secure_2026

2. **Redis Cache**
   - Port: 6379
   - Max Memory: 512MB
   - Policy: allkeys-lru

3. **Screenipy Application**
   - Automatic database connection
   - Pre-configured for multi-market support
   - Persistent data storage

4. **Adminer (Database Management)**
   - URL: http://localhost:8080
   - Visual database administration

5. **Redis Commander (Cache Management)**
   - URL: http://localhost:8081
   - Visual cache inspection

---

## Manual Setup

### Prerequisites

- Docker Desktop (Windows/Mac) or Docker Engine (Linux)
- Docker Compose
- At least 4GB RAM allocated to Docker
- 10GB free disk space

### Installation Steps

#### 1. Clone/Download Screenipy

```bash
cd Screeni-py-main
```

#### 2. Create Environment File

```bash
# Copy example to .env
cp .env.example .env

# Edit .env if needed (optional)
nano .env
```

#### 3. Build Images

```bash
docker-compose build
```

#### 4. Start Services

```bash
# Start all services in background
docker-compose up -d

# Or start with logs visible
docker-compose up
```

#### 5. Verify Services

```bash
# Check all services are running
docker-compose ps

# Expected output:
# screenipy-postgres    Up (healthy)
# screenipy-redis       Up (healthy)
# screenipy-app         Up
# screenipy-adminer     Up
# screenipy-redis-commander Up
```

---

## Usage

### Run Screening for Different Markets

```bash
# German Market (Deutscher Markt)
docker-compose run screenipy python screenipy.py --market german

# US Market
docker-compose run screenipy python screenipy.py --market us

# Canadian Market
docker-compose run screenipy python screenipy.py --market canadian
```

### Interactive Mode

```bash
# Start interactive session
docker-compose run screenipy bash

# Inside container
python screenipy.py
```

### View Logs

```bash
# All services
docker-compose logs

# Only Screenipy
docker-compose logs screenipy

# Follow logs in real-time
docker-compose logs -f screenipy

# Last 100 lines
docker-compose logs --tail=100 screenipy
```

### Database Operations

```bash
# Connect to PostgreSQL
docker-compose exec postgres psql -U screenipy_user -d screenipy

# Backup database
docker-compose exec postgres pg_dump -U screenipy_user screenipy > backup.sql

# Restore database
cat backup.sql | docker-compose exec -T postgres psql -U screenipy_user screenipy

# Or use Adminer web interface: http://localhost:8080
```

### Redis Operations

```bash
# Connect to Redis CLI
docker-compose exec redis redis-cli

# Check cache stats
docker-compose exec redis redis-cli INFO stats

# Clear all cache
docker-compose exec redis redis-cli FLUSHDB

# Or use Redis Commander: http://localhost:8081
```

---

## Configuration

### Environment Variables

Edit `.env` file to customize:

```env
# Database settings
POSTGRES_PASSWORD=your_secure_password

# Default market (german, us, canadian)
DEFAULT_MARKET=us

# Language (en, de)
LANGUAGE=en

# Cache TTL (hours)
OHLCV_TTL_HOURS=24
INDICATORS_TTL_HOURS=6

# Performance
PARALLEL_WORKERS=10
```

### Docker Compose Override

Create `docker-compose.override.yml` for custom settings:

```yaml
version: '3.8'

services:
  screenipy:
    environment:
      DEFAULT_MARKET: german
      LANGUAGE: de
    volumes:
      - ./custom_config:/opt/program/custom_config
```

---

## Maintenance

### Update Images

```bash
# Pull latest base images
docker-compose pull

# Rebuild Screenipy image
docker-compose build --no-cache screenipy

# Restart services
docker-compose up -d
```

### Clean Up

```bash
# Stop all services
docker-compose down

# Remove volumes (⚠️ deletes all data!)
docker-compose down -v

# Remove images
docker-compose down --rmi all

# Complete cleanup
docker system prune -a
```

### Backup Data

```bash
# Backup PostgreSQL data
docker run --rm \
  -v screeni-py-main_postgres_data:/data \
  -v $(pwd):/backup \
  alpine tar czf /backup/postgres_backup.tar.gz -C /data .

# Backup Redis data
docker run --rm \
  -v screeni-py-main_redis_data:/data \
  -v $(pwd):/backup \
  alpine tar czf /backup/redis_backup.tar.gz -C /data .
```

### Restore Data

```bash
# Restore PostgreSQL
docker run --rm \
  -v screeni-py-main_postgres_data:/data \
  -v $(pwd):/backup \
  alpine tar xzf /backup/postgres_backup.tar.gz -C /data

# Restore Redis
docker run --rm \
  -v screeni-py-main_redis_data:/data \
  -v $(pwd):/backup \
  alpine tar xzf /backup/redis_backup.tar.gz -C /data
```

---

## Troubleshooting

### Services Won't Start

```bash
# Check Docker is running
docker ps

# Check logs for errors
docker-compose logs

# Restart Docker Desktop (Windows/Mac)
# or
sudo systemctl restart docker (Linux)
```

### Database Connection Failed

```bash
# Check PostgreSQL is healthy
docker-compose exec postgres pg_isready

# Restart PostgreSQL
docker-compose restart postgres

# Check PostgreSQL logs
docker-compose logs postgres
```

### Redis Connection Failed

```bash
# Check Redis is responsive
docker-compose exec redis redis-cli ping

# Restart Redis
docker-compose restart redis

# Check Redis logs
docker-compose logs redis
```

### Screenipy Application Errors

```bash
# View full logs
docker-compose logs screenipy

# Restart application
docker-compose restart screenipy

# Rebuild and restart
docker-compose up -d --build screenipy
```

### Port Already in Use

```bash
# Check what's using the port
# Windows
netstat -ano | findstr :5432

# Linux/Mac
lsof -i :5432

# Kill the process or change port in docker-compose.yml
```

### Out of Disk Space

```bash
# Check Docker disk usage
docker system df

# Remove unused images
docker image prune -a

# Remove stopped containers
docker container prune

# Remove unused volumes
docker volume prune
```

---

## Performance Optimization

### Increase Docker Resources

**Docker Desktop:**
1. Open Settings
2. Resources
3. Increase:
   - CPUs: 4+
   - Memory: 8GB+
   - Disk: 20GB+

### PostgreSQL Tuning

Edit `docker-compose.yml`:

```yaml
services:
  postgres:
    command: >
      postgres
      -c shared_buffers=256MB
      -c effective_cache_size=1GB
      -c max_connections=100
```

### Redis Tuning

```yaml
services:
  redis:
    command: >
      redis-server
      --maxmemory 1gb
      --maxmemory-policy allkeys-lru
      --save 60 1000
```

---

## Deutsche Version

### 🐳 Schnellstart

Der einfachste Weg, Screenipy mit allen Datenbanken zu starten:

```bash
# Windows
docker-start.bat

# Linux/macOS
chmod +x docker-start.sh
./docker-start.sh
```

Dies führt automatisch aus:
1. ✓ Docker-Installation prüfen
2. ✓ Alle Images bauen
3. ✓ PostgreSQL-Datenbank starten
4. ✓ Redis-Cache starten
5. ✓ Screenipy-Anwendung initialisieren
6. ✓ Verwaltungsschnittstellen einrichten

---

## Was ist enthalten

### Services

1. **PostgreSQL-Datenbank**
   - Port: 5432
   - Datenbank: screenipy
   - Benutzername: screenipy_user
   - Passwort: screenipy_secure_2026

2. **Redis-Cache**
   - Port: 6379
   - Max. Speicher: 512MB
   - Richtlinie: allkeys-lru

3. **Screenipy-Anwendung**
   - Automatische Datenbankverbindung
   - Vorkonfiguriert für Multi-Markt-Unterstützung
   - Persistente Datenspeicherung

4. **Adminer (Datenbankverwaltung)**
   - URL: http://localhost:8080
   - Visuelle Datenbankverwaltung

5. **Redis Commander (Cache-Verwaltung)**
   - URL: http://localhost:8081
   - Visuelle Cache-Inspektion

---

## Verwendung

### Screening für verschiedene Märkte ausführen

```bash
# Deutscher Markt
docker-compose run screenipy python screenipy.py --market german

# US-Markt
docker-compose run screenipy python screenipy.py --market us

# Kanadischer Markt
docker-compose run screenipy python screenipy.py --market canadian
```

### Interaktiver Modus

```bash
# Interaktive Sitzung starten
docker-compose run screenipy bash

# Im Container
python screenipy.py
```

### Logs anzeigen

```bash
# Alle Services
docker-compose logs

# Nur Screenipy
docker-compose logs screenipy

# Logs in Echtzeit folgen
docker-compose logs -f screenipy

# Letzte 100 Zeilen
docker-compose logs --tail=100 screenipy
```

---

## Fehlerbehebung

### Services starten nicht

```bash
# Prüfen ob Docker läuft
docker ps

# Logs auf Fehler prüfen
docker-compose logs

# Docker Desktop neu starten (Windows/Mac)
# oder
sudo systemctl restart docker (Linux)
```

### Datenbankverbindung fehlgeschlagen

```bash
# PostgreSQL-Gesundheit prüfen
docker-compose exec postgres pg_isready

# PostgreSQL neu starten
docker-compose restart postgres

# PostgreSQL-Logs prüfen
docker-compose logs postgres
```

### Redis-Verbindung fehlgeschlagen

```bash
# Redis-Antwort prüfen
docker-compose exec redis redis-cli ping

# Redis neu starten
docker-compose restart redis

# Redis-Logs prüfen
docker-compose logs redis
```

---

## Performance-Optimierung

### Docker-Ressourcen erhöhen

**Docker Desktop:**
1. Einstellungen öffnen
2. Ressourcen
3. Erhöhen:
   - CPUs: 4+
   - Speicher: 8GB+
   - Festplatte: 20GB+

### PostgreSQL-Tuning

`docker-compose.yml` bearbeiten:

```yaml
services:
  postgres:
    command: >
      postgres
      -c shared_buffers=256MB
      -c effective_cache_size=1GB
      -c max_connections=100
```

### Redis-Tuning

```yaml
services:
  redis:
    command: >
      redis-server
      --maxmemory 1gb
      --maxmemory-policy allkeys-lru
      --save 60 1000
```
