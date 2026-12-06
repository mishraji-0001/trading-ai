import sys
sys.path.insert(0, '.')

def test(label, func):
    try:
        func()
        print(f'  OK  {label}', flush=True)
        return True
    except Exception as e:
        print(f'  FAIL {label}: {e}', flush=True)
        return False

print('=== FULL SYSTEM TEST ===\n')

# Module imports
for m in [
    'config.settings', 'config.scheduler_config',
    'data.database', 'data.fetcher', 'data.indicators',
    'data.sentiment', 'data.stock_directory', 'data.screener',
    'ai.analyzer', 'ai.reporter',
    'realtime.streamer', 'realtime.aggregator', 'realtime.cache',
    'realtime.sse', 'realtime.rate_limiter',
    'scheduler.tasks', 'scheduler.alerts',
    'security.auth', 'security.validator', 'security.rate_limiter',
    'security.csrf', 'security.cors', 'security.encryption',
    'security.key_manager', 'security.logger', 'security.monitor',
]:
    test(f'import {m}', lambda m=m: __import__(m))

print('\n--- Functional ---')

from config import settings
from security.auth import auth_manager
from security.encryption import encryption
from data import database, stock_directory

test('JWT auth flow', lambda: (
    auth_manager.authenticate('admin', 'Admin@123456')[0] and
    auth_manager.verify_token(auth_manager.authenticate('admin', 'Admin@123456')[2]['token'])['sub'] == 'admin'
))

test('AES encrypt/decrypt', lambda: encryption.decrypt(encryption.encrypt('hello')) == 'hello')

test('get_all_stocks', lambda: len(stock_directory.get_all_stocks()) >= 50)

test('database watchlist', lambda: (
    database.add_to_watchlist('test_user', 'TCS.NS'),
    'TCS.NS' in [s['symbol'] for s in database.get_watchlist('test_user')],
    database.remove_from_watchlist('test_user', 'TCS.NS')
))

print('\n--- Flask Routes ---')

from web.app import create_app

app = create_app()
app.config['TESTING'] = True

