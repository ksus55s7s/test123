"""
Cache Manager for Screenipy
Multi-tier caching system with intelligent TTL management
---------------------------------------------------------
Cache-Manager für Screenipy
Mehrstufiges Caching-System mit intelligentem TTL-Management

Author: Screenipy Team
Created: January 2026
"""

import json
import pickle
import zlib
import hashlib
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List
import pandas as pd
import logging

from .DatabaseManager import get_database_manager


class CacheManager:
    """
    Unified cache interface for Screenipy
    Handles Redis (hot), PostgreSQL (warm), and SQLite (cold) caching
    ------------------------------------------------------------------
    Einheitliche Cache-Schnittstelle für Screenipy
    Verwaltet Redis (heiß), PostgreSQL (warm) und SQLite (kalt) Caching
    """

    def __init__(self, db_manager=None):
        """
        Initialize cache manager / Initialisiere Cache-Manager
        
        Args:
            db_manager: DatabaseManager instance / DatabaseManager-Instanz
        """
        self.db_manager = db_manager or get_database_manager()
        self.config = self.db_manager.config.get('cache', {})
        
        # TTL settings in seconds / TTL-Einstellungen in Sekunden
        self.ohlcv_ttl = int(self.config.get('ohlcv_ttl_hours', 24)) * 3600
        self.indicators_ttl = int(self.config.get('indicators_ttl_hours', 6)) * 3600
        self.patterns_ttl = int(self.config.get('patterns_ttl_hours', 12)) * 3600
        
        # Compression enabled / Kompression aktiviert
        self.enable_compression = self.config.get('enable_compression', 'true').lower() == 'true'
        
        # In-memory cache for current session / Im-Speicher-Cache für aktuelle Sitzung
        self.memory_cache = {}
        
        # Setup logging / Logging einrichten
        self.logger = logging.getLogger('CacheManager')
    
    # ==================== Key Generation ====================
    
    def _generate_cache_key(self, prefix: str, symbol: str, **kwargs) -> str:
        """
        Generate cache key with optional parameters
        Generiere Cache-Schlüssel mit optionalen Parametern
        
        Args:
            prefix: Key prefix (e.g., 'ohlcv', 'indicators') / Schlüssel-Präfix
            symbol: Stock symbol / Aktiensymbol
            **kwargs: Additional parameters / Zusätzliche Parameter
        
        Returns:
            Cache key string / Cache-Schlüssel-String
        """
        key_parts = [prefix, symbol]
        
        if kwargs:
            # Sort kwargs for consistent keys / Sortiere kwargs für konsistente Schlüssel
            params = '_'.join(f"{k}={v}" for k, v in sorted(kwargs.items()))
            key_parts.append(params)
        
        return ':'.join(key_parts)
    
    # ==================== Data Compression ====================
    
    def _compress_data(self, data: Any) -> bytes:
        """
        Compress data using zlib / Komprimiere Daten mit zlib
        
        Args:
            data: Data to compress / Zu komprimierende Daten
        
        Returns:
            Compressed bytes / Komprimierte Bytes
        """
        if not self.enable_compression:
            return pickle.dumps(data)
        
        pickled = pickle.dumps(data)
        compressed = zlib.compress(pickled, level=6)
        
        # Log compression ratio / Protokolliere Komprimierungsverhältnis
        ratio = len(compressed) / len(pickled) if len(pickled) > 0 else 1
        if ratio < 0.8:  # Good compression / Gute Kompression
            self.logger.debug(f"Compression ratio: {ratio:.2%}")
        
        return compressed
    
    def _decompress_data(self, compressed: bytes) -> Any:
        """
        Decompress data / Dekomprimiere Daten
        
        Args:
            compressed: Compressed data / Komprimierte Daten
        
        Returns:
            Decompressed data / Dekomprimierte Daten
        """
        if not self.enable_compression:
            return pickle.loads(compressed)
        
        try:
            pickled = zlib.decompress(compressed)
            return pickle.loads(pickled)
        except:
            # Fallback: try direct unpickling / Fallback: direkt unpicklen
            return pickle.loads(compressed)
    
    # ==================== Memory Cache ====================
    
    def _get_from_memory(self, key: str) -> Optional[Any]:
        """
        Get data from in-memory cache
        Hole Daten aus Im-Speicher-Cache
        
        Args:
            key: Cache key / Cache-Schlüssel
        
        Returns:
            Cached data or None / Gecachte Daten oder None
        """
        if key in self.memory_cache:
            entry = self.memory_cache[key]
            # Check if expired / Prüfe ob abgelaufen
            if entry['expires_at'] > datetime.now():
                self.logger.debug(f"Memory cache HIT: {key}")
                return entry['data']
            else:
                # Remove expired entry / Entferne abgelaufenen Eintrag
                del self.memory_cache[key]
        return None
    
    def _set_to_memory(self, key: str, data: Any, ttl: int):
        """
        Set data to in-memory cache
        Setze Daten in Im-Speicher-Cache
        
        Args:
            key: Cache key / Cache-Schlüssel
            data: Data to cache / Zu cachende Daten
            ttl: Time to live in seconds / Zeit bis zum Ablauf in Sekunden
        """
        self.memory_cache[key] = {
            'data': data,
            'expires_at': datetime.now() + timedelta(seconds=ttl)
        }
    
    def clear_memory_cache(self):
        """Clear all in-memory cache / Lösche gesamten Im-Speicher-Cache"""
        self.memory_cache.clear()
        self.logger.info("Memory cache cleared / Im-Speicher-Cache geleert")
    
    # ==================== Redis Cache ====================
    
    def _get_from_redis(self, key: str) -> Optional[Any]:
        """
        Get data from Redis cache
        Hole Daten aus Redis-Cache
        
        Args:
            key: Cache key / Cache-Schlüssel
        
        Returns:
            Cached data or None / Gecachte Daten oder None
        """
        if not self.db_manager.redis_connected:
            return None
        
        try:
            compressed = self.db_manager.redis_client.get(key)
            if compressed:
                self.logger.debug(f"Redis cache HIT: {key}")
                return self._decompress_data(compressed)
        except Exception as e:
            self.logger.error(f"Redis get error: {str(e)}")
        
        return None
    
    def _set_to_redis(self, key: str, data: Any, ttl: int):
        """
        Set data to Redis cache
        Setze Daten in Redis-Cache
        
        Args:
            key: Cache key / Cache-Schlüssel
            data: Data to cache / Zu cachende Daten
            ttl: Time to live in seconds / Zeit bis zum Ablauf in Sekunden
        """
        if not self.db_manager.redis_connected:
            return
        
        try:
            compressed = self._compress_data(data)
            self.db_manager.redis_client.setex(key, ttl, compressed)
            self.logger.debug(f"Redis cache SET: {key} (TTL: {ttl}s)")
        except Exception as e:
            self.logger.error(f"Redis set error: {str(e)}")
    
    def _delete_from_redis(self, pattern: str):
        """
        Delete keys matching pattern from Redis
        Lösche Schlüssel mit passendem Muster aus Redis
        
        Args:
            pattern: Key pattern (e.g., 'stock:AAPL:*') / Schlüsselmuster
        """
        if not self.db_manager.redis_connected:
            return
        
        try:
            keys = self.db_manager.redis_client.keys(pattern)
            if keys:
                self.db_manager.redis_client.delete(*keys)
                self.logger.info(f"Deleted {len(keys)} keys matching: {pattern}")
        except Exception as e:
            self.logger.error(f"Redis delete error: {str(e)}")
    
    # ==================== Database Cache (PostgreSQL/SQLite) ====================
    
    def _get_from_database(self, table: str, symbol: str, date_from: Optional[datetime] = None) -> Optional[pd.DataFrame]:
        """
        Get data from database (PostgreSQL or SQLite)
        Hole Daten aus Datenbank (PostgreSQL oder SQLite)
        
        Args:
            table: Table name / Tabellenname
            symbol: Stock symbol / Aktiensymbol
            date_from: Optional start date / Optionales Startdatum
        
        Returns:
            DataFrame or None / DataFrame oder None
        """
        # Try PostgreSQL first / Versuche zuerst PostgreSQL
        if self.db_manager.postgresql_connected:
            return self._get_from_postgresql(table, symbol, date_from)
        
        # Fallback to SQLite / Fallback auf SQLite
        if self.db_manager.sqlite_connected:
            return self._get_from_sqlite(table, symbol, date_from)
        
        return None
    
    def _get_from_postgresql(self, table: str, symbol: str, date_from: Optional[datetime]) -> Optional[pd.DataFrame]:
        """Get data from PostgreSQL / Hole Daten aus PostgreSQL"""
        conn = self.db_manager.get_pg_connection()
        if not conn:
            return None
        
        try:
            query = f"SELECT * FROM {table} WHERE symbol = %s"
            params = [symbol]
            
            if date_from:
                query += " AND date >= %s"
                params.append(date_from)
            
            query += " ORDER BY date DESC"
            
            df = pd.read_sql_query(query, conn, params=params)
            self.logger.debug(f"PostgreSQL: Retrieved {len(df)} rows from {table} for {symbol}")
            return df if not df.empty else None
            
        except Exception as e:
            self.logger.error(f"PostgreSQL query error: {str(e)}")
            return None
        finally:
            self.db_manager.return_pg_connection(conn)
    
    def _get_from_sqlite(self, table: str, symbol: str, date_from: Optional[datetime]) -> Optional[pd.DataFrame]:
        """Get data from SQLite / Hole Daten aus SQLite"""
        try:
            query = f"SELECT * FROM {table} WHERE symbol = ?"
            params = [symbol]
            
            if date_from:
                query += " AND date >= ?"
                params.append(date_from.strftime('%Y-%m-%d'))
            
            query += " ORDER BY date DESC"
            
            df = pd.read_sql_query(query, self.db_manager.sqlite_conn, params=params)
            self.logger.debug(f"SQLite: Retrieved {len(df)} rows from {table} for {symbol}")
            return df if not df.empty else None
            
        except Exception as e:
            self.logger.error(f"SQLite query error: {str(e)}")
            return None
    
    def _save_to_database(self, table: str, df: pd.DataFrame):
        """
        Save data to database (PostgreSQL or SQLite)
        Speichere Daten in Datenbank (PostgreSQL oder SQLite)
        
        Args:
            table: Table name / Tabellenname
            df: DataFrame to save / Zu speicherndes DataFrame
        """
        # Try PostgreSQL first / Versuche zuerst PostgreSQL
        if self.db_manager.postgresql_connected:
            self._save_to_postgresql(table, df)
        
        # Always save to SQLite as backup / Immer in SQLite als Backup speichern
        if self.db_manager.sqlite_connected:
            self._save_to_sqlite(table, df)
    
    def _save_to_postgresql(self, table: str, df: pd.DataFrame):
        """Save data to PostgreSQL / Speichere Daten in PostgreSQL"""
        conn = self.db_manager.get_pg_connection()
        if not conn:
            return
        
        try:
            df.to_sql(table, conn, if_exists='append', index=False, method='multi')
            conn.commit()
            self.logger.debug(f"PostgreSQL: Saved {len(df)} rows to {table}")
        except Exception as e:
            self.logger.error(f"PostgreSQL save error: {str(e)}")
            conn.rollback()
        finally:
            self.db_manager.return_pg_connection(conn)
    
    def _save_to_sqlite(self, table: str, df: pd.DataFrame):
        """Save data to SQLite / Speichere Daten in SQLite"""
        try:
            df.to_sql(table, self.db_manager.sqlite_conn, if_exists='append', index=False)
            self.db_manager.sqlite_conn.commit()
            self.logger.debug(f"SQLite: Saved {len(df)} rows to {table}")
        except Exception as e:
            self.logger.error(f"SQLite save error: {str(e)}")
            self.db_manager.sqlite_conn.rollback()
    
    # ==================== High-Level Cache Operations ====================
    
    def get_ohlcv(self, symbol: str, days: int = 300) -> Optional[pd.DataFrame]:
        """
        Get OHLCV data with multi-tier caching
        Hole OHLCV-Daten mit mehrstufigem Caching
        
        Args:
            symbol: Stock symbol / Aktiensymbol
            days: Number of days / Anzahl der Tage
        
        Returns:
            DataFrame with OHLCV data or None / DataFrame mit OHLCV-Daten oder None
        """
        key = self._generate_cache_key('ohlcv', symbol, days=days)
        
        # Level 1: Memory cache / Ebene 1: Im-Speicher-Cache
        data = self._get_from_memory(key)
        if data is not None:
            return data
        
        # Level 2: Redis cache / Ebene 2: Redis-Cache
        data = self._get_from_redis(key)
        if data is not None:
            self._set_to_memory(key, data, 3600)  # Cache in memory for 1 hour
            return data
        
        # Level 3: Database / Ebene 3: Datenbank
        date_from = datetime.now() - timedelta(days=days)
        data = self._get_from_database('stocks_ohlcv', symbol, date_from)
        
        if data is not None:
            # Cache in Redis and memory / Cache in Redis und Speicher
            self._set_to_redis(key, data, self.ohlcv_ttl)
            self._set_to_memory(key, data, 3600)
        
        return data
    
    def save_ohlcv(self, symbol: str, df: pd.DataFrame):
        """
        Save OHLCV data to cache and database
        Speichere OHLCV-Daten in Cache und Datenbank
        
        Args:
            symbol: Stock symbol / Aktiensymbol
            df: OHLCV DataFrame / OHLCV-DataFrame
        """
        # Save to database / In Datenbank speichern
        self._save_to_database('stocks_ohlcv', df)
        
        # Invalidate caches / Caches ungültig machen
        key_pattern = self._generate_cache_key('ohlcv', symbol, days='*')
        self._delete_from_redis(key_pattern)
        
        # Remove from memory cache / Aus Im-Speicher-Cache entfernen
        keys_to_remove = [k for k in self.memory_cache.keys() if k.startswith(f'ohlcv:{symbol}')]
        for k in keys_to_remove:
            del self.memory_cache[k]
        
        self.logger.info(f"Saved and invalidated cache for {symbol}")
    
    def get_indicators(self, symbol: str, date: Optional[datetime] = None) -> Optional[Dict]:
        """
        Get technical indicators from cache
        Hole technische Indikatoren aus Cache
        
        Args:
            symbol: Stock symbol / Aktiensymbol
            date: Optional specific date / Optionales spezifisches Datum
        
        Returns:
            Dictionary with indicators or None / Dictionary mit Indikatoren oder None
        """
        key = self._generate_cache_key('indicators', symbol)
        
        # Try memory cache first / Versuche zuerst Im-Speicher-Cache
        data = self._get_from_memory(key)
        if data is not None:
            return data
        
        # Try Redis / Versuche Redis
        data = self._get_from_redis(key)
        if data is not None:
            self._set_to_memory(key, data, 1800)  # Cache 30 minutes
            return data
        
        # Try database / Versuche Datenbank
        df = self._get_from_database('stock_indicators', symbol, date)
        if df is not None and not df.empty:
            # Convert to dict / In Dictionary konvertieren
            data = df.iloc[0].to_dict()
            self._set_to_redis(key, data, self.indicators_ttl)
            self._set_to_memory(key, data, 1800)
            return data
        
        return None
    
    def save_indicators(self, symbol: str, indicators: Dict):
        """
        Save technical indicators
        Speichere technische Indikatoren
        
        Args:
            symbol: Stock symbol / Aktiensymbol
            indicators: Dictionary with indicators / Dictionary mit Indikatoren
        """
        # Convert to DataFrame / In DataFrame konvertieren
        df = pd.DataFrame([indicators])
        df['symbol'] = symbol
        df['date'] = datetime.now().date()
        
        # Save to database / In Datenbank speichern
        self._save_to_database('stock_indicators', df)
        
        # Cache in Redis / In Redis cachen
        key = self._generate_cache_key('indicators', symbol)
        self._set_to_redis(key, indicators, self.indicators_ttl)
        self._set_to_memory(key, indicators, 1800)
        
        self.logger.info(f"Saved indicators for {symbol}")
    
    # ==================== Cache Statistics ====================
    
    def get_cache_stats(self) -> Dict[str, Any]:
        """
        Get cache statistics
        Hole Cache-Statistiken
        
        Returns:
            Dictionary with statistics / Dictionary mit Statistiken
        """
        stats = {
            'memory_cache_size': len(self.memory_cache),
            'redis_connected': self.db_manager.redis_connected,
            'postgresql_connected': self.db_manager.postgresql_connected,
            'sqlite_connected': self.db_manager.sqlite_connected,
        }
        
        # Redis stats / Redis-Statistiken
        if self.db_manager.redis_connected:
            try:
                info = self.db_manager.redis_client.info('stats')
                stats['redis_total_keys'] = self.db_manager.redis_client.dbsize()
                stats['redis_keyspace_hits'] = info.get('keyspace_hits', 0)
                stats['redis_keyspace_misses'] = info.get('keyspace_misses', 0)
                
                # Calculate hit rate / Berechne Trefferrate
                hits = stats['redis_keyspace_hits']
                misses = stats['redis_keyspace_misses']
                total = hits + misses
                stats['redis_hit_rate'] = (hits / total * 100) if total > 0 else 0
            except:
                pass
        
        return stats


# Singleton instance / Singleton-Instanz
_cache_manager_instance = None

def get_cache_manager() -> CacheManager:
    """
    Get singleton cache manager instance
    Hole Singleton-Cache-Manager-Instanz
    
    Returns:
        CacheManager instance / CacheManager-Instanz
    """
    global _cache_manager_instance
    if _cache_manager_instance is None:
        _cache_manager_instance = CacheManager()
    return _cache_manager_instance
