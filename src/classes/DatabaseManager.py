"""
Database Manager for Screenipy
Multi-tier database system with PostgreSQL, Redis, and SQLite fallback
----------------------------------------------------------------------
Datenbank-Manager für Screenipy
Mehrstufiges Datenbanksystem mit PostgreSQL, Redis und SQLite-Fallback

Author: Screenipy Team
Created: January 2026
"""

import os
import sys
import json
import sqlite3
import logging
from datetime import datetime, timedelta
from typing import Optional, Dict, List, Any, Tuple
import pandas as pd

# PostgreSQL support
try:
    import psycopg2
    from psycopg2 import pool
    from psycopg2.extras import execute_batch, RealDictCursor
    POSTGRESQL_AVAILABLE = True
except ImportError:
    POSTGRESQL_AVAILABLE = False
    print("PostgreSQL support not available. Install: pip install psycopg2-binary")

# Redis support
try:
    import redis
    REDIS_AVAILABLE = True
except ImportError:
    REDIS_AVAILABLE = False
    print("Redis support not available. Install: pip install redis")

# SQLAlchemy for advanced ORM features (optional)
try:
    from sqlalchemy import create_engine, MetaData
    from sqlalchemy.pool import QueuePool
    SQLALCHEMY_AVAILABLE = True
except ImportError:
    SQLALCHEMY_AVAILABLE = False


