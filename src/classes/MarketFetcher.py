"""
Market Fetcher for Screenipy
Multi-market data fetching with database caching
------------------------------------------------
Markt-Datenabrufer für Screenipy
Multi-Markt-Datenabruf mit Datenbank-Caching

Author: Screenipy Team
Created: January 2026
"""

import asyncio
import aiohttp
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Tuple
import pandas as pd
import yfinance as yf
import time
import logging

from .CacheManager import get_cache_manager
from .MarketData import get_market_data
from .DatabaseManager import get_database_manager


class MarketFetcher:
    """
    Advanced data fetcher with multi-market support and aggressive caching
    Erweiterter Datenabrufer mit Multi-Markt-Unterstützung und aggressivem Caching
    """

    def __init__(self, market_key: str = 'us', config_manager=None):
        """
        Initialize market fetcher
        Initialisiere Markt-Datenabrufer
        
        Args:
            market_key: Market identifier ('german', 'us', 'canadian')
            config_manager: ConfigManager instance
        """
        self.market_key = market_key
        self.config_manager = config_manager
        
        # Initialize managers / Initialisiere Manager
        self.cache = get_cache_manager()
        self.market_data = get_market_data()
        self.db_manager = get_database_manager()
        
        # Get market configuration / Hole Marktkonfiguration
        self.market_config = self.market_data.get_market_info(market_key)
        if not self.market_config:
            raise ValueError(f"Invalid market key: {market_key}")
        
        # Setup logging / Logging einrichten
        self.logger = logging.getLogger(f'MarketFetcher-{market_key}')
        
        # Rate limiting / Rate-Limiting
        self.rate_limit_delay = 0.1  # 100ms between requests
        self.last_request_time = 0
        
        # Performance tracking / Performance-Tracking
        self.cache_hits = 0
        self.cache_misses = 0
        self.api_calls = 0
    
    def _wait_for_rate_limit(self):
        """
        Implement rate limiting for API calls
        Implementiere Rate-Limiting für API-Aufrufe
        """
        current_time = time.time()
        time_since_last = current_time - self.last_request_time
        
        if time_since_last < self.rate_limit_delay:
            sleep_time = self.rate_limit_delay - time_since_last
            time.sleep(sleep_time)
        
        self.last_request_time = time.time()
    
    def get_stock_data(self, symbol: str, period: str = '300d', interval: str = '1d') -> Optional[pd.DataFrame]:
        """
        Get stock OHLCV data with aggressive caching
        Hole Aktien-OHLCV-Daten mit aggressivem Caching
        
        Strategy / Strategie:
        1. Check cache (Memory → Redis → Database) / Prüfe Cache
        2. If not found, fetch from yfinance / Falls nicht gefunden, von yfinance abrufen
        3. Store in all cache layers / In allen Cache-Ebenen speichern
        
        Args:
            symbol: Stock symbol / Aktiensymbol
            period: Data period (e.g., '300d', '1y') / Datenperiode
            interval: Data interval (e.g., '1d', '1h') / Datenintervall
        
        Returns:
            DataFrame with OHLCV data or None
        """
        # Ensure symbol has correct suffix / Stelle sicher dass Symbol korrektes Suffix hat
        symbol = self.market_data.add_ticker_suffix(symbol, self.market_key)
        
        # Try cache first / Versuche zuerst Cache
        days = self._parse_period_to_days(period)
        cached_data = self.cache.get_ohlcv(symbol, days)
        
        if cached_data is not None and not cached_data.empty:
            self.cache_hits += 1
            self.logger.debug(f"Cache HIT for {symbol}")
            return cached_data
        
        # Cache miss - fetch from yfinance / Cache-Miss - von yfinance abrufen
        self.cache_misses += 1
        self.logger.info(f"Cache MISS for {symbol} - fetching from yfinance")
        self.logger.info(f"Cache-Fehlschlag für {symbol} - von yfinance abrufen")
        
        # Rate limiting / Rate-Limiting
        self._wait_for_rate_limit()
        
        try:
            # Download data / Daten herunterladen
            ticker = yf.Ticker(symbol)
            data = ticker.history(period=period, interval=interval)
            
            self.api_calls += 1
            
            if data.empty:
                self.logger.warning(f"No data returned for {symbol}")
                self.logger.warning(f"Keine Daten für {symbol} zurückgegeben")
                return None
            
            # Add market metadata / Markt-Metadaten hinzufügen
            data['symbol'] = symbol
            data['market'] = self.market_key
            data.reset_index(inplace=True)
            
            # Rename columns for consistency / Spalten umbenennen für Konsistenz
            if 'Date' in data.columns:
                data.rename(columns={'Date': 'date'}, inplace=True)
            
            # Standardize column names / Spaltennamen standardisieren
            data.columns = [col.lower() for col in data.columns]
            
            # Save to cache and database / In Cache und Datenbank speichern
            self.cache.save_ohlcv(symbol, data)
            
            self.logger.info(f"Successfully fetched and cached {len(data)} rows for {symbol}")
            self.logger.info(f"Erfolgreich {len(data)} Zeilen für {symbol} abgerufen und gecacht")
            
            return data
            
        except Exception as e:
            self.logger.error(f"Error fetching {symbol}: {str(e)}")
            self.logger.error(f"Fehler beim Abrufen von {symbol}: {str(e)}")
            return None
    
    def _parse_period_to_days(self, period: str) -> int:
        """
        Convert period string to number of days
        Konvertiere Perioden-String in Anzahl Tage
        
        Args:
            period: Period string (e.g., '300d', '1y') / Perioden-String
        
        Returns:
            Number of days / Anzahl Tage
        """
        try:
            if 'd' in period:
                return int(period.replace('d', ''))
            elif 'y' in period:
                return int(period.replace('y', '')) * 365
            elif 'mo' in period:
                return int(period.replace('mo', '')) * 30
            elif 'wk' in period:
                return int(period.replace('wk', '')) * 7
            else:
                return 300  # Default
        except:
            return 300
    
    def get_multiple_stocks(self, symbols: List[str], period: str = '300d', 
                           interval: str = '1d', parallel: bool = True) -> Dict[str, pd.DataFrame]:
        """
        Fetch multiple stocks efficiently
        Rufe mehrere Aktien effizient ab
        
        Args:
            symbols: List of stock symbols / Liste von Aktiensymbolen
            period: Data period / Datenperiode
            interval: Data interval / Datenintervall
            parallel: Use parallel fetching / Verwende paralleles Abrufen
        
        Returns:
            Dictionary mapping symbol to DataFrame / Dictionary von Symbol zu DataFrame
        """
        results = {}
        
        if parallel:
            # Parallel fetching for speed / Paralleles Abrufen für Geschwindigkeit
            with ThreadPoolExecutor(max_workers=10) as executor:
                future_to_symbol = {
                    executor.submit(self.get_stock_data, symbol, period, interval): symbol
                    for symbol in symbols
                }
                
                for future in as_completed(future_to_symbol):
                    symbol = future_to_symbol[future]
                    try:
                        data = future.result()
                        if data is not None:
                            results[symbol] = data
                    except Exception as e:
                        self.logger.error(f"Error processing {symbol}: {str(e)}")
        else:
            # Sequential fetching / Sequentielles Abrufen
            for symbol in symbols:
                data = self.get_stock_data(symbol, period, interval)
                if data is not None:
                    results[symbol] = data
        
        self.logger.info(f"Fetched {len(results)}/{len(symbols)} stocks successfully")
        self.logger.info(f"{len(results)}/{len(symbols)} Aktien erfolgreich abgerufen")
        
        return results
    
    async def fetch_stocks_async(self, symbols: List[str], period: str = '300d',
                                 interval: str = '1d') -> Dict[str, pd.DataFrame]:
        """
        Fetch multiple stocks asynchronously (fastest method)
        Rufe mehrere Aktien asynchron ab (schnellste Methode)
        
        Args:
            symbols: List of stock symbols / Liste von Aktiensymbolen
            period: Data period / Datenperiode
            interval: Data interval / Datenintervall
        
        Returns:
            Dictionary mapping symbol to DataFrame
        """
        results = {}
        
        # Create tasks for all symbols / Erstelle Tasks für alle Symbole
        tasks = []
        for symbol in symbols:
            task = asyncio.create_task(self._fetch_single_async(symbol, period, interval))
            tasks.append((symbol, task))
        
        # Gather all results / Sammle alle Ergebnisse
        for symbol, task in tasks:
            try:
                data = await task
                if data is not None:
                    results[symbol] = data
            except Exception as e:
                self.logger.error(f"Async error for {symbol}: {str(e)}")
        
        return results
    
    async def _fetch_single_async(self, symbol: str, period: str, interval: str) -> Optional[pd.DataFrame]:
        """
        Async helper for single stock fetch
        Async-Helfer für einzelnen Aktienabruf
        """
        # Run sync function in executor / Führe sync-Funktion in Executor aus
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, self.get_stock_data, symbol, period, interval)
    
    def get_index_constituents(self, index_symbol: Optional[str] = None) -> List[str]:
        """
        Get constituents of a market index
        Hole Bestandteile eines Marktindex
        
        Args:
            index_symbol: Index symbol (e.g., '^GDAXI') / Index-Symbol
                         If None, returns top stocks / Falls None, gibt Top-Aktien zurück
        
        Returns:
            List of stock symbols / Liste von Aktiensymbolen
        """
        if index_symbol is None:
            # Return top stocks as default / Gebe Top-Aktien als Standard zurück
            return self.market_data.get_top_stocks(self.market_key)
        
        # TODO: Implement index constituent fetching from external sources
        # For now, return top stocks / Vorerst Top-Aktien zurückgeben
        return self.market_data.get_top_stocks(self.market_key)
    
    def warm_cache(self, num_stocks: int = 100):
        """
        Pre-load top stocks into cache (run at market open)
        Lade Top-Aktien vorab in Cache (ausführen bei Markteröffnung)
        
        Args:
            num_stocks: Number of stocks to warm / Anzahl zu erwärmender Aktien
        """
        self.logger.info(f"Starting cache warming for top {num_stocks} stocks...")
        self.logger.info(f"Starte Cache-Erwärmung für Top-{num_stocks} Aktien...")
        
        top_stocks = self.market_data.get_top_stocks(self.market_key, limit=num_stocks)
        
        start_time = time.time()
        results = self.get_multiple_stocks(top_stocks, parallel=True)
        elapsed = time.time() - start_time
        
        self.logger.info(f"Cache warming complete: {len(results)}/{num_stocks} stocks in {elapsed:.2f}s")
        self.logger.info(f"Cache-Erwärmung abgeschlossen: {len(results)}/{num_stocks} Aktien in {elapsed:.2f}s")
    
    def get_latest_price(self, symbol: str) -> Optional[float]:
        """
        Get latest price for a stock
        Hole aktuellen Preis für eine Aktie
        
        Args:
            symbol: Stock symbol / Aktiensymbol
        
        Returns:
            Latest close price or None / Letzter Schlusskurs oder None
        """
        data = self.get_stock_data(symbol, period='5d', interval='1d')
        if data is not None and not data.empty:
            return float(data['close'].iloc[-1])
        return None
    
    def get_intraday_data(self, symbol: str, interval: str = '5m') -> Optional[pd.DataFrame]:
        """
        Get intraday data for a stock
        Hole Intraday-Daten für eine Aktie
        
        Args:
            symbol: Stock symbol / Aktiensymbol
            interval: Interval ('1m', '5m', '15m', '30m', '1h') / Intervall
        
        Returns:
            DataFrame with intraday data or None
        """
        # Shorter TTL for intraday data / Kürzere TTL für Intraday-Daten
        return self.get_stock_data(symbol, period='1d', interval=interval)
    
    def get_stock_info(self, symbol: str) -> Optional[Dict]:
        """
        Get stock metadata and info
        Hole Aktien-Metadaten und Informationen
        
        Args:
            symbol: Stock symbol / Aktiensymbol
        
        Returns:
            Dictionary with stock info or None
        """
        symbol = self.market_data.add_ticker_suffix(symbol, self.market_key)
        
        try:
            ticker = yf.Ticker(symbol)
            info = ticker.info
            
            # Extract relevant info / Extrahiere relevante Informationen
            stock_info = {
                'symbol': symbol,
                'name': info.get('longName', ''),
                'sector': info.get('sector', ''),
                'industry': info.get('industry', ''),
                'market_cap': info.get('marketCap', 0),
                'currency': info.get('currency', ''),
                'exchange': info.get('exchange', ''),
                'market': self.market_key
            }
            
            # Save to database / In Datenbank speichern
            self._save_stock_metadata(stock_info)
            
            return stock_info
            
        except Exception as e:
            self.logger.error(f"Error fetching info for {symbol}: {str(e)}")
            return None
    
    def _save_stock_metadata(self, info: Dict):
        """
        Save stock metadata to database
        Speichere Aktien-Metadaten in Datenbank
        
        Args:
            info: Stock information dictionary / Aktieninformations-Dictionary
        """
        if not self.db_manager.sqlite_connected:
            return
        
        try:
            cursor = self.db_manager.sqlite_conn.cursor()
            cursor.execute('''
                INSERT OR REPLACE INTO stock_metadata 
                (symbol, name, sector, industry, market_cap, market, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (
                info['symbol'],
                info.get('name', ''),
                info.get('sector', ''),
                info.get('industry', ''),
                info.get('market_cap', 0),
                info['market'],
                datetime.now()
            ))
            self.db_manager.sqlite_conn.commit()
        except Exception as e:
            self.logger.error(f"Error saving metadata: {str(e)}")
    
    def get_performance_stats(self) -> Dict:
        """
        Get fetcher performance statistics
        Hole Fetcher-Performance-Statistiken
        
        Returns:
            Dictionary with statistics / Dictionary mit Statistiken
        """
        total_requests = self.cache_hits + self.cache_misses
        hit_rate = (self.cache_hits / total_requests * 100) if total_requests > 0 else 0
        
        stats = {
            'cache_hits': self.cache_hits,
            'cache_misses': self.cache_misses,
            'cache_hit_rate': hit_rate,
            'api_calls': self.api_calls,
            'market': self.market_key,
            'market_name': self.market_config['name']
        }
        
        return stats
    
    def reset_performance_stats(self):
        """Reset performance counters / Setze Performance-Zähler zurück"""
        self.cache_hits = 0
        self.cache_misses = 0
        self.api_calls = 0


class MultiMarketFetcher:
    """
    Unified fetcher for multiple markets
    Einheitlicher Fetcher für mehrere Märkte
    """

    def __init__(self):
        """Initialize multi-market fetcher / Initialisiere Multi-Markt-Fetcher"""
        self.fetchers = {}
        self.market_data = get_market_data()
        self.logger = logging.getLogger('MultiMarketFetcher')
    
    def get_fetcher(self, market_key: str) -> MarketFetcher:
        """
        Get or create fetcher for market
        Hole oder erstelle Fetcher für Markt
        
        Args:
            market_key: Market identifier
        
        Returns:
            MarketFetcher instance
        """
        if market_key not in self.fetchers:
            self.fetchers[market_key] = MarketFetcher(market_key)
        return self.fetchers[market_key]
    
    def get_stock_from_any_market(self, symbol: str, period: str = '300d') -> Optional[pd.DataFrame]:
        """
        Automatically detect market and fetch stock data
        Erkenne automatisch Markt und rufe Aktiendaten ab
        
        Args:
            symbol: Stock symbol / Aktiensymbol
            period: Data period / Datenperiode
        
        Returns:
            DataFrame with data or None
        """
        # Detect market / Erkenne Markt
        market_key = self.market_data.detect_market_from_symbol(symbol)
        
        # Get appropriate fetcher / Hole passenden Fetcher
        fetcher = self.get_fetcher(market_key)
        
        return fetcher.get_stock_data(symbol, period)
    
    def get_all_market_stats(self) -> Dict[str, Dict]:
        """
        Get performance stats for all markets
        Hole Performance-Statistiken für alle Märkte
        
        Returns:
            Dictionary with stats per market / Dictionary mit Statistiken pro Markt
        """
        stats = {}
        for market_key, fetcher in self.fetchers.items():
            stats[market_key] = fetcher.get_performance_stats()
        return stats


# Singleton instances / Singleton-Instanzen
_multi_market_fetcher_instance = None

def get_multi_market_fetcher() -> MultiMarketFetcher:
    """
    Get singleton multi-market fetcher
    Hole Singleton-Multi-Markt-Fetcher
    
    Returns:
        MultiMarketFetcher instance
    """
    global _multi_market_fetcher_instance
    if _multi_market_fetcher_instance is None:
        _multi_market_fetcher_instance = MultiMarketFetcher()
    return _multi_market_fetcher_instance
