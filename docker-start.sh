#!/bin/bash
# Docker Quick Start Script for Screenipy
# ========================================
# This script builds and starts all containers
# Dieses Skript baut und startet alle Container

set -e

echo "=================================="
echo "Screenipy Docker Quick Start"
echo "Screenipy Docker-Schnellstart"
echo "=================================="
echo ""

# Check if Docker is installed
if ! command -v docker &> /dev/null; then
    echo "❌ Docker is not installed!"
    echo "❌ Docker ist nicht installiert!"
    echo "Please install Docker from: https://www.docker.com/get-started"
    exit 1
fi

# Check if Docker Compose is installed
if ! command -v docker-compose &> /dev/null; then
    echo "❌ Docker Compose is not installed!"
    echo "❌ Docker Compose ist nicht installiert!"
    echo "Please install Docker Compose"
    exit 1
fi

echo "✓ Docker and Docker Compose are installed"
echo "✓ Docker und Docker Compose sind installiert"
echo ""

# Create .env file if not exists
if [ ! -f .env ]; then
    echo "Creating .env file..."
    echo "Erstelle .env-Datei..."
    cp .env.example .env
    echo "✓ .env file created"
    echo "✓ .env-Datei erstellt"
fi

# Create necessary directories
echo ""
echo "Creating directories..."
echo "Erstelle Verzeichnisse..."
mkdir -p data logs data/backup
echo "✓ Directories created"
echo "✓ Verzeichnisse erstellt"

# Stop existing containers
echo ""
echo "Stopping existing containers..."
echo "Stoppe vorhandene Container..."
docker-compose down 2>/dev/null || true

# Build containers
echo ""
echo "Building Docker images..."
echo "Baue Docker-Images..."
docker-compose build --no-cache

# Start containers
echo ""
echo "Starting containers..."
echo "Starte Container..."
docker-compose up -d

# Wait for services to be healthy
echo ""
echo "Waiting for services to be ready..."
echo "Warte auf Bereitschaft der Services..."
sleep 10

# Check service health
echo ""
echo "Checking service health..."
echo "Prüfe Service-Gesundheit..."

if docker-compose ps | grep -q "postgres.*Up"; then
    echo "✓ PostgreSQL is running"
    echo "✓ PostgreSQL läuft"
else
    echo "⚠ PostgreSQL may not be running properly"
    echo "⚠ PostgreSQL läuft möglicherweise nicht korrekt"
fi

if docker-compose ps | grep -q "redis.*Up"; then
    echo "✓ Redis is running"
    echo "✓ Redis läuft"
else
    echo "⚠ Redis may not be running properly"
    echo "⚠ Redis läuft möglicherweise nicht korrekt"
fi

if docker-compose ps | grep -q "screenipy.*Up"; then
    echo "✓ Screenipy is running"
    echo "✓ Screenipy läuft"
else
    echo "⚠ Screenipy may not be running properly"
    echo "⚠ Screenipy läuft möglicherweise nicht korrekt"
fi

# Show access information
echo ""
echo "=================================="
echo "Services are ready! / Services sind bereit!"
echo "=================================="
echo ""
echo "📊 Database Admin (Adminer): http://localhost:8080"
echo "   Server: postgres"
echo "   Username: screenipy_user"
echo "   Password: screenipy_secure_2026"
echo "   Database: screenipy"
echo ""
echo "🔴 Redis Commander: http://localhost:8081"
echo ""
echo "📝 View Screenipy logs / Screenipy-Logs anzeigen:"
echo "   docker-compose logs -f screenipy"
echo ""
echo "🛑 Stop all services / Alle Services stoppen:"
echo "   docker-compose down"
echo ""
echo "♻️  Restart Screenipy / Screenipy neu starten:"
echo "   docker-compose restart screenipy"
echo ""
echo "🔧 Run Screenipy with different market / Screenipy mit anderem Markt ausführen:"
echo "   docker-compose run screenipy python screenipy.py --market german"
echo "   docker-compose run screenipy python screenipy.py --market us"
echo "   docker-compose run screenipy python screenipy.py --market canadian"
echo ""
echo "=================================="