with app.test_client() as c:
    def j(r): return r.get_json()

    # Health
    test('GET /api/health', lambda: c.get('/api/health').status_code == 200)

    # Index
    r = c.get('/')
    test('GET / (HTML)', lambda: r.status_code == 200 and b'Trading AI' in r.data)

    # Auth
    test('POST /api/auth/login (valid)', lambda: c.post('/api/auth/login', json={'username': 'admin', 'password': 'Admin@123456'}).status_code == 200)
    test('POST /api/auth/login (wrong)', lambda: c.post('/api/auth/login', json={'username': 'admin', 'password': 'wrong'}).status_code == 401)

    # Get token for auth routes
    resp = c.post('/api/auth/login', json={'username': 'admin', 'password': 'Admin@123456'})
    token = j(resp)['token']
    auth_h = {'Authorization': f'Bearer {token}'}

    # Auth me
    test('GET /api/auth/me', lambda: c.get('/api/auth/me', headers=auth_h).status_code == 200)

    # Stocks
    test('GET /api/stocks', lambda: c.get('/api/stocks').status_code == 200)
    test('GET /api/stocks (search)', lambda: c.get('/api/stocks?search=TCS').status_code == 200)

    # Stock detail (may be slow)
    test('GET /api/stocks/RELIANCE.NS', lambda: c.get('/api/stocks/RELIANCE.NS').status_code == 200)

    # Watchlist
    test('GET /api/watchlist (no auth)', lambda: c.get('/api/watchlist').status_code == 401)
    test('GET /api/watchlist (auth)', lambda: c.get('/api/watchlist', headers=auth_h).status_code == 200)

    # Portfolio
    test('GET /api/portfolio (auth)', lambda: c.get('/api/portfolio', headers=auth_h).status_code == 200)

    # Screener
    test('GET /api/screener/presets', lambda: c.get('/api/screener/presets').status_code == 200)

    # Market
    test('GET /api/market/overview', lambda: c.get('/api/market/overview').status_code == 200)
    test('GET /api/market/indices', lambda: c.get('/api/market/indices').status_code == 200)

    # Alerts
    test('GET /api/alerts (auth)', lambda: c.get('/api/alerts', headers=auth_h).status_code == 200)

    # Sectors
    test('GET /api/sectors', lambda: c.get('/api/sectors').status_code == 200)

    # Prediction
    test('GET /api/predict/RELIANCE.NS', lambda: c.get('/api/predict/RELIANCE.NS').status_code == 200)
    test('GET /api/predict/RELIANCE.NS/accuracy', lambda: c.get('/api/predict/RELIANCE.NS/accuracy').status_code == 200)

    # Risk
    test('GET /api/risk/RELIANCE.NS', lambda: c.get('/api/risk/RELIANCE.NS').status_code == 200)
    test('GET /api/risk/RELIANCE.NS/trend', lambda: c.get('/api/risk/RELIANCE.NS/trend').status_code == 200)

    # Train
    test('POST /api/predict/TCS.NS/train', lambda: c.post('/api/predict/TCS.NS/train', headers=auth_h).status_code == 200)

    # Static
    test('GET /static/dashboard.css', lambda: c.get('/static/dashboard.css').status_code == 200)
    test('GET /static/dashboard.js', lambda: c.get('/static/dashboard.js').status_code == 200)

    # New: Pattern Detection
    test('GET /api/patterns/RELIANCE.NS', lambda: c.get('/api/patterns/RELIANCE.NS').status_code == 200)

    # New: Economic Calendar
    test('GET /api/calendar', lambda: c.get('/api/calendar').status_code == 200)
    test('GET /api/calendar/today', lambda: c.get('/api/calendar/today').status_code == 200)
    test('GET /api/calendar/holidays', lambda: c.get('/api/calendar/holidays').status_code == 200)

    # New: Paper Trading
    test('GET /api/paper/account', lambda: c.get('/api/paper/account').status_code == 200)
    test('POST /api/paper/order (BUY)', lambda: c.post('/api/paper/order', json={'symbol': 'TCS.NS', 'side': 'BUY', 'qty': 5, 'price': 3500}).status_code == 201)
    test('GET /api/paper/positions', lambda: c.get('/api/paper/positions').status_code == 200)
    test('GET /api/paper/history', lambda: c.get('/api/paper/history').status_code == 200)
    test('GET /api/paper/summary', lambda: c.get('/api/paper/summary').status_code == 200)
    test('POST /api/paper/reset', lambda: c.post('/api/paper/reset').status_code == 200)

    # New: Backtesting
    test('GET /api/backtest/strategies', lambda: c.get('/api/backtest/strategies').status_code == 200)
    test('POST /api/backtest/run', lambda: c.post('/api/backtest/run', json={'symbol': 'RELIANCE.NS', 'strategy': 'sma_crossover'}).status_code == 200)

    # New: Company Deep Dive
    test('GET /api/company/RELIANCE.NS/overview', lambda: c.get('/api/company/RELIANCE.NS/overview').status_code == 200)
    test('GET /api/company/RELIANCE.NS/resistance-support', lambda: c.get('/api/company/RELIANCE.NS/resistance-support').status_code == 200)
    test('GET /api/company/RELIANCE.NS/shareholding', lambda: c.get('/api/company/RELIANCE.NS/shareholding').status_code == 200)
    test('GET /api/company/RELIANCE.NS/corporate-actions', lambda: c.get('/api/company/RELIANCE.NS/corporate-actions').status_code == 200)

    # New: Calculators
    test('GET /api/calculator/brokers', lambda: c.get('/api/calculator/brokers').status_code == 200)
    test('POST /api/calculator/brokerage', lambda: c.post('/api/calculator/brokerage', json={'broker': 'zerodha', 'segment': 'equity_delivery', 'side': 'buy', 'price': 2500, 'quantity': 10}).status_code == 200)
    test('POST /api/calculator/margin', lambda: c.post('/api/calculator/margin', json={'price': 2500, 'quantity': 10, 'segment': 'equity_intraday', 'product': 'MIS'}).status_code == 200)
    test('GET /api/calculator/margin-info', lambda: c.get('/api/calculator/margin-info').status_code == 200)

    # New: Market News
    test('GET /api/news', lambda: c.get('/api/news').status_code == 200)
    test('GET /api/news/RELIANCE.NS', lambda: c.get('/api/news/RELIANCE.NS').status_code == 200)

    # New: Market Sections
    test('GET /api/sections/commodities', lambda: c.get('/api/sections/commodities').status_code == 200)
    test('GET /api/sections/ipos', lambda: c.get('/api/sections/ipos').status_code == 200)
    test('GET /api/sections/mutual-funds', lambda: c.get('/api/sections/mutual-funds').status_code == 200)
    test('GET /api/sections/bonds', lambda: c.get('/api/sections/bonds').status_code == 200)
    test('GET /api/sections/fno', lambda: c.get('/api/sections/fno').status_code == 200)
    test('GET /api/sections/corporate-fds', lambda: c.get('/api/sections/corporate-fds').status_code == 200)
    test('GET /api/sections/insurance', lambda: c.get('/api/sections/insurance').status_code == 200)
    test('GET /api/sections/pms', lambda: c.get('/api/sections/pms').status_code == 200)
    test('GET /api/sections/mld', lambda: c.get('/api/sections/mld').status_code == 200)

    # New: module imports
    test('import ai.pattern_detector', lambda: __import__('ai.pattern_detector'))
    test('import ai.backtester', lambda: __import__('ai.backtester'))
    test('import ai.trade_assistant', lambda: __import__('ai.trade_assistant'))
    test('import ai.regime_detector', lambda: __import__('ai.regime_detector'))
    test('import ai.smart_alerts', lambda: __import__('ai.smart_alerts'))
    test('import data.calendar_api', lambda: __import__('data.calendar_api'))
    test('import data.company_analyzer', lambda: __import__('data.company_analyzer'))
    test('import data.market_news', lambda: __import__('data.market_news'))
    test('import data.market_sections', lambda: __import__('data.market_sections'))
    test('import data.correlation', lambda: __import__('data.correlation'))
    test('import data.multi_timeframe', lambda: __import__('data.multi_timeframe'))
    test('import data.volume_analysis', lambda: __import__('data.volume_analysis'))
    test('import trading.paper_trading', lambda: __import__('trading.paper_trading'))
    test('import trading.calculators', lambda: __import__('trading.calculators'))
    test('import trading.options_builder', lambda: __import__('trading.options_builder'))
    test('import data.earnings', lambda: __import__('data.earnings'))
    test('import data.sentiment_dashboard', lambda: __import__('data.sentiment_dashboard'))
    test('import trading.tax_optimizer', lambda: __import__('trading.tax_optimizer'))
    test('import realtime.websocket_streamer', lambda: __import__('realtime.websocket_streamer'))

    # New: Phase 1 AI Features
    test('GET /api/assistant/RELIANCE.NS', lambda: c.get('/api/assistant/RELIANCE.NS').status_code == 200)
    test('GET /api/regime/RELIANCE.NS', lambda: c.get('/api/regime/RELIANCE.NS').status_code == 200)
    test('GET /api/confluence/RELIANCE.NS', lambda: c.get('/api/confluence/RELIANCE.NS').status_code == 200)
    test('GET /api/smart-alerts/RELIANCE.NS', lambda: c.get('/api/smart-alerts/RELIANCE.NS').status_code == 200)
    test('GET /api/correlation', lambda: c.get('/api/correlation').status_code == 200)
    test('GET /api/volume/RELIANCE.NS', lambda: c.get('/api/volume/RELIANCE.NS').status_code == 200)
    test('GET /api/options/strategies', lambda: c.get('/api/options/strategies').status_code == 200)
    test('POST /api/options/build', lambda: c.post('/api/options/build', json={'strategy':'covered_call','symbol':'RELIANCE.NS','expiry_days':30,'contracts':1}).status_code == 200)
    test('GET /api/options/chain/RELIANCE.NS', lambda: c.get('/api/options/chain/RELIANCE.NS').status_code == 200)
    test('GET /api/earnings', lambda: c.get('/api/earnings').status_code == 200)
    test('GET /api/earnings/RELIANCE.NS', lambda: c.get('/api/earnings/RELIANCE.NS').status_code == 200)
    test('GET /api/earnings/heatmap', lambda: c.get('/api/earnings/heatmap').status_code == 200)
    test('GET /api/sentiment/RELIANCE.NS', lambda: c.get('/api/sentiment/RELIANCE.NS').status_code == 200)
    test('GET /api/sentiment/market', lambda: c.get('/api/sentiment/market').status_code == 200)
    test('GET /api/sentiment/trending', lambda: c.get('/api/sentiment/trending').status_code == 200)
    test('POST /api/tax/capital-gains', lambda: c.post('/api/tax/capital-gains', json={'trades':[{'symbol':'RELIANCE.NS','buy_date':'2024-01-15','sell_date':'2024-06-15','buy_price':2500,'sell_price':2800,'quantity':10}]}).status_code == 200)
    test('POST /api/tax/transaction-cost', lambda: c.post('/api/tax/transaction-cost', json={'trade_value':100000,'quantity':100,'is_sell':True}).status_code == 200)
    test('POST /api/tax/wash-sales', lambda: c.post('/api/tax/wash-sales', json={'trades':[{'symbol':'RELIANCE.NS','action':'SELL','buy_date':'2024-01-15','sell_date':'2024-02-01','buy_price':2500,'sell_price':2400,'quantity':10},{'symbol':'RELIANCE.NS','action':'BUY','buy_date':'2024-02-10','sell_date':'2024-02-10','buy_price':2450,'sell_price':2450,'quantity':10}]}).status_code == 200)
    test('POST /api/tax/harvest', lambda: c.post('/api/tax/harvest', json={'portfolio':[{'symbol':'RELIANCE.NS','buy_price':2500,'current_price':2800,'quantity':10,'buy_date':'2024-01-15'}]}).status_code == 200)
    test('GET /api/tax/regime', lambda: c.get('/api/tax/regime?income=1000000').status_code == 200)
    test('GET /api/ws/stats', lambda: c.get('/api/ws/stats').status_code == 200)

print('\n=== DONE ===')
