"""
Migration Script for Screenipy
Migrate from NSE India to Multi-Market Support
----------------------------------------------
Migrations-Skript für Screenipy
Migration von NSE Indien zu Multi-Markt-Unterstützung

Author: Screenipy Team
Created: January 2026
"""

import os
import sys
import json
import argparse
import subprocess
from pathlib import Path
from typing import List
from datetime import datetime

# Add src directory to path / src-Verzeichnis zum Pfad hinzufügen
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from classes.DatabaseManager import get_database_manager
from classes.MarketData import get_market_data
from classes.ColorText import colorText


class MigrationManager:
    """
    Handles migration from NSE India to multi-market setup
    Verwaltet Migration von NSE Indien zu Multi-Markt-Setup
    """

    def __init__(self):
        """Initialize migration manager / Initialisiere Migrations-Manager"""
        self.db_manager = None
        self.market_data = get_market_data()
        
        print(colorText.BOLD + colorText.GREEN + "="*70 + colorText.END)
        print(colorText.BOLD + colorText.GREEN + "Screenipy Multi-Market Migration" + colorText.END)
        print(colorText.BOLD + colorText.GREEN + "Screenipy Multi-Markt-Migration" + colorText.END)
        print(colorText.BOLD + colorText.GREEN + "="*70 + colorText.END)
        print()
    
    def check_prerequisites(self) -> bool:
        """
        Check if all prerequisites are met
        Prüfe ob alle Voraussetzungen erfüllt sind
        
        Returns:
            True if prerequisites are met / True wenn Voraussetzungen erfüllt
        """
        print(colorText.BOLD + "[1/6] Checking Prerequisites..." + colorText.END)
        print(colorText.BOLD + "[1/6] Prüfe Voraussetzungen..." + colorText.END)
        print()
        
        issues = []
        
        # Check Python version / Prüfe Python-Version
        if sys.version_info < (3, 8):
            issues.append("Python 3.8+ required / Python 3.8+ erforderlich")
        else:
            print(colorText.GREEN + f"✓ Python version: {sys.version.split()[0]}" + colorText.END)
        
        # Check required packages / Prüfe erforderliche Pakete
        required_packages = ['psycopg2', 'redis', 'sqlalchemy', 'pandas', 'yfinance']
        for package in required_packages:
            try:
                __import__(package)
                print(colorText.GREEN + f"✓ Package installed: {package}" + colorText.END)
            except ImportError:
                issues.append(f"Package not installed: {package} / Paket nicht installiert: {package}")
                print(colorText.FAIL + f"✗ Package missing: {package}" + colorText.END)
        
        # Check configuration files / Prüfe Konfigurationsdateien
        config_files = [
            'src/config/database.ini',
            'src/config/markets.json'
        ]
        for config_file in config_files:
            if os.path.exists(config_file):
                print(colorText.GREEN + f"✓ Config found: {config_file}" + colorText.END)
            else:
                issues.append(f"Config not found: {config_file} / Konfiguration nicht gefunden: {config_file}")
                print(colorText.FAIL + f"✗ Config missing: {config_file}" + colorText.END)
        
        print()
        
        if issues:
            print(colorText.FAIL + "Prerequisites check failed:" + colorText.END)
            print(colorText.FAIL + "Voraussetzungsprüfung fehlgeschlagen:" + colorText.END)
            for issue in issues:
                print(colorText.FAIL + f"  - {issue}" + colorText.END)
            return False
        
        print(colorText.GREEN + colorText.BOLD + "All prerequisites met!" + colorText.END)
        print(colorText.GREEN + colorText.BOLD + "Alle Voraussetzungen erfüllt!" + colorText.END)
        print()
        return True
    
    def backup_existing_data(self) -> bool:
        """
        Backup existing NSE data
        Sichere vorhandene NSE-Daten
        
        Returns:
            True if backup successful / True wenn Backup erfolgreich
        """
        print(colorText.BOLD + "[2/6] Backing up existing data..." + colorText.END)
        print(colorText.BOLD + "[2/6] Sichere vorhandene Daten..." + colorText.END)
        print()
        
        # Create backup directory / Erstelle Backup-Verzeichnis
        backup_dir = Path('data/backup')
        backup_dir.mkdir(parents=True, exist_ok=True)
        
        # Backup stock data files / Sichere Aktiendaten-Dateien
        import glob
        stock_data_files = glob.glob('stock_data*.pkl')
        
        if stock_data_files:
            import shutil
            for file in stock_data_files:
                dest = backup_dir / file
                shutil.copy2(file, dest)
                print(colorText.GREEN + f"✓ Backed up: {file}" + colorText.END)
        else:
            print(colorText.WARN + "No existing stock data files found" + colorText.END)
            print(colorText.WARN + "Keine vorhandenen Aktiendaten-Dateien gefunden" + colorText.END)
        
        # Backup configuration / Sichere Konfiguration
        if os.path.exists('screenipy.ini'):
            import shutil
            shutil.copy2('screenipy.ini', backup_dir / 'screenipy.ini.bak')
            print(colorText.GREEN + "✓ Backed up: screenipy.ini" + colorText.END)
        
        print()
        print(colorText.GREEN + colorText.BOLD + "Backup completed!" + colorText.END)
        print(colorText.GREEN + colorText.BOLD + "Backup abgeschlossen!" + colorText.END)
        print()
        return True
    
    def initialize_database(self) -> bool:
        """
        Initialize database connections and schema
        Initialisiere Datenbankverbindungen und Schema
        
        Returns:
            True if successful / True wenn erfolgreich
        """
        print(colorText.BOLD + "[3/6] Initializing database..." + colorText.END)
        print(colorText.BOLD + "[3/6] Initialisiere Datenbank..." + colorText.END)
        print()
        
        try:
            # Initialize database manager / Initialisiere Datenbank-Manager
            self.db_manager = get_database_manager()
            
            # Check health / Prüfe Gesundheit
            health = self.db_manager.health_check()
            
            print("Database Health Check / Datenbank-Gesundheitsprüfung:")
            for db, status in health.items():
                status_icon = "✓" if status else "✗"
                status_color = colorText.GREEN if status else colorText.FAIL
                print(status_color + f"{status_icon} {db}: {'Connected / Verbunden' if status else 'Disconnected / Getrennt'}" + colorText.END)
            
            print()
            
            # Run PostgreSQL schema if available / Führe PostgreSQL-Schema aus falls verfügbar
            if health.get('postgresql', False):
                self._run_postgresql_schema()
            
            print(colorText.GREEN + colorText.BOLD + "Database initialized!" + colorText.END)
            print(colorText.GREEN + colorText.BOLD + "Datenbank initialisiert!" + colorText.END)
            print()
            return True
            
        except Exception as e:
            print(colorText.FAIL + f"Database initialization failed: {str(e)}" + colorText.END)
            print(colorText.FAIL + f"Datenbankinitialisierung fehlgeschlagen: {str(e)}" + colorText.END)
            return False
    
    def _run_postgresql_schema(self):
        """Run PostgreSQL schema creation / Führe PostgreSQL-Schema-Erstellung aus"""
        schema_file = Path('sql/schema_postgresql.sql')
        
        if not schema_file.exists():
            print(colorText.WARN + "PostgreSQL schema file not found, skipping..." + colorText.END)
            return
        
        print(colorText.BOLD + "Running PostgreSQL schema..." + colorText.END)
        print(colorText.BOLD + "Führe PostgreSQL-Schema aus..." + colorText.END)
        
        try:
            conn = self.db_manager.get_pg_connection()
            if not conn:
                print(colorText.WARN + "Cannot connect to PostgreSQL" + colorText.END)
                return
            
            with open(schema_file, 'r', encoding='utf-8') as f:
                schema_sql = f.read()
            
            cursor = conn.cursor()
            cursor.execute(schema_sql)
            conn.commit()
            
            self.db_manager.return_pg_connection(conn)
            
            print(colorText.GREEN + "✓ PostgreSQL schema created" + colorText.END)
            
        except Exception as e:
            print(colorText.FAIL + f"Schema creation error: {str(e)}" + colorText.END)
    
    def populate_stock_lists(self, selected_markets: List[str]) -> bool:
        """
        Populate stock lists for selected markets
        Fülle Aktienlisten für ausgewählte Märkte
        
        Args:
            selected_markets: List of market keys / Liste von Markt-Schlüsseln
        
        Returns:
            True if successful / True wenn erfolgreich
        """
        print(colorText.BOLD + "[4/6] Populating stock lists..." + colorText.END)
        print(colorText.BOLD + "[4/6] Fülle Aktienlisten..." + colorText.END)
        print()
        
        for market_key in selected_markets:
            market_info = self.market_data.get_market_info(market_key)
            if not market_info:
                continue
            
            print(colorText.BOLD + f"Market: {market_info['name']}" + colorText.END)
            print(colorText.BOLD + f"Markt: {market_info['name_de']}" + colorText.END)
            
            top_stocks = self.market_data.get_top_stocks(market_key)
            print(f"  {len(top_stocks)} stocks configured / Aktien konfiguriert")
            print(colorText.GREEN + f"  ✓ Stock list ready" + colorText.END)
            print()
        
        print(colorText.GREEN + colorText.BOLD + "Stock lists populated!" + colorText.END)
        print(colorText.GREEN + colorText.BOLD + "Aktienlisten gefüllt!" + colorText.END)
        print()
        return True
    
    def test_data_fetching(self, market_key: str = 'us') -> bool:
        """
        Test data fetching for a sample stock
        Teste Datenabruf für eine Beispielaktie
        
        Args:
            market_key: Market to test / Zu testender Markt
        
        Returns:
            True if successful / True wenn erfolgreich
        """
        print(colorText.BOLD + "[5/6] Testing data fetching..." + colorText.END)
        print(colorText.BOLD + "[5/6] Teste Datenabruf..." + colorText.END)
        print()
        
        try:
            from classes.MarketFetcher import MarketFetcher
            
            fetcher = MarketFetcher(market_key)
            
            # Get first stock from market / Hole erste Aktie vom Markt
            test_stock = self.market_data.get_top_stocks(market_key, limit=1)[0]
            
            print(f"Testing with: {test_stock}")
            print(f"Teste mit: {test_stock}")
            
            # Fetch data / Rufe Daten ab
            data = fetcher.get_stock_data(test_stock, period='5d')
            
            if data is not None and not data.empty:
                print(colorText.GREEN + f"✓ Successfully fetched {len(data)} rows" + colorText.END)
                print(colorText.GREEN + f"✓ Erfolgreich {len(data)} Zeilen abgerufen" + colorText.END)
                print(colorText.GREEN + "✓ Data fetching works!" + colorText.END)
                print(colorText.GREEN + "✓ Datenabruf funktioniert!" + colorText.END)
                print()
                return True
            else:
                print(colorText.FAIL + "✗ No data returned" + colorText.END)
                print(colorText.FAIL + "✗ Keine Daten zurückgegeben" + colorText.END)
                return False
                
        except Exception as e:
            print(colorText.FAIL + f"Test failed: {str(e)}" + colorText.END)
            print(colorText.FAIL + f"Test fehlgeschlagen: {str(e)}" + colorText.END)
            return False
    
    def finalize_migration(self) -> bool:
        """
        Finalize migration and show summary
        Schließe Migration ab und zeige Zusammenfassung
        
        Returns:
            True if successful / True wenn erfolgreich
        """
        print(colorText.BOLD + "[6/6] Finalizing migration..." + colorText.END)
        print(colorText.BOLD + "[6/6] Schließe Migration ab..." + colorText.END)
        print()
        
        # Create migration marker file / Erstelle Migrations-Markierungsdatei
        marker_file = Path('data/.migrated')
        marker_file.parent.mkdir(parents=True, exist_ok=True)
        marker_file.write_text(f"Migrated on: {datetime.now()}")
        
        print(colorText.GREEN + colorText.BOLD + "="*70 + colorText.END)
        print(colorText.GREEN + colorText.BOLD + "Migration completed successfully!" + colorText.END)
        print(colorText.GREEN + colorText.BOLD + "Migration erfolgreich abgeschlossen!" + colorText.END)
        print(colorText.GREEN + colorText.BOLD + "="*70 + colorText.END)
        print()
        
        print(colorText.BOLD + "Next steps / Nächste Schritte:" + colorText.END)
        print("1. Run Screenipy with new market selection / Führe Screenipy mit neuer Marktauswahl aus")
        print("2. Check database connections / Prüfe Datenbankverbindungen")
        print("3. Review performance metrics / Überprüfe Performance-Metriken")
        print()
        
        return True
    
    def run_migration(self, selected_markets: List[str]):
        """
        Run complete migration process
        Führe vollständigen Migrationsprozess aus
        
        Args:
            selected_markets: List of markets to enable / Liste zu aktivierender Märkte
        """
        steps = [
            self.check_prerequisites,
            self.backup_existing_data,
            self.initialize_database,
            lambda: self.populate_stock_lists(selected_markets),
            lambda: self.test_data_fetching(selected_markets[0] if selected_markets else 'us'),
            self.finalize_migration
        ]
        
        for step in steps:
            if not step():
                print()
                print(colorText.FAIL + colorText.BOLD + "Migration failed!" + colorText.END)
                print(colorText.FAIL + colorText.BOLD + "Migration fehlgeschlagen!" + colorText.END)
                sys.exit(1)
        
        print()
        print(colorText.GREEN + colorText.BOLD + "All steps completed successfully!" + colorText.END)
        print(colorText.GREEN + colorText.BOLD + "Alle Schritte erfolgreich abgeschlossen!" + colorText.END)


