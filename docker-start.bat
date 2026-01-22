@echo off
REM Docker Quick Start Script for Screenipy (Windows)
REM ==================================================
REM This script builds and starts all containers
REM Dieses Skript baut und startet alle Container

echo ==================================
echo Screenipy Docker Quick Start
echo Screenipy Docker-Schnellstart
echo ==================================
echo.

REM Check if Docker is installed
docker --version >nul 2>&1
if errorlevel 1 (
    echo X Docker is not installed!
    echo X Docker ist nicht installiert!
    echo Please install Docker Desktop from: https://www.docker.com/get-started
    pause
    exit /b 1
)

REM Check if Docker Compose is installed
docker-compose --version >nul 2>&1
if errorlevel 1 (
    echo X Docker Compose is not installed!
    echo X Docker Compose ist nicht installiert!
    pause
    exit /b 1
)

echo ✓ Docker and Docker Compose are installed
echo ✓ Docker und Docker Compose sind installiert
echo.

REM Create .env file if not exists
if not exist .env (
    echo Creating .env file...
    echo Erstelle .env-Datei...
    copy .env.example .env
    echo ✓ .env file created
    echo ✓ .env-Datei erstellt
)

REM Create necessary directories
echo.
echo Creating directories...
echo Erstelle Verzeichnisse...
if not exist data mkdir data
if not exist logs mkdir logs
if not exist data\backup mkdir data\backup
echo ✓ Directories created
echo ✓ Verzeichnisse erstellt

REM Stop existing containers
echo.
echo Stopping existing containers...
echo Stoppe vorhandene Container...
docker-compose down 2>nul

REM Build containers
echo.
echo Building Docker images...
echo Baue Docker-Images...
docker-compose build --no-cache

REM Start containers
echo.
echo Starting containers...
echo Starte Container...
docker-compose up -d

REM Wait for services to be healthy
echo.
echo Waiting for services to be ready...
echo Warte auf Bereitschaft der Services...
timeout /t 15 /nobreak >nul

REM Show access information
echo.
echo ==================================
echo Services are ready! / Services sind bereit!
echo ==================================
echo.
echo 📊 Database Admin (Adminer): http://localhost:8080
echo    Server: postgres
echo    Username: screenipy_user
echo    Password: screenipy_secure_2026
echo    Database: screenipy
echo.
echo 🔴 Redis Commander: http://localhost:8081
echo.
echo 📝 View Screenipy logs / Screenipy-Logs anzeigen:
echo    docker-compose logs -f screenipy
echo.
echo 🛑 Stop all services / Alle Services stoppen:
echo    docker-compose down
echo.
echo ♻️  Restart Screenipy / Screenipy neu starten:
echo    docker-compose restart screenipy
echo.
echo 🔧 Run Screenipy with different market / Screenipy mit anderem Markt ausführen:
echo    docker-compose run screenipy python screenipy.py --market german
echo    docker-compose run screenipy python screenipy.py --market us
echo    docker-compose run screenipy python screenipy.py --market canadian
echo.
echo ==================================
echo.
echo Press any key to view logs or Ctrl+C to exit...
echo Drücke eine beliebige Taste für Logs oder Strg+C zum Beenden...
pause >nul

REM Show logs
docker-compose logs -f screenipy