class DatabaseManager:
    """
    Central database manager for Screenipy
    Manages connections to PostgreSQL, Redis, and SQLite
    ----------------------------------------------------
    Zentraler Datenbank-Manager für Screenipy
    Verwaltet Verbindungen zu PostgreSQL, Redis und SQLite
    """

    def __init__(self, config_path: Optional[str] = None):
        """
        Initialize database manager / Initialisiere Datenbank-Manager
        
        Args:
            config_path: Path to database.ini file / Pfad zur database.ini Datei
        """
        self.config_path = config_path or os.path.join(os.path.dirname(__file__), '..', 'config', 'database.ini')
        self.config = self._load_config()
        
        # Setup logging / Logging einrichten
        self._setup_logging()
        
        # Database connections / Datenbankverbindungen
        self.pg_pool = None
        self.redis_client = None
        self.sqlite_conn = None
        
        # Connection status / Verbindungsstatus
        self.postgresql_connected = False
        self.redis_connected = False
        self.sqlite_connected = False
        
        # Initialize connections / Verbindungen initialisieren
        self._init_connections()
    
    def _setup_logging(self):
        """Setup logging for database operations / Logging für Datenbankoperationen einrichten"""
        log_dir = os.path.join(os.path.dirname(__file__), '..', '..', 'logs')
        os.makedirs(log_dir, exist_ok=True)
        
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(os.path.join(log_dir, 'database.log')),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger('DatabaseManager')
    
    def _load_config(self) -> Dict:
        """
        Load database configuration from INI file
        Lade Datenbankkonfiguration aus INI-Datei
        
        Returns:
            Configuration dictionary / Konfigurations-Dictionary
        """
        import configparser
        config = configparser.ConfigParser()
        
        # Default configuration / Standardkonfiguration
        default_config = {
            'postgresql': {
                'host': 'localhost',
                'port': '5432',
                'database': 'screenipy',
                'user': 'screenipy_user',
                'password': '',
                'min_connections': '2',
                'max_connections': '10'
            },
            'redis': {
                'host': 'localhost',
                'port': '6379',
                'db': '0',
                'password': '',
                'socket_timeout': '5'
            },
            'sqlite': {
                'database': 'screenipy_cache.db',
                'timeout': '30'
            },
            'cache': {
                'ohlcv_ttl_hours': '24',
                'indicators_ttl_hours': '6',
                'patterns_ttl_hours': '12',
                'enable_compression': 'true'
            }
        }
        
        # Try to read config file / Versuche Konfigurationsdatei zu lesen
        if os.path.exists(self.config_path):
            config.read(self.config_path)
            self.logger.info(f"Loaded configuration from {self.config_path}")
            self.logger.info(f"Konfiguration geladen von {self.config_path}")
        else:
            self.logger.warning(f"Config file not found: {self.config_path}, using defaults")
            self.logger.warning(f"Konfigurationsdatei nicht gefunden: {self.config_path}, verwende Standardwerte")
            # Create default config / Erstelle Standardkonfiguration
            self._create_default_config(default_config)
        
        # Merge with defaults / Mit Standardwerten zusammenführen
        result = {}
        for section in default_config:
            result[section] = {}
            for key, value in default_config[section].items():
                if config.has_option(section, key):
                    result[section][key] = config.get(section, key)
                else:
                    result[section][key] = value
        
        return result
    
    def _create_default_config(self, default_config: Dict):
        """
        Create default configuration file
        Erstelle Standard-Konfigurationsdatei
        """
        import configparser
        config = configparser.ConfigParser()
        
        for section, options in default_config.items():
            config.add_section(section)
            for key, value in options.items():
                config.set(section, key, value)
        
        os.makedirs(os.path.dirname(self.config_path), exist_ok=True)
        with open(self.config_path, 'w') as f:
            config.write(f)
        
        self.logger.info(f"Created default configuration at {self.config_path}")
        self.logger.info(f"Standard-Konfiguration erstellt in {self.config_path}")
    
    def _init_connections(self):
        """
        Initialize all database connections
        Initialisiere alle Datenbankverbindungen
        """
        # Try PostgreSQL first / Versuche zuerst PostgreSQL
        if POSTGRESQL_AVAILABLE:
            self._init_postgresql()
        
        # Try Redis / Versuche Redis
        if REDIS_AVAILABLE:
            self._init_redis()
        
        # Always init SQLite as fallback / Initialisiere immer SQLite als Fallback
        self._init_sqlite()
        
        # Log connection status / Verbindungsstatus protokollieren
        self._log_connection_status()
    
    def _init_postgresql(self):
        """Initialize PostgreSQL connection pool / Initialisiere PostgreSQL-Verbindungspool"""
        try:
            pg_config = self.config['postgresql']
            self.pg_pool = psycopg2.pool.ThreadedConnectionPool(
                minconn=int(pg_config['min_connections']),
                maxconn=int(pg_config['max_connections']),
                host=pg_config['host'],
                port=pg_config['port'],
                database=pg_config['database'],
                user=pg_config['user'],
                password=pg_config['password']
            )
            
            # Test connection / Verbindung testen
            conn = self.pg_pool.getconn()
            conn.cursor().execute('SELECT 1')
            self.pg_pool.putconn(conn)
            
            self.postgresql_connected = True
            self.logger.info("PostgreSQL connection established successfully")
            self.logger.info("PostgreSQL-Verbindung erfolgreich hergestellt")
            
        except Exception as e:
            self.logger.error(f"PostgreSQL connection failed: {str(e)}")
            self.logger.error(f"PostgreSQL-Verbindung fehlgeschlagen: {str(e)}")
            self.postgresql_connected = False
    
    def _init_redis(self):
        """Initialize Redis connection / Initialisiere Redis-Verbindung"""
        try:
            redis_config = self.config['redis']
            self.redis_client = redis.Redis(
                host=redis_config['host'],
                port=int(redis_config['port']),
                db=int(redis_config['db']),
                password=redis_config['password'] if redis_config['password'] else None,
                socket_timeout=int(redis_config['socket_timeout']),
                decode_responses=False  # We'll handle encoding
            )
            
            # Test connection / Verbindung testen
            self.redis_client.ping()
            
            self.redis_connected = True
            self.logger.info("Redis connection established successfully")
            self.logger.info("Redis-Verbindung erfolgreich hergestellt")
            
        except Exception as e:
            self.logger.error(f"Redis connection failed: {str(e)}")
            self.logger.error(f"Redis-Verbindung fehlgeschlagen: {str(e)}")
            self.redis_connected = False
    
    def _init_sqlite(self):
        """Initialize SQLite connection / Initialisiere SQLite-Verbindung"""
        try:
            sqlite_config = self.config['sqlite']
            db_path = os.path.join(os.path.dirname(__file__), '..', '..', 'data', sqlite_config['database'])
            os.makedirs(os.path.dirname(db_path), exist_ok=True)
            
            self.sqlite_conn = sqlite3.connect(
                db_path,
                timeout=int(sqlite_config['timeout']),
                check_same_thread=False
            )
            self.sqlite_conn.row_factory = sqlite3.Row
            
            # Create tables if not exist / Erstelle Tabellen falls nicht vorhanden
            self._create_sqlite_schema()
            
            self.sqlite_connected = True
            self.logger.info(f"SQLite connection established: {db_path}")
            self.logger.info(f"SQLite-Verbindung hergestellt: {db_path}")
            
        except Exception as e:
            self.logger.error(f"SQLite connection failed: {str(e)}")
            self.logger.error(f"SQLite-Verbindung fehlgeschlagen: {str(e)}")
            self.sqlite_connected = False
    
    def _create_sqlite_schema(self):
        """Create SQLite database schema / Erstelle SQLite-Datenbankschema"""
        schema_sql = """
        -- Stock OHLCV data / Aktien-OHLCV-Daten
        CREATE TABLE IF NOT EXISTS stocks_ohlcv (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            symbol TEXT NOT NULL,
            date DATE NOT NULL,
            open REAL,
            high REAL,
            low REAL,
            close REAL,
            volume INTEGER,
            market TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(symbol, date, market)
        );
        
        CREATE INDEX IF NOT EXISTS idx_symbol_date ON stocks_ohlcv(symbol, date DESC);
        CREATE INDEX IF NOT EXISTS idx_market_symbols ON stocks_ohlcv(market, symbol);
        
        -- Technical indicators / Technische Indikatoren
        CREATE TABLE IF NOT EXISTS stock_indicators (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            symbol TEXT NOT NULL,
            date DATE NOT NULL,
            sma20 REAL,
            sma50 REAL,
            sma200 REAL,
            ema20 REAL,
            ema50 REAL,
            ema200 REAL,
            rsi14 REAL,
            macd REAL,
            macd_signal REAL,
            macd_histogram REAL,
            trend TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(symbol, date)
        );
        
        CREATE INDEX IF NOT EXISTS idx_indicators_symbol ON stock_indicators(symbol, date DESC);
        
        -- Pattern recognition results / Mustererkennung Ergebnisse
        CREATE TABLE IF NOT EXISTS stock_patterns (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            symbol TEXT NOT NULL,
            date DATE NOT NULL,
            pattern_type TEXT NOT NULL,
            pattern_name TEXT NOT NULL,
            confidence REAL,
            description TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        
        CREATE INDEX IF NOT EXISTS idx_patterns_symbol ON stock_patterns(symbol, date DESC);
        
        -- Screening results / Screening-Ergebnisse
        CREATE TABLE IF NOT EXISTS screening_results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            symbol TEXT NOT NULL,
            market TEXT NOT NULL,
            timestamp TIMESTAMP NOT NULL,
            consolidating INTEGER,
            breakout INTEGER,
            ma_signal TEXT,
            volume_ratio REAL,
            ltp REAL,
            rsi REAL,
            trend TEXT,
            pattern TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        
        CREATE INDEX IF NOT EXISTS idx_screening_timestamp ON screening_results(timestamp DESC);
        CREATE INDEX IF NOT EXISTS idx_screening_symbol ON screening_results(symbol, market);
        
        -- Stock metadata / Aktien-Metadaten
        CREATE TABLE IF NOT EXISTS stock_metadata (
            symbol TEXT PRIMARY KEY,
            name TEXT,
            sector TEXT,
            industry TEXT,
            market_cap REAL,
            market TEXT NOT NULL,
            ticker_suffix TEXT,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        
        CREATE INDEX IF NOT EXISTS idx_metadata_market ON stock_metadata(market);
        
        -- Market information / Marktinformationen
        CREATE TABLE IF NOT EXISTS market_info (
            market_name TEXT PRIMARY KEY,
            timezone TEXT NOT NULL,
            market_open TEXT NOT NULL,
            market_close TEXT NOT NULL,
            trading_days TEXT,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """
        
        cursor = self.sqlite_conn.cursor()
        cursor.executescript(schema_sql)
        self.sqlite_conn.commit()
    
    def _log_connection_status(self):
        """Log current connection status / Protokolliere aktuellen Verbindungsstatus"""
        status = {
            'PostgreSQL': '✓' if self.postgresql_connected else '✗',
            'Redis': '✓' if self.redis_connected else '✗',
            'SQLite': '✓' if self.sqlite_connected else '✗'
        }
        
        self.logger.info(f"Connection Status / Verbindungsstatus: {status}")
        
        if not (self.postgresql_connected or self.redis_connected or self.sqlite_connected):
            self.logger.critical("NO DATABASE CONNECTIONS AVAILABLE!")
            self.logger.critical("KEINE DATENBANKVERBINDUNGEN VERFÜGBAR!")
    
    # ==================== Connection Management ====================
    
    def get_pg_connection(self):
        """
        Get PostgreSQL connection from pool
        Hole PostgreSQL-Verbindung aus Pool
        
        Returns:
            Database connection or None / Datenbankverbindung oder None
        """
        if self.postgresql_connected and self.pg_pool:
            try:
                return self.pg_pool.getconn()
            except Exception as e:
                self.logger.error(f"Failed to get PostgreSQL connection: {str(e)}")
                return None
        return None
    
    def return_pg_connection(self, conn):
        """
        Return PostgreSQL connection to pool
        Gebe PostgreSQL-Verbindung an Pool zurück
        """
        if self.postgresql_connected and self.pg_pool and conn:
            try:
                self.pg_pool.putconn(conn)
            except Exception as e:
                self.logger.error(f"Failed to return PostgreSQL connection: {str(e)}")
    
    def close_all_connections(self):
        """
        Close all database connections
        Schließe alle Datenbankverbindungen
        """
        # Close PostgreSQL pool / Schließe PostgreSQL-Pool
        if self.pg_pool:
            self.pg_pool.closeall()
            self.logger.info("PostgreSQL connections closed / PostgreSQL-Verbindungen geschlossen")
        
        # Close Redis connection / Schließe Redis-Verbindung
        if self.redis_client:
            self.redis_client.close()
            self.logger.info("Redis connection closed / Redis-Verbindung geschlossen")
        
        # Close SQLite connection / Schließe SQLite-Verbindung
        if self.sqlite_conn:
            self.sqlite_conn.close()
            self.logger.info("SQLite connection closed / SQLite-Verbindung geschlossen")
    
    # ==================== Health Check ====================
    
    def health_check(self) -> Dict[str, bool]:
        """
        Check health of all database connections
        Überprüfe Gesundheit aller Datenbankverbindungen
        
        Returns:
            Dictionary with connection status / Dictionary mit Verbindungsstatus
        """
        health = {
            'postgresql': False,
            'redis': False,
            'sqlite': False
        }
        
        # Check PostgreSQL / Prüfe PostgreSQL
        if self.postgresql_connected:
            try:
                conn = self.get_pg_connection()
                if conn:
                    conn.cursor().execute('SELECT 1')
                    self.return_pg_connection(conn)
                    health['postgresql'] = True
            except:
                pass
        
        # Check Redis / Prüfe Redis
        if self.redis_connected:
            try:
                self.redis_client.ping()
                health['redis'] = True
            except:
                pass
        
        # Check SQLite / Prüfe SQLite
        if self.sqlite_connected:
            try:
                self.sqlite_conn.cursor().execute('SELECT 1')
                health['sqlite'] = True
            except:
                pass
        
        return health
    
    def __del__(self):
        """Cleanup on deletion / Aufräumen beim Löschen"""
        self.close_all_connections()


# Singleton instance / Singleton-Instanz
_db_manager_instance = None

def get_database_manager(config_path: Optional[str] = None) -> DatabaseManager:
    """
    Get singleton database manager instance
    Hole Singleton-Datenbankmanager-Instanz
    
    Args:
        config_path: Optional path to config file / Optionaler Pfad zur Konfigurationsdatei
    
    Returns:
        DatabaseManager instance / DatabaseManager-Instanz
    """
    global _db_manager_instance
    if _db_manager_instance is None:
        _db_manager_instance = DatabaseManager(config_path)
    return _db_manager_instance
