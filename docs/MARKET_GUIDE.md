# Multi-Market Guide / Multi-Markt-Anleitung

## English Version

### Supported Markets

Screenipy now supports three major stock markets:

1. **German Market (XETRA)**
   - Exchange: Frankfurt Stock Exchange
   - Indices: DAX, MDAX, SDAX, TecDAX
   - Ticker Suffix: `.DE`
   - Currency: EUR
   - Trading Hours: 09:00 - 17:30 CET
   - Examples: SAP.DE, SIE.DE, BMW.DE

2. **US Market (NYSE/NASDAQ)**
   - Exchange: New York Stock Exchange, NASDAQ
   - Indices: S&P 500, NASDAQ 100, Dow Jones, Russell 2000
   - Ticker Suffix: None
   - Currency: USD
   - Trading Hours: 09:30 - 16:00 EST
   - Examples: AAPL, MSFT, GOOGL, TSLA

3. **Canadian Market (TSX)**
   - Exchange: Toronto Stock Exchange
   - Indices: S&P/TSX Composite, S&P/TSX 60
   - Ticker Suffix: `.TO`
   - Currency: CAD
   - Trading Hours: 09:30 - 16:00 EST
   - Examples: SHOP.TO, TD.TO, RY.TO

---

## Ticker Format Guide

### German Stocks
- **Format**: `SYMBOL.DE`
- **Examples**:
  - SAP.DE (SAP SE)
  - SIE.DE (Siemens AG)
  - VOW3.DE (Volkswagen AG)
  - BMW.DE (Bayerische Motoren Werke AG)
  - ALV.DE (Allianz SE)

### US Stocks
- **Format**: `SYMBOL` (no suffix)
- **Examples**:
  - AAPL (Apple Inc.)
  - MSFT (Microsoft Corporation)
  - GOOGL (Alphabet Inc.)
  - TSLA (Tesla Inc.)
  - AMZN (Amazon.com Inc.)

### Canadian Stocks
- **Format**: `SYMBOL.TO`
- **Examples**:
  - SHOP.TO (Shopify Inc.)
  - TD.TO (Toronto-Dominion Bank)
  - RY.TO (Royal Bank of Canada)
  - ENB.TO (Enbridge Inc.)
  - CNQ.TO (Canadian Natural Resources)

---

## Using Screenipy with Different Markets

### Command Line Interface

```bash
# Scan German market
python screenipy.py --market german

# Scan US market
python screenipy.py --market us

# Scan Canadian market
python screenipy.py --market canadian

# Scan specific stocks
python screenipy.py --market german --symbols SAP.DE SIE.DE BMW.DE
```

### Interactive Menu

When running Screenipy without arguments, you'll see:

```
1. Select Market
   a) German Market (XETRA)
   b) US Market (NYSE/NASDAQ)
   c) Canadian Market (TSX)

2. Select Screening Strategy
   ...
```

### Python API

```python
from src.classes.MarketFetcher import MarketFetcher
from src.classes.MarketData import get_market_data

# Initialize market data
market_data = get_market_data()

# Get German market info
german_info = market_data.get_market_info('german')
print(f"Market: {german_info['name']}")
print(f"Trading Hours: {german_info['market_open']} - {german_info['market_close']}")

# Fetch German stocks
german_fetcher = MarketFetcher('german')
top_german_stocks = market_data.get_top_stocks('german', limit=10)
data = german_fetcher.get_multiple_stocks(top_german_stocks)

print(f"Fetched {len(data)} German stocks")
```

---

## Market-Specific Configuration

Edit `src/config/markets.json` to customize:

```json
{
  "german": {
    "name": "German Market",
    "timezone": "Europe/Berlin",
    "market_open": "09:00",
    "market_close": "17:30",
    "top_stocks": [
      "SAP.DE",
      "SIE.DE",
      "... add your favorites ..."
    ]
  }
}
```

---

## Market Hours and Timezone Handling

Screenipy automatically handles timezone conversions:

```python
from src.classes.MarketData import get_market_data
from datetime import datetime

market_data = get_market_data()

# Check if German market is open
is_open = market_data.is_market_open('german')
print(f"German market is {'open' if is_open else 'closed'}")

# Get market timezone
tz = market_data.get_timezone('german')
current_time = datetime.now(tz)
print(f"Current time in Frankfurt: {current_time}")

# Get market hours
open_time, close_time = market_data.get_market_hours('german')
print(f"Market hours: {open_time} - {close_time}")
```

---

## Adding Custom Stock Lists

### Method 1: Edit Configuration File

Edit `src/config/markets.json`:

```json
{
  "german": {
    "top_stocks": [
      "SAP.DE",
      "SIE.DE",
      "YOUR_CUSTOM_STOCK.DE"
    ]
  }
}
```

### Method 2: Programmatically

```python
from src.classes.MarketData import get_market_data

market_data = get_market_data()

# Add custom stock to German market
german_config = market_data.MARKETS['german']
german_config['top_stocks'].append('YOUR_STOCK.DE')

# Save configuration
market_data.save_config()
```

---

## Performance Optimization by Market

### Cache Warming Strategy

```python
from src.classes.MarketFetcher import MarketFetcher

# Warm cache for German market at market open (09:00 CET)
german_fetcher = MarketFetcher('german')
german_fetcher.warm_cache(num_stocks=50)  # Pre-load top 50 stocks

# Warm cache for US market at market open (09:30 EST)
us_fetcher = MarketFetcher('us')
us_fetcher.warm_cache(num_stocks=100)  # Pre-load top 100 stocks
```

### Market-Specific TTL

Edit `src/config/database.ini`:

```ini
[cache]
ohlcv_ttl_hours = 24        # Daily data cached for 24 hours
indicators_ttl_hours = 6    # Indicators cached for 6 hours
patterns_ttl_hours = 12     # Patterns cached for 12 hours
```

---

## Index Screening

### Scan Entire Index

```python
from src.classes.MarketFetcher import MarketFetcher
from src.classes.MarketData import get_market_data

market_data = get_market_data()

# Get DAX constituents
dax_indices = market_data.get_indices('german')
print(f"Available indices: {list(dax_indices.keys())}")

# Scan all stocks in German market
german_fetcher = MarketFetcher('german')
all_stocks = market_data.get_top_stocks('german')
results = german_fetcher.get_multiple_stocks(all_stocks)
```

---

## Currency Considerations

Each market uses its own currency:
- **German Market**: EUR (Euro)
- **US Market**: USD (US Dollar)
- **Canadian Market**: CAD (Canadian Dollar)

When comparing stocks across markets, consider currency conversion:

```python
from src.classes.MarketData import get_market_data

market_data = get_market_data()

# Get currency for each market
german_currency = market_data.get_currency('german')   # EUR
us_currency = market_data.get_currency('us')           # USD
canadian_currency = market_data.get_currency('canadian')  # CAD

print(f"German: {german_currency}, US: {us_currency}, Canadian: {canadian_currency}")
```

---

## Troubleshooting

### Issue: Ticker Symbol Not Found

**German Stocks:**
- Ensure you use `.DE` suffix
- Check if stock is listed on XETRA
- Try alternative ticker on Frankfurt exchange

**US Stocks:**
- Use ticker without suffix
- Verify ticker on NYSE/NASDAQ
- Check for ticker changes (company mergers)

**Canadian Stocks:**
- Ensure you use `.TO` suffix
- Verify listing on TSX

### Issue: Market Hours Not Detected

```python
# Force market check
from src.classes.MarketData import get_market_data
from datetime import datetime

market_data = get_market_data()

# Check specific time
check_time = datetime(2026, 1, 22, 10, 30)  # 10:30 AM
is_open = market_data.is_market_open('german', check_time)
print(f"Market was {'open' if is_open else 'closed'} at {check_time}")
```

---

## Deutsche Version

### Unterstützte Märkte

Screenipy unterstützt jetzt drei große Aktienmärkte:

1. **Deutscher Markt (XETRA)**
   - Börse: Frankfurter Wertpapierbörse
   - Indizes: DAX, MDAX, SDAX, TecDAX
   - Ticker-Suffix: `.DE`
   - Währung: EUR
   - Handelszeiten: 09:00 - 17:30 MEZ
   - Beispiele: SAP.DE, SIE.DE, BMW.DE

2. **US-Markt (NYSE/NASDAQ)**
   - Börse: New York Stock Exchange, NASDAQ
   - Indizes: S&P 500, NASDAQ 100, Dow Jones, Russell 2000
   - Ticker-Suffix: Keins
   - Währung: USD
   - Handelszeiten: 09:30 - 16:00 EST
   - Beispiele: AAPL, MSFT, GOOGL, TSLA

3. **Kanadischer Markt (TSX)**
   - Börse: Toronto Stock Exchange
   - Indizes: S&P/TSX Composite, S&P/TSX 60
   - Ticker-Suffix: `.TO`
   - Währung: CAD
   - Handelszeiten: 09:30 - 16:00 EST
   - Beispiele: SHOP.TO, TD.TO, RY.TO

---

## Ticker-Format-Anleitung

### Deutsche Aktien
- **Format**: `SYMBOL.DE`
- **Beispiele**:
  - SAP.DE (SAP SE)
  - SIE.DE (Siemens AG)
  - VOW3.DE (Volkswagen AG)
  - BMW.DE (Bayerische Motoren Werke AG)
  - ALV.DE (Allianz SE)

### US-Aktien
- **Format**: `SYMBOL` (kein Suffix)
- **Beispiele**:
  - AAPL (Apple Inc.)
  - MSFT (Microsoft Corporation)
  - GOOGL (Alphabet Inc.)
  - TSLA (Tesla Inc.)
  - AMZN (Amazon.com Inc.)

### Kanadische Aktien
- **Format**: `SYMBOL.TO`
- **Beispiele**:
  - SHOP.TO (Shopify Inc.)
  - TD.TO (Toronto-Dominion Bank)
  - RY.TO (Royal Bank of Canada)
  - ENB.TO (Enbridge Inc.)
  - CNQ.TO (Canadian Natural Resources)

---

## Screenipy mit verschiedenen Märkten verwenden

### Kommandozeile

```bash
# Deutschen Markt scannen
python screenipy.py --market german

# US-Markt scannen
python screenipy.py --market us

# Kanadischen Markt scannen
python screenipy.py --market canadian

# Bestimmte Aktien scannen
python screenipy.py --market german --symbols SAP.DE SIE.DE BMW.DE
```

### Interaktives Menü

Beim Ausführen von Screenipy ohne Argumente sehen Sie:

```
1. Markt auswählen
   a) Deutscher Markt (XETRA)
   b) US-Markt (NYSE/NASDAQ)
   c) Kanadischer Markt (TSX)

2. Screening-Strategie auswählen
   ...
```

---

## Markt-spezifische Konfiguration

Bearbeiten Sie `src/config/markets.json` zur Anpassung:

```json
{
  "german": {
    "name": "Deutscher Markt",
    "timezone": "Europe/Berlin",
    "market_open": "09:00",
    "market_close": "17:30",
    "top_stocks": [
      "SAP.DE",
      "SIE.DE",
      "... Ihre Favoriten hinzufügen ..."
    ]
  }
}
```

---

## Fehlerbehebung

### Problem: Ticker-Symbol nicht gefunden

**Deutsche Aktien:**
- Stellen Sie sicher, dass Sie das `.DE`-Suffix verwenden
- Prüfen Sie, ob die Aktie an der XETRA gelistet ist
- Versuchen Sie alternativen Ticker an der Frankfurter Börse

**US-Aktien:**
- Verwenden Sie Ticker ohne Suffix
- Verifizieren Sie Ticker an NYSE/NASDAQ
- Prüfen Sie auf Ticker-Änderungen (Unternehmensfusionen)

**Kanadische Aktien:**
- Stellen Sie sicher, dass Sie das `.TO`-Suffix verwenden
- Verifizieren Sie Notierung an der TSX
