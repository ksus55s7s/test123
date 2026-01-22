#!/usr/bin/env python3
"""
Docker-specific initialization script for Screenipy
Waits for database connections and initializes the system
----------------------------------------------------------
Docker-spezifisches Initialisierungsskript für Screenipy
Wartet auf Datenbankverbindungen und initialisiert das System
"""

import os
import sys
import time
import logging

# Add src directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('DockerInit')


def wait_for_postgres(max_retries=30, delay=2):
    """
    Wait for PostgreSQL to be ready
    Warte auf PostgreSQL-Bereitschaft
    """
    import psycopg2
    
    host = os.getenv('POSTGRES_HOST', 'postgres')
    port = os.getenv('POSTGRES_PORT', '5432')
    db = os.getenv('POSTGRES_DB', 'screenipy')
    user = os.getenv('POSTGRES_USER', 'screenipy_user')
    password = os.getenv('POSTGRES_PASSWORD', 'screenipy_secure_2026')
    
    logger.info(f"Waiting for PostgreSQL at {host}:{port}...")
    logger.info(f"Warte auf PostgreSQL unter {host}:{port}...")
    
    for i in range(max_retries):
        try:
            conn = psycopg2.connect(
                host=host,
                port=port,
                database=db,
                user=user,
                password=password,
                connect_timeout=5
            )
            conn.close()
            logger.info("✓ PostgreSQL is ready!")
            logger.info("✓ PostgreSQL ist bereit!")
            return True
        except Exception as e:
            if i < max_retries - 1:
                logger.warning(f"PostgreSQL not ready yet, retrying... ({i+1}/{max_retries})")
                time.sleep(delay)
            else:
                logger.error(f"PostgreSQL connection failed after {max_retries} attempts")
                logger.error(f"PostgreSQL-Verbindung nach {max_retries} Versuchen fehlgeschlagen")
                return False
    
    return False


def wait_for_redis(max_retries=30, delay=2):
    """
    Wait for Redis to be ready
    Warte auf Redis-Bereitschaft
    """
    import redis
    
    host = os.getenv('REDIS_HOST', 'redis')
    port = int(os.getenv('REDIS_PORT', '6379'))
    
    logger.info(f"Waiting for Redis at {host}:{port}...")
    logger.info(f"Warte auf Redis unter {host}:{port}...")
    
    for i in range(max_retries):
        try:
            r = redis.Redis(host=host, port=port, socket_timeout=5)
            r.ping()
            logger.info("✓ Redis is ready!")
            logger.info("✓ Redis ist bereit!")
            return True
        except Exception as e:
            if i < max_retries - 1:
                logger.warning(f"Redis not ready yet, retrying... ({i+1}/{max_retries})")
                time.sleep(delay)
            else:
                logger.warning(f"Redis connection failed, will use SQLite fallback")
                logger.warning(f"Redis-Verbindung fehlgeschlagen, verwende SQLite-Fallback")
                return False
    
    return False


