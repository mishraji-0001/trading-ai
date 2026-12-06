"""Stock screener - preset screens + custom filtering."""
import logging
from typing import Dict, List, Optional

from data import fetcher, stock_directory

logger = logging.getLogger(__name__)

PRESET_SCREENS = {
    'top_gainers': {'description': 'Stocks with highest daily gain'},
    'top_losers': {'description': 'Stocks with highest daily loss'},
    'high_volume': {'description': 'Stocks with unusually high volume'},
    'oversold_rsi': {'description': 'Stocks with RSI below 30'},
    'golden_cross': {'description': 'SMA 50 crossed above SMA 200'},
    'breaking_out': {'description': 'Price breaking above Bollinger Band'},
}


def run_screen(screen_name: str) -> Dict:
    """Run a preset screen."""
    try:
        all_stocks = stock_directory.get_all_stocks()
        results = []

        for s in all_stocks:
            symbol = s['symbol']
            try:
                df = fetcher.get_stock_data(symbol, period='1mo')
                if df is None or len(df) < 5:
                    continue

                latest = float(df['Close'].iloc[-1])
                prev = float(df['Close'].iloc[-2]) if len(df) > 1 else latest
                change_pct = ((latest - prev) / prev * 100) if prev else 0
                volume = int(df['Volume'].iloc[-1]) if 'Volume' in df.columns else 0
                avg_vol = int(df['Volume'].mean()) if 'Volume' in df.columns else 0

                result = {
                    'symbol': symbol,
                    'name': s.get('name', symbol),
                    'sector': s.get('sector', ''),
                    'price': round(latest, 2),
                    'change_pct': round(change_pct, 2),
                    'volume': volume,
                    'avg_volume': avg_vol,
                }

                if screen_name == 'top_gainers' and change_pct > 0:
                    results.append(result)
                elif screen_name == 'top_losers' and change_pct < 0:
                    results.append(result)
                elif screen_name == 'high_volume' and avg_vol > 0 and volume > avg_vol * 2:
                    results['volume_ratio'] = round(volume / avg_vol, 2)
                    results.append(result)
                elif screen_name == 'oversold_rsi':
                    from data.indicators import calculate_rsi
                    rsi = calculate_rsi(df) if hasattr(fetcher, 'calculate_rsi') else None
                    if rsi is not None and rsi < 30:
                        result['rsi'] = round(rsi, 2)
                        results.append(result)
                elif screen_name == 'breaking_out':
                    if len(df) >= 20:
                        sma = df['Close'].rolling(20).mean().iloc[-1]
                        std = df['Close'].rolling(20).std().iloc[-1]
                        bb_upper = sma + 2 * std
                        if latest > bb_upper:
                            result['bb_upper'] = round(float(bb_upper), 2)
                            results.append(result)
                elif screen_name == 'golden_cross':
                    if len(df) >= 50:
                        sma50 = df['Close'].rolling(50).mean().iloc[-1]
                        sma200 = df['Close'].rolling(200).mean().iloc[-1] if len(df) >= 200 else sma50
                        if sma50 > sma200:
                            result['sma50'] = round(float(sma50), 2)
                            result['sma200'] = round(float(sma200), 2)
                            results.append(result)
                else:
                    results.append(result)

            except Exception as e:
                logger.debug(f"Screen skip {symbol}: {e}")
                continue

        # Sort by relevance
        if screen_name == 'top_gainers':
            results.sort(key=lambda x: x.get('change_pct', 0), reverse=True)
        elif screen_name == 'top_losers':
            results.sort(key=lambda x: x.get('change_pct', 0))
        elif screen_name == 'high_volume':
            results.sort(key=lambda x: x.get('volume', 0), reverse=True)

        return {
            'screen': screen_name,
            'description': PRESET_SCREENS.get(screen_name, {}).get('description', ''),
            'count': len(results[:50]),
            'results': results[:50]
        }

    except Exception as e:
        logger.error(f"Screener error: {e}")
        return {'screen': screen_name, 'error': str(e), 'results': []}


def custom_screen(criteria: Dict) -> Dict:
    """Run a custom screen with criteria."""
    try:
        all_stocks = stock_directory.get_all_stocks()
        results = []

        for s in all_stocks:
            symbol = s['symbol']
            try:
                df = fetcher.get_stock_data(symbol, period='1mo')
                if df is None or len(df) < 5:
                    continue

                latest = float(df['Close'].iloc[-1])
                volume = int(df['Volume'].iloc[-1]) if 'Volume' in df.columns else 0
                match = True

                if 'price_min' in criteria and latest < criteria['price_min']:
                    match = False
                if 'price_max' in criteria and latest > criteria['price_max']:
                    match = False
                if 'sector' in criteria and s.get('sector', '').lower() != criteria['sector'].lower():
                    match = False
                if 'volume_min' in criteria and volume < criteria['volume_min']:
                    match = False

                if match:
                    results.append({
                        'symbol': symbol,
                        'name': s.get('name', symbol),
                        'sector': s.get('sector', ''),
                        'price': round(latest, 2),
                        'volume': volume,
                    })

            except Exception:
                continue

        return {
            'screen': 'custom',
            'criteria': criteria,
            'count': len(results[:50]),
            'results': results[:50]
        }

    except Exception as e:
        return {'screen': 'custom', 'error': str(e), 'results': []}
