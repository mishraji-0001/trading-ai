import yfinance as yf
import pandas as pd
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class DataFetcher:
    def __init__(self, db=None):
        self.db = db

    def fetch_stock_data(self, symbol, period='1mo', interval='1d'):
        try:
            ticker = yf.Ticker(symbol)
            df = ticker.history(period=period, interval=interval)
            if df.empty:
                return None
            df = df.reset_index()
            if self.db:
                self.db.save_prices(symbol, df)
            return df
        except Exception as e:
            logger.error(f"Error fetching data for {symbol}: {e}")
            return None

    def fetch_realtime_price(self, symbol):
        try:
            ticker = yf.Ticker(symbol)
            info = ticker.fast_info
            return {
                'symbol': symbol,
                'price': float(info.get('lastPrice', 0) or info.get('last_price', 0)),
                'previous_close': float(info.get('previousClose', 0) or info.get('previous_close', 0)),
                'market_cap': float(info.get('marketCap', 0) or info.get('market_cap', 0)),
                'currency': 'INR',
                'timestamp': datetime.now().isoformat()
            }
        except Exception as e:
            logger.error(f"Error fetching realtime price for {symbol}: {e}")
            return None

    def fetch_multiple(self, symbols, period='1mo', interval='1d'):
        results = {}
        for symbol in symbols:
            data = self.fetch_stock_data(symbol, period, interval)
            if data is not None:
                results[symbol] = data
        return results

    def fetch_index(self, index_symbol):
        try:
            ticker = yf.Ticker(index_symbol)
            hist = ticker.history(period='5d')
            if hist.empty:
                return None
            latest = hist.iloc[-1]
            prev = hist.iloc[-2] if len(hist) > 1 else latest
            change = float(latest['Close'] - prev['Close'])
            change_pct = (change / float(prev['Close'])) * 100 if prev['Close'] else 0
            return {
                'symbol': index_symbol,
                'name': self._get_index_name(index_symbol),
                'price': float(latest['Close']),
                'change': change,
                'change_pct': change_pct,
                'high': float(latest['High']),
                'low': float(latest['Low']),
                'volume': int(latest['Volume']),
                'timestamp': datetime.now().isoformat()
            }
        except Exception as e:
            logger.error(f"Error fetching index {index_symbol}: {e}")
            return None

    def fetch_market_overview(self, symbols=None, indices=None):
        from config import config
        symbols = symbols or config.WATCHLIST[:10]
        indices = indices or config.INDICES
        overview = {'indices': [], 'top_gainers': [], 'top_losers': [], 'most_active': [], 'timestamp': datetime.now().isoformat()}
        for idx in indices:
            data = self.fetch_index(idx)
            if data:
                overview['indices'].append(data)
        stock_data = []
        for symbol in symbols:
            price_data = self.fetch_realtime_price(symbol)
            if price_data and price_data['price'] > 0:
                stock_data.append(price_data)
        stock_data.sort(key=lambda x: x.get('price', 0), reverse=True)
        overview['top_gainers'] = stock_data[:5]
        overview['top_losers'] = stock_data[-5:] if len(stock_data) > 5 else []
        overview['most_active'] = stock_data[:10]
        return overview

    def get_market_status(self):
        now = datetime.now()
        hour, minute, weekday = now.hour, now.minute, now.weekday()
        if weekday >= 5:
            return 'closed'
        if hour < 9 or (hour == 9 and minute < 15):
            return 'pre-market'
        if (hour == 9 and minute >= 15) or (9 < hour < 15) or (hour == 15 and minute <= 30):
            return 'open'
        return 'closed'

    def validate_symbol(self, symbol):
        try:
            ticker = yf.Ticker(symbol)
            info = ticker.fast_info
            return bool(info.get('lastPrice') or info.get('last_price'))
        except Exception:
            return False

    def _get_index_name(self, symbol):
        return {'^NSEI': 'NIFTY 50', '^NSEBANK': 'NIFTY Bank', '^BSESN': 'SENSEX', '^VIX': 'India VIX'}.get(symbol, symbol)


# Module-level singleton and wrapper functions
_fetcher = DataFetcher()


def get_stock_data(symbol, period='1mo', interval='1d'):
    return _fetcher.fetch_stock_data(symbol, period, interval)


def get_stock_info(symbol):
    try:
        ticker = yf.Ticker(symbol)
        info = ticker.fast_info
        result = {}
        for key in ['last_price', 'previous_close', 'market_cap', 'currency']:
            if hasattr(info, key):
                result[key] = getattr(info, key, None)
        return result if result else None
    except Exception:
        return None


def get_realtime_price(symbol):
    return _fetcher.fetch_realtime_price(symbol)


def get_market_overview():
    indices = [
        {'symbol': '^NSEI', 'name': 'NIFTY 50'},
        {'symbol': '^BSESN', 'name': 'SENSEX'},
        {'symbol': '^NSEBANK', 'name': 'NIFTY Bank'},
    ]
    result = {'indices': [], 'timestamp': datetime.now().isoformat()}
    for idx in indices:
        data = _fetcher.fetch_index(idx['symbol'])
        if data:
            result['indices'].append(data)
        else:
            result['indices'].append({'symbol': idx['symbol'], 'name': idx['name'], 'price': None, 'error': 'unavailable'})
    return result
