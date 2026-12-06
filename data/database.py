import sqlite3
import json
from datetime import datetime
from pathlib import Path

DB_PATH = str(Path(__file__).resolve().parent.parent / 'trading_ai.db')


class Database:
    def __init__(self, db_path=None):
        self.db_path = db_path or DB_PATH
        self._init_db()

    def _get_conn(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA foreign_keys=ON")
        return conn

    def _init_db(self):
        with self._get_conn() as conn:
            conn.executescript('''
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT UNIQUE NOT NULL,
                    email TEXT UNIQUE NOT NULL,
                    password_hash TEXT NOT NULL,
                    totp_secret TEXT,
                    is_active BOOLEAN DEFAULT 1,
                    failed_logins INTEGER DEFAULT 0,
                    locked_until TIMESTAMP,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    last_login TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS token_blacklist (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    token_hash TEXT NOT NULL,
                    user_id INTEGER,
                    blacklisted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    expires_at TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS watchlist (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER DEFAULT 1,
                    symbol TEXT NOT NULL,
                    name TEXT,
                    sector TEXT,
                    alert_enabled BOOLEAN DEFAULT 1,
                    added_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(user_id, symbol)
                );
                CREATE TABLE IF NOT EXISTS price_cache (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    symbol TEXT NOT NULL,
                    date DATE NOT NULL,
                    open REAL, high REAL, low REAL, close REAL,
                    volume INTEGER, adjusted_close REAL,
                    fetched_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(symbol, date)
                );
                CREATE TABLE IF NOT EXISTS indicators (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    symbol TEXT NOT NULL,
                    date DATE NOT NULL,
                    indicator_name TEXT NOT NULL,
                    value REAL,
                    signal TEXT,
                    params TEXT,
                    calculated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS signals (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    symbol TEXT NOT NULL,
                    signal_type TEXT NOT NULL,
                    strength REAL,
                    source TEXT,
                    details TEXT,
                    is_active BOOLEAN DEFAULT 1,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS ai_analysis (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    symbol TEXT NOT NULL,
                    analysis_type TEXT NOT NULL,
                    prompt TEXT,
                    response TEXT,
                    model TEXT,
                    tokens_used INTEGER,
                    cost_estimate REAL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS alerts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER DEFAULT 1,
                    symbol TEXT NOT NULL,
                    alert_type TEXT NOT NULL,
                    condition TEXT NOT NULL,
                    target_value REAL,
                    current_value REAL,
                    is_active BOOLEAN DEFAULT 1,
                    triggered_at TIMESTAMP,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS portfolio (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER DEFAULT 1,
                    symbol TEXT NOT NULL,
                    quantity INTEGER NOT NULL,
                    avg_price REAL NOT NULL,
                    buy_date DATE,
                    stop_loss REAL,
                    target_price REAL,
                    notes TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS sentiment_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    symbol TEXT NOT NULL,
                    source TEXT NOT NULL,
                    headline TEXT,
                    sentiment_score REAL,
                    confidence REAL,
                    url TEXT,
                    fetched_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS security_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    event_type TEXT NOT NULL,
                    user_id INTEGER,
                    ip_address TEXT,
                    user_agent TEXT,
                    details TEXT,
                    risk_level TEXT DEFAULT 'low',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS system_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    level TEXT NOT NULL,
                    module TEXT NOT NULL,
                    message TEXT NOT NULL,
                    details TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS api_keys (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    service TEXT NOT NULL,
                    key_encrypted TEXT NOT NULL,
                    key_hint TEXT,
                    is_active BOOLEAN DEFAULT 1,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    expires_at TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS rate_limits (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    identifier TEXT NOT NULL,
                    endpoint TEXT NOT NULL,
                    request_count INTEGER DEFAULT 1,
                    window_start TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(identifier, endpoint, window_start)
                );
                CREATE TABLE IF NOT EXISTS user_settings (
                    user_id INTEGER DEFAULT 1,
                    key TEXT NOT NULL,
                    value TEXT,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    PRIMARY KEY(user_id, key)
                );
                CREATE TABLE IF NOT EXISTS blocked_ips (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ip_address TEXT NOT NULL UNIQUE,
                    reason TEXT,
                    blocked_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    expires_at TIMESTAMP
                );
            ''')

    def execute(self, query, params=None):
        with self._get_conn() as conn:
            cursor = conn.execute(query, params or ())
            conn.commit()
            return cursor

    def executemany(self, query, params_list):
        with self._get_conn() as conn:
            conn.executemany(query, params_list)
            conn.commit()

    def fetch_one(self, query, params=None):
        with self._get_conn() as conn:
            row = conn.execute(query, params or ()).fetchone()
            return dict(row) if row else None

    def fetch_all(self, query, params=None):
        with self._get_conn() as conn:
            rows = conn.execute(query, params or ()).fetchall()
            return [dict(r) for r in rows]

    def get_watchlist(self, user_id=1):
        return self.fetch_all('SELECT symbol, name, sector, alert_enabled FROM watchlist WHERE user_id = ? ORDER BY added_date DESC', (user_id,))

    def add_to_watchlist(self, symbol, name=None, sector=None, user_id=1):
        self.execute('INSERT OR REPLACE INTO watchlist (user_id, symbol, name, sector) VALUES (?, ?, ?, ?)', (user_id, symbol.upper(), name, sector))

    def remove_from_watchlist(self, symbol, user_id=1):
        self.execute('DELETE FROM watchlist WHERE symbol = ? AND user_id = ?', (symbol.upper(), user_id))

    def is_in_watchlist(self, symbol, user_id=1):
        return self.fetch_one('SELECT 1 FROM watchlist WHERE symbol = ? AND user_id = ?', (symbol.upper(), user_id)) is not None

    def save_prices(self, symbol, df):
        records = []
        for _, row in df.iterrows():
            adj_close = row.get('Adj Close', row.get('Close', None))
            records.append((symbol, str(row.get('Date', '')), float(row.get('Open', 0)), float(row.get('High', 0)), float(row.get('Low', 0)), float(row.get('Close', 0)), int(row.get('Volume', 0)), float(adj_close) if adj_close else 0))
        self.executemany('INSERT OR REPLACE INTO price_cache (symbol, date, open, high, low, close, volume, adjusted_close) VALUES (?, ?, ?, ?, ?, ?, ?, ?)', records)

    def get_cached_prices(self, symbol, days=30):
        return self.fetch_all('SELECT * FROM price_cache WHERE symbol = ? ORDER BY date DESC LIMIT ?', (symbol, days))

    def get_latest_price(self, symbol):
        return self.fetch_one('SELECT * FROM price_cache WHERE symbol = ? ORDER BY date DESC LIMIT 1', (symbol,))

    def save_indicator(self, symbol, date, name, value, signal=None, params=None):
        self.execute('INSERT OR REPLACE INTO indicators (symbol, date, indicator_name, value, signal, params) VALUES (?, ?, ?, ?, ?, ?)', (symbol, str(date), name, value, signal, json.dumps(params) if params else None))

    def get_indicators(self, symbol, days=30):
        return self.fetch_all('SELECT * FROM indicators WHERE symbol = ? ORDER BY date DESC LIMIT ?', (symbol, days * 10))

    def save_signal(self, symbol, signal_type, strength, source='technical', details=None):
        self.execute('INSERT INTO signals (symbol, signal_type, strength, source, details) VALUES (?, ?, ?, ?, ?)', (symbol, signal_type, strength, source, json.dumps(details, default=str) if details else None))

    def get_active_signals(self, symbol=None):
        if symbol:
            return self.fetch_all('SELECT * FROM signals WHERE symbol = ? AND is_active = 1 ORDER BY created_at DESC', (symbol,))
        return self.fetch_all('SELECT * FROM signals WHERE is_active = 1 ORDER BY created_at DESC LIMIT 100')

    def save_ai_analysis(self, symbol, analysis_type, prompt, response, model, tokens_used, cost_estimate=0):
        self.execute('INSERT INTO ai_analysis (symbol, analysis_type, prompt, response, model, tokens_used, cost_estimate) VALUES (?, ?, ?, ?, ?, ?, ?)', (symbol, analysis_type, prompt, response, model, tokens_used, cost_estimate))

    def get_analysis_history(self, symbol, limit=10):
        return self.fetch_all('SELECT * FROM ai_analysis WHERE symbol = ? ORDER BY created_at DESC LIMIT ?', (symbol, limit))

    def get_portfolio(self, user_id=1):
        return self.fetch_all('SELECT * FROM portfolio WHERE user_id = ? ORDER BY buy_date DESC', (user_id,))

    def add_portfolio_position(self, symbol, quantity, avg_price, buy_date=None, stop_loss=None, target_price=None, notes=None, user_id=1):
        self.execute('INSERT INTO portfolio (user_id, symbol, quantity, avg_price, buy_date, stop_loss, target_price, notes) VALUES (?, ?, ?, ?, ?, ?, ?, ?)', (user_id, symbol.upper(), quantity, avg_price, buy_date, stop_loss, target_price, notes))

    def update_portfolio_position(self, position_id, **kwargs):
        allowed = ['quantity', 'avg_price', 'stop_loss', 'target_price', 'notes']
        fields = {k: v for k, v in kwargs.items() if k in allowed}
        if not fields:
            return
        set_clause = ', '.join(f'{k} = ?' for k in fields)
        self.execute(f'UPDATE portfolio SET {set_clause} WHERE id = ?', list(fields.values()) + [position_id])

    def delete_portfolio_position(self, position_id):
        self.execute('DELETE FROM portfolio WHERE id = ?', (position_id,))

    def get_active_alerts(self, user_id=1):
        return self.fetch_all('SELECT * FROM alerts WHERE user_id = ? AND is_active = 1 ORDER BY created_at DESC', (user_id,))

    def create_alert(self, symbol, alert_type, condition, target_value, user_id=1):
        self.execute('INSERT INTO alerts (user_id, symbol, alert_type, condition, target_value) VALUES (?, ?, ?, ?, ?)', (user_id, symbol.upper(), alert_type, condition, target_value))

    def trigger_alert(self, alert_id, current_value):
        self.execute('UPDATE alerts SET is_active = 0, triggered_at = CURRENT_TIMESTAMP, current_value = ? WHERE id = ?', (current_value, alert_id))

    def delete_alert(self, alert_id):
        self.execute('DELETE FROM alerts WHERE id = ?', (alert_id,))

    def save_sentiment(self, symbol, source, headline, score, confidence, url=None):
        self.execute('INSERT INTO sentiment_log (symbol, source, headline, sentiment_score, confidence, url) VALUES (?, ?, ?, ?, ?, ?)', (symbol, source, headline, score, confidence, url))

    def get_sentiment(self, symbol, limit=20):
        return self.fetch_all('SELECT * FROM sentiment_log WHERE symbol = ? ORDER BY fetched_at DESC LIMIT ?', (symbol, limit))

    def log_security(self, event_type, user_id=None, ip_address=None, user_agent=None, details=None, risk_level='low'):
        self.execute('INSERT INTO security_logs (event_type, user_id, ip_address, user_agent, details, risk_level) VALUES (?, ?, ?, ?, ?, ?)', (event_type, user_id, ip_address, user_agent, json.dumps(details, default=str) if details else None, risk_level))

    def get_security_logs(self, limit=100, risk_level=None):
        if risk_level:
            return self.fetch_all('SELECT * FROM security_logs WHERE risk_level = ? ORDER BY created_at DESC LIMIT ?', (risk_level, limit))
        return self.fetch_all('SELECT * FROM security_logs ORDER BY created_at DESC LIMIT ?', (limit,))

    def log_system(self, level, module, message, details=None):
        self.execute('INSERT INTO system_logs (level, module, message, details) VALUES (?, ?, ?, ?)', (level, module, message, json.dumps(details, default=str) if details else None))

    def is_ip_blocked(self, ip_address):
        return self.fetch_one('SELECT 1 FROM blocked_ips WHERE ip_address = ? AND (expires_at IS NULL OR expires_at > CURRENT_TIMESTAMP)', (ip_address,)) is not None

    def block_ip(self, ip_address, reason=None, duration_hours=None):
        if duration_hours:
            self.execute('INSERT OR REPLACE INTO blocked_ips (ip_address, reason, expires_at) VALUES (?, ?, datetime("now", ? || " hours"))', (ip_address, reason, str(duration_hours)))
        else:
            self.execute('INSERT OR REPLACE INTO blocked_ips (ip_address, reason) VALUES (?, ?)', (ip_address, reason))

    def unblock_ip(self, ip_address):
        self.execute('DELETE FROM blocked_ips WHERE ip_address = ?', (ip_address,))

    def get_blocked_ips(self):
        return self.fetch_all('SELECT * FROM blocked_ips WHERE expires_at IS NULL OR expires_at > CURRENT_TIMESTAMP')

    def get_user_by_username(self, username):
        return self.fetch_one('SELECT * FROM users WHERE username = ?', (username,))

    def get_user_by_email(self, email):
        return self.fetch_one('SELECT * FROM users WHERE email = ?', (email,))

    def get_user_by_id(self, user_id):
        return self.fetch_one('SELECT * FROM users WHERE id = ?', (user_id,))

    def create_user(self, username, email, password_hash):
        cursor = self.execute('INSERT INTO users (username, email, password_hash) VALUES (?, ?, ?)', (username, email, password_hash))
        return cursor.lastrowid

    def update_user(self, user_id, **kwargs):
        allowed = ['email', 'password_hash', 'totp_secret', 'is_active', 'failed_logins', 'locked_until', 'last_login']
        fields = {k: v for k, v in kwargs.items() if k in allowed}
        if not fields:
            return
        set_clause = ', '.join(f'{k} = ?' for k in fields)
        self.execute(f'UPDATE users SET {set_clause} WHERE id = ?', list(fields.values()) + [user_id])

    def blacklist_token(self, token_hash, user_id=None, expires_at=None):
        self.execute('INSERT INTO token_blacklist (token_hash, user_id, expires_at) VALUES (?, ?, ?)', (token_hash, user_id, expires_at))

    def is_token_blacklisted(self, token_hash):
        return self.fetch_one('SELECT 1 FROM token_blacklist WHERE token_hash = ?', (token_hash,)) is not None

    def store_api_key(self, service, key_encrypted, key_hint=None):
        self.execute('INSERT INTO api_keys (service, key_encrypted, key_hint) VALUES (?, ?, ?)', (service, key_encrypted, key_hint))

    def get_api_key(self, service):
        return self.fetch_one('SELECT key_encrypted FROM api_keys WHERE service = ? AND is_active = 1', (service,))

    def cleanup_old_cache(self, days=90):
        self.execute('DELETE FROM price_cache WHERE date < date("now", ? || " days")', (str(-days),))

    def cleanup_old_logs(self, days=90):
        self.execute('DELETE FROM system_logs WHERE created_at < datetime("now", ? || " days")', (str(-days),))

    def cleanup_old_data(self, days=90):
        self.cleanup_old_cache(days)
        self.cleanup_old_logs(days)


# Module-level singleton and wrapper functions
db = Database()


def get_watchlist(user_id=1):
    return db.get_watchlist(user_id)


def add_to_watchlist(user_id, symbol, name=None, sector=None):
    db.add_to_watchlist(symbol, name, sector, user_id)


def remove_from_watchlist(user_id, symbol):
    db.remove_from_watchlist(symbol, user_id)


def get_portfolio(user_id=1):
    return db.get_portfolio(user_id)


def add_holding(user_id, symbol, quantity, buy_price):
    db.add_portfolio_position(symbol, quantity, buy_price, user_id=user_id)


def remove_holding(user_id, symbol):
    positions = db.fetch_all(
        'SELECT id FROM portfolio WHERE user_id = ? AND symbol = ?',
        (user_id, symbol.upper())
    )
    if positions:
        db.delete_portfolio_position(positions[0]['id'])


def save_analysis(analysis):
    symbol = analysis.get('symbol', '')
    db.save_ai_analysis(symbol, 'auto', '', json.dumps(analysis), analysis.get('model_used', ''), 0)


def cleanup_old_data(days=90):
    db.cleanup_old_data(days)


def get_all_tables():
    return db.fetch_all("SELECT name FROM sqlite_master WHERE type='table'")