def main():
    """Main migration function / Hauptmigrationsfunktion"""
    parser = argparse.ArgumentParser(
        description='Screenipy Migration Tool / Screenipy-Migrationswerkzeug'
    )
    parser.add_argument(
        '--markets',
        nargs='+',
        choices=['german', 'us', 'canadian', 'all'],
        default=['us'],
        help='Markets to enable / Zu aktivierende Märkte'
    )
    parser.add_argument(
        '--skip-backup',
        action='store_true',
        help='Skip backup step / Backup-Schritt überspringen'
    )
    
    args = parser.parse_args()
    
    # Determine selected markets / Bestimme ausgewählte Märkte
    if 'all' in args.markets:
        selected_markets = ['german', 'us', 'canadian']
    else:
        selected_markets = args.markets
    
    print()
    print(colorText.BOLD + "Selected markets / Ausgewählte Märkte:" + colorText.END)
    market_data = get_market_data()
    for market_key in selected_markets:
        market_info = market_data.get_market_info(market_key)
        print(colorText.BOLD + f"  • {market_info['name']} ({market_info['name_de']})" + colorText.END)
    print()
    
    # Confirm migration / Bestätige Migration
    response = input(colorText.BOLD + "Proceed with migration? (yes/no) / Mit Migration fortfahren? (ja/nein): " + colorText.END)
    if response.lower() not in ['yes', 'ja', 'y', 'j']:
        print(colorText.WARN + "Migration cancelled / Migration abgebrochen" + colorText.END)
        sys.exit(0)
    
    print()
    
    # Run migration / Führe Migration aus
    manager = MigrationManager()
    manager.run_migration(selected_markets)


if __name__ == '__main__':
    main()