def update_database_config():
    """
    Update database.ini with Docker environment variables
    Aktualisiere database.ini mit Docker-Umgebungsvariablen
    """
    import configparser
    
    config_path = 'src/config/database.ini'
    
    # Create config if not exists
    if not os.path.exists(config_path):
        os.makedirs(os.path.dirname(config_path), exist_ok=True)
    
    config = configparser.ConfigParser()
    
    # PostgreSQL configuration
    config['postgresql'] = {
        'host': os.getenv('POSTGRES_HOST', 'postgres'),
        'port': os.getenv('POSTGRES_PORT', '5432'),
        'database': os.getenv('POSTGRES_DB', 'screenipy'),
        'user': os.getenv('POSTGRES_USER', 'screenipy_user'),
        'password': os.getenv('POSTGRES_PASSWORD', 'screenipy_secure_2026'),
        'min_connections': '2',
        'max_connections': '10'
    }
    
    # Redis configuration
    config['redis'] = {
        'host': os.getenv('REDIS_HOST', 'redis'),
        'port': os.getenv('REDIS_PORT', '6379'),
        'db': os.getenv('REDIS_DB', '0'),
        'password': os.getenv('REDIS_PASSWORD', ''),
        'socket_timeout': '5'
    }
    
    # SQLite configuration
    config['sqlite'] = {
        'database': 'screenipy_cache.db',
        'timeout': '30'
    }
    
    # Cache configuration
    config['cache'] = {
        'ohlcv_ttl_hours': os.getenv('OHLCV_TTL_HOURS', '24'),
        'indicators_ttl_hours': os.getenv('INDICATORS_TTL_HOURS', '6'),
        'patterns_ttl_hours': os.getenv('PATTERNS_TTL_HOURS', '12'),
        'enable_compression': os.getenv('ENABLE_COMPRESSION', 'true')
    }
    
    # Performance configuration
    config['performance'] = {
        'parallel_workers': os.getenv('PARALLEL_WORKERS', '10'),
        'batch_size': os.getenv('BATCH_SIZE', '50'),
        'rate_limit_delay_ms': os.getenv('RATE_LIMIT_DELAY_MS', '100')
    }
    
    # Logging configuration
    config['logging'] = {
        'level': os.getenv('LOG_LEVEL', 'INFO'),
        'max_file_size_mb': '10',
        'backup_count': '5'
    }
    
    with open(config_path, 'w') as f:
        config.write(f)
    
    logger.info(f"✓ Database configuration updated: {config_path}")
    logger.info(f"✓ Datenbankkonfiguration aktualisiert: {config_path}")


def initialize_database():
    """
    Initialize database manager and check connections
    Initialisiere Datenbank-Manager und prüfe Verbindungen
    """
    try:
        from classes.DatabaseManager import get_database_manager
        
        logger.info("Initializing database manager...")
        logger.info("Initialisiere Datenbank-Manager...")
        
        db_manager = get_database_manager()
        health = db_manager.health_check()
        
        logger.info("Database Health Check / Datenbank-Gesundheitsprüfung:")
        for db, status in health.items():
            status_icon = "✓" if status else "✗"
            logger.info(f"  {status_icon} {db}: {'Connected / Verbunden' if status else 'Disconnected / Getrennt'}")
        
        if not any(health.values()):
            logger.error("No database connections available!")
            logger.error("Keine Datenbankverbindungen verfügbar!")
            return False
        
        return True
        
    except Exception as e:
        logger.error(f"Database initialization failed: {str(e)}")
        logger.error(f"Datenbankinitialisierung fehlgeschlagen: {str(e)}")
        return False


def main():
    """Main initialization function / Haupt-Initialisierungsfunktion"""
    logger.info("="*70)
    logger.info("Screenipy Docker Initialization")
    logger.info("Screenipy Docker-Initialisierung")
    logger.info("="*70)
    
    # Update configuration from environment
    logger.info("\n[1/4] Updating configuration...")
    logger.info("[1/4] Aktualisiere Konfiguration...")
    update_database_config()
    
    # Wait for PostgreSQL
    logger.info("\n[2/4] Waiting for PostgreSQL...")
    logger.info("[2/4] Warte auf PostgreSQL...")
    postgres_ready = wait_for_postgres()
    
    # Wait for Redis
    logger.info("\n[3/4] Waiting for Redis...")
    logger.info("[3/4] Warte auf Redis...")
    redis_ready = wait_for_redis()
    
    # Initialize database manager
    logger.info("\n[4/4] Initializing database manager...")
    logger.info("[4/4] Initialisiere Datenbank-Manager...")
    if not initialize_database():
        logger.warning("Database initialization had issues, but SQLite fallback is available")
        logger.warning("Datenbankinitialisierung hatte Probleme, aber SQLite-Fallback ist verfügbar")
    
    logger.info("\n" + "="*70)
    logger.info("✓ Initialization complete!")
    logger.info("✓ Initialisierung abgeschlossen!")
    logger.info("="*70)
    logger.info("\nStarting Screenipy...\n")
    logger.info("Starte Screenipy...\n")
    
    return True


if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)
