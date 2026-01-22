"""
Market Data Configuration for Screenipy
Multi-market support: German (XETRA), US (NYSE/NASDAQ), Canadian (TSX)
-----------------------------------------------------------------------
Marktdaten-Konfiguration für Screenipy
Multi-Markt-Unterstützung: Deutschland (XETRA), USA (NYSE/NASDAQ), Kanada (TSX)

Author: Screenipy Team
Created: January 2026
"""

import os
import json
import pytz
from datetime import datetime, time
from typing import Dict, List, Optional, Tuple
import logging


class MarketData:
    """
    Market-specific configurations and utilities
    Marktspezifische Konfigurationen und Hilfsfunktionen
    """

    # Market definitions / Marktdefinitionen
    MARKETS = {
        'german': {
            'name': 'German Market',
            'name_de': 'Deutscher Markt',
            'exchange': 'XETRA',
            'timezone': 'Europe/Berlin',
            'market_open': '09:00',
            'market_close': '17:30',
            'indices': {
                '^GDAXI': 'DAX',
                '^MDAXI': 'MDAX',
                '^SDAXI': 'SDAX',
                '^TECDAX': 'TecDAX'
            },
            'ticker_suffix': '.DE',
            'currency': 'EUR',
            'top_stocks': [
                'SAP.DE', 'SIE.DE', 'ALV.DE', 'DTE.DE', 'VOW3.DE',
                'BAS.DE', 'MBG.DE', 'BAYN.DE', 'BMW.DE', 'MUV2.DE',
                'ADS.DE', 'DAI.DE', 'DBK.DE', 'HEN3.DE', 'IFX.DE',
                'LIN.DE', 'RWE.DE', 'DB1.DE', 'FRE.DE', 'HEI.DE'
            ]
        },
        'us': {
            'name': 'US Market',
            'name_de': 'US-Markt',
            'exchange': 'NYSE/NASDAQ',
            'timezone': 'America/New_York',
            'market_open': '09:30',
            'market_close': '16:00',
            'indices': {
                '^GSPC': 'S&P 500',
                '^IXIC': 'NASDAQ Composite',
                '^DJI': 'Dow Jones Industrial Average',
                '^RUT': 'Russell 2000'
            },
            'ticker_suffix': '',
            'currency': 'USD',
            'top_stocks': [
                'AAPL', 'MSFT', 'GOOGL', 'AMZN', 'NVDA',
                'META', 'TSLA', 'BRK-B', 'JNJ', 'V',
                'WMT', 'JPM', 'PG', 'MA', 'UNH',
                'DIS', 'HD', 'NFLX', 'BAC', 'ADBE',
                'CRM', 'CSCO', 'INTC', 'AMD', 'ORCL'
            ]
        },
        'canadian': {
            'name': 'Canadian Market',
            'name_de': 'Kanadischer Markt',
            'exchange': 'TSX',
            'timezone': 'America/Toronto',
            'market_open': '09:30',
            'market_close': '16:00',
            'indices': {
                '^GSPTSE': 'S&P/TSX Composite',
                '^TX60': 'S&P/TSX 60'
            },
            'ticker_suffix': '.TO',
            'currency': 'CAD',
            'top_stocks': [
                'SHOP.TO', 'TD.TO', 'RY.TO', 'ENB.TO', 'CNQ.TO',
                'BMO.TO', 'BNS.TO', 'CP.TO', 'CNR.TO', 'TRP.TO',
                'SU.TO', 'MFC.TO', 'BCE.TO', 'ABX.TO', 'WCN.TO',
                'BN.TO', 'CM.TO', 'FNV.TO', 'SLF.TO', 'WBMIF.TO'
            ]
        }
    }

    def __init__(self, config_path: Optional[str] = None):
        """
        Initialize market data manager
        Initialisiere Marktdaten-Manager
        
        Args:
            config_path: Path to markets.json / Pfad zu markets.json
        """
        self.config_path = config_path or os.path.join(
            os.path.dirname(__file__), '..', 'config', 'markets.json'
        )
        
        # Setup logging / Logging einrichten
        self.logger = logging.getLogger('MarketData')
        
        # Load custom configurations if available / Lade benutzerdefinierte Konfigurationen
        self.load_custom_config()
    
    def load_custom_config(self):
        """
        Load custom market configurations from JSON
        Lade benutzerdefinierte Marktkonfigurationen aus JSON
        """
        if os.path.exists(self.config_path):
            try:
                with open(self.config_path, 'r', encoding='utf-8') as f:
                    custom_config = json.load(f)
                
                # Merge with default config / Mit Standardkonfiguration zusammenführen
                for market_key, market_data in custom_config.items():
                    if market_key in self.MARKETS:
                        self.MARKETS[market_key].update(market_data)
                    else:
                        self.MARKETS[market_key] = market_data
                
                self.logger.info(f"Loaded custom market config from {self.config_path}")
                self.logger.info(f"Benutzerdefinierte Marktkonfiguration geladen von {self.config_path}")
            except Exception as e:
                self.logger.error(f"Error loading custom config: {str(e)}")
                self.logger.error(f"Fehler beim Laden der benutzerdefinierten Konfiguration: {str(e)}")
    
    def save_config(self):
        """
        Save current market configurations to JSON
        Speichere aktuelle Marktkonfigurationen in JSON
        """
        try:
            os.makedirs(os.path.dirname(self.config_path), exist_ok=True)
            with open(self.config_path, 'w', encoding='utf-8') as f:
                json.dump(self.MARKETS, f, indent=2, ensure_ascii=False)
            
            self.logger.info(f"Saved market config to {self.config_path}")
            self.logger.info(f"Marktkonfiguration gespeichert in {self.config_path}")
        except Exception as e:
            self.logger.error(f"Error saving config: {str(e)}")
    
    def get_market_info(self, market_key: str) -> Optional[Dict]:
        """
        Get market information
        Hole Marktinformationen
        
        Args:
            market_key: Market identifier ('german', 'us', 'canadian')
        
        Returns:
            Market configuration dict or None
        """
        return self.MARKETS.get(market_key)
    
    def get_all_markets(self) -> Dict:
        """
        Get all market configurations
        Hole alle Marktkonfigurationen
        
        Returns:
            Dictionary of all markets / Dictionary aller Märkte
        """
        return self.MARKETS
    
    def get_market_names(self, language: str = 'en') -> List[str]:
        """
        Get list of market names
        Hole Liste der Marktnamen
        
        Args:
            language: 'en' or 'de' / Sprache
        
        Returns:
            List of market names / Liste der Marktnamen
        """
        name_key = 'name_de' if language == 'de' else 'name'
        return [market[name_key] for market in self.MARKETS.values() if name_key in market]
    
    def get_timezone(self, market_key: str) -> pytz.timezone:
        """
        Get market timezone
        Hole Markt-Zeitzone
        
        Args:
            market_key: Market identifier
        
        Returns:
            Timezone object / Zeitzoben-Objekt
        """
        market = self.get_market_info(market_key)
        if market:
            return pytz.timezone(market['timezone'])
        return pytz.UTC
    
    def is_market_open(self, market_key: str, check_time: Optional[datetime] = None) -> bool:
        """
        Check if market is currently open
        Prüfe ob Markt aktuell geöffnet ist
        
        Args:
            market_key: Market identifier
            check_time: Time to check (default: now) / Zu prüfende Zeit
        
        Returns:
            True if market is open / True wenn Markt geöffnet ist
        """
        market = self.get_market_info(market_key)
        if not market:
            return False
        
        # Get current time in market timezone / Hole aktuelle Zeit in Marktzeitzone
        tz = self.get_timezone(market_key)
        if check_time:
            current_time = check_time.astimezone(tz)
        else:
            current_time = datetime.now(tz)
        
        # Check if weekend / Prüfe ob Wochenende
        if current_time.weekday() >= 5:  # Saturday = 5, Sunday = 6
            return False
        
        # Parse market hours / Parse Marktzeiten
        open_time = datetime.strptime(market['market_open'], '%H:%M').time()
        close_time = datetime.strptime(market['market_close'], '%H:%M').time()
        
        # Check if current time is within market hours / Prüfe ob aktuelle Zeit in Marktzeiten
        current_time_only = current_time.time()
        return open_time <= current_time_only <= close_time
    
    def get_market_hours(self, market_key: str) -> Tuple[time, time]:
        """
        Get market opening and closing times
        Hole Marktöffnungs- und -schließzeiten
        
        Args:
            market_key: Market identifier
        
        Returns:
            Tuple of (open_time, close_time) / Tupel aus (Öffnungszeit, Schließzeit)
        """
        market = self.get_market_info(market_key)
        if market:
            open_time = datetime.strptime(market['market_open'], '%H:%M').time()
            close_time = datetime.strptime(market['market_close'], '%H:%M').time()
            return open_time, close_time
        return None, None
    
    def add_ticker_suffix(self, symbol: str, market_key: str) -> str:
        """
        Add market-specific ticker suffix
        Füge marktspezifisches Ticker-Suffix hinzu
        
        Args:
            symbol: Base stock symbol / Basis-Aktiensymbol
            market_key: Market identifier
        
        Returns:
            Symbol with suffix / Symbol mit Suffix
        """
        market = self.get_market_info(market_key)
        if not market:
            return symbol
        
        suffix = market.get('ticker_suffix', '')
        
        # Don't add suffix if already present / Füge Suffix nicht hinzu wenn bereits vorhanden
        if suffix and not symbol.endswith(suffix):
            return f"{symbol}{suffix}"
        
        return symbol
    
    def remove_ticker_suffix(self, symbol: str, market_key: str) -> str:
        """
        Remove market-specific ticker suffix
        Entferne marktspezifisches Ticker-Suffix
        
        Args:
            symbol: Stock symbol with suffix / Aktiensymbol mit Suffix
            market_key: Market identifier
        
        Returns:
            Symbol without suffix / Symbol ohne Suffix
        """
        market = self.get_market_info(market_key)
        if not market:
            return symbol
        
        suffix = market.get('ticker_suffix', '')
        if suffix and symbol.endswith(suffix):
            return symbol[:-len(suffix)]
        
        return symbol
    
    def get_top_stocks(self, market_key: str, limit: Optional[int] = None) -> List[str]:
        """
        Get top stocks for market
        Hole Top-Aktien für Markt
        
        Args:
            market_key: Market identifier
            limit: Maximum number of stocks to return / Maximale Anzahl zurückzugebender Aktien
        
        Returns:
            List of stock symbols / Liste von Aktiensymbolen
        """
        market = self.get_market_info(market_key)
        if not market:
            return []
        
        stocks = market.get('top_stocks', [])
        if limit:
            return stocks[:limit]
        return stocks
    
    def get_indices(self, market_key: str) -> Dict[str, str]:
        """
        Get market indices
        Hole Marktindizes
        
        Args:
            market_key: Market identifier
        
        Returns:
            Dictionary of index symbols and names / Dictionary aus Index-Symbolen und -Namen
        """
        market = self.get_market_info(market_key)
        if market:
            return market.get('indices', {})
        return {}
    
    def detect_market_from_symbol(self, symbol: str) -> Optional[str]:
        """
        Detect market from stock symbol
        Erkenne Markt aus Aktiensymbol
        
        Args:
            symbol: Stock symbol / Aktiensymbol
        
        Returns:
            Market key or None / Markt-Schlüssel oder None
        """
        # Check by suffix / Prüfe nach Suffix
        for market_key, market_info in self.MARKETS.items():
            suffix = market_info.get('ticker_suffix', '')
            if suffix and symbol.endswith(suffix):
                return market_key
        
        # Default to US if no suffix / Standard auf US wenn kein Suffix
        return 'us'
    
    def get_currency(self, market_key: str) -> str:
        """
        Get market currency
        Hole Marktwährung
        
        Args:
            market_key: Market identifier
        
        Returns:
            Currency code / Währungscode
        """
        market = self.get_market_info(market_key)
        if market:
            return market.get('currency', 'USD')
        return 'USD'
    
    def get_market_key_by_name(self, market_name: str, language: str = 'en') -> Optional[str]:
        """
        Get market key by market name
        Hole Markt-Schlüssel nach Marktname
        
        Args:
            market_name: Market name / Marktname
            language: 'en' or 'de'
        
        Returns:
            Market key or None / Markt-Schlüssel oder None
        """
        name_key = 'name_de' if language == 'de' else 'name'
        
        for market_key, market_info in self.MARKETS.items():
            if market_info.get(name_key, '').lower() == market_name.lower():
                return market_key
        
        return None
    
    def validate_symbol_format(self, symbol: str, market_key: str) -> bool:
        """
        Validate if symbol has correct format for market
        Validiere ob Symbol korrektes Format für Markt hat
        
        Args:
            symbol: Stock symbol / Aktiensymbol
            market_key: Market identifier
        
        Returns:
            True if valid / True wenn gültig
        """
        market = self.get_market_info(market_key)
        if not market:
            return False
        
        suffix = market.get('ticker_suffix', '')
        
        # Symbol should end with suffix for non-US markets
        # Symbol sollte mit Suffix enden für Nicht-US-Märkte
        if suffix:
            return symbol.endswith(suffix)
        
        # US symbols should not have suffix / US-Symbole sollten kein Suffix haben
        return '.' not in symbol


# Singleton instance / Singleton-Instanz
_market_data_instance = None

def get_market_data() -> MarketData:
    """
    Get singleton market data instance
    Hole Singleton-Marktdaten-Instanz
    
    Returns:
        MarketData instance / MarketData-Instanz
    """
    global _market_data_instance
    if _market_data_instance is None:
        _market_data_instance = MarketData()
    return _market_data_instance
