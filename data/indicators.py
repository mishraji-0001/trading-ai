import pandas as pd
import numpy as np
from ta.momentum import RSIIndicator, WilliamsRIndicator
from ta.trend import MACD, SMAIndicator, EMAIndicator, ADXIndicator, CCIIndicator
from ta.volatility import BollingerBands, AverageTrueRange
from ta.volume import OnBalanceVolumeIndicator, MFIIndicator
from ta.momentum import StochasticOscillator
import logging

logger = logging.getLogger(__name__)


class TechnicalIndicators:
    def calculate_all(self, df):
        if df is None or len(df) < 20:
            return df
        df = df.copy()
        try:
            df['RSI'] = self.calculate_rsi(df)
            macd_data = self.calculate_macd(df)
            df['MACD'] = macd_data['macd']
            df['MACD_Signal'] = macd_data['signal']
            df['MACD_Histogram'] = macd_data['histogram']
            bb_data = self.calculate_bollinger(df)
            df['BB_Upper'] = bb_data['upper']
            df['BB_Middle'] = bb_data['middle']
            df['BB_Lower'] = bb_data['lower']
            df['SMA_20'] = self.calculate_sma(df, 20)
            df['SMA_50'] = self.calculate_sma(df, 50)
            df['SMA_200'] = self.calculate_sma(df, 200)
            df['EMA_12'] = self.calculate_ema(df, 12)
            df['EMA_26'] = self.calculate_ema(df, 26)
            df['ATR'] = self.calculate_atr(df)
            stoch_data = self.calculate_stochastic(df)
            df['Stoch_K'] = stoch_data['k']
            df['Stoch_D'] = stoch_data['d']
            df['OBV'] = self.calculate_obv(df)
            df['ADX'] = self.calculate_adx(df)
            df['CCI'] = self.calculate_cci(df)
            df['Williams_R'] = self.calculate_williams_r(df)
            df['MFI'] = self.calculate_mfi(df)
            df['Momentum'] = self.calculate_momentum(df)
            df['VWAP'] = self.calculate_vwap(df)
        except Exception as e:
            logger.error(f"Error calculating indicators: {e}")
        return df

    def calculate_rsi(self, df, period=14):
        try:
            return RSIIndicator(close=df['Close'], window=period).rsi()
        except Exception:
            return pd.Series([50] * len(df), index=df.index)

    def calculate_macd(self, df, fast=12, slow=26, signal=9):
        try:
            macd = MACD(close=df['Close'], window_fast=fast, window_slow=slow, window_sign=signal)
            return {'macd': macd.macd(), 'signal': macd.macd_signal(), 'histogram': macd.macd_diff()}
        except Exception:
            return {'macd': pd.Series([0] * len(df)), 'signal': pd.Series([0] * len(df)), 'histogram': pd.Series([0] * len(df))}

    def calculate_bollinger(self, df, period=20, std_dev=2):
        try:
            bb = BollingerBands(close=df['Close'], window=period, window_dev=std_dev)
            return {'upper': bb.bollinger_hband(), 'middle': bb.bollinger_mavg(), 'lower': bb.bollinger_lband()}
        except Exception:
            return {'upper': pd.Series([0] * len(df)), 'middle': pd.Series([0] * len(df)), 'lower': pd.Series([0] * len(df))}

    def calculate_sma(self, df, period):
        try:
            return SMAIndicator(close=df['Close'], window=period).sma_indicator()
        except Exception:
            return pd.Series([0] * len(df), index=df.index)

    def calculate_ema(self, df, period):
        try:
            return EMAIndicator(close=df['Close'], window=period).ema_indicator()
        except Exception:
            return pd.Series([0] * len(df), index=df.index)

    def calculate_atr(self, df, period=14):
        try:
            return AverageTrueRange(high=df['High'], low=df['Low'], close=df['Close'], window=period).average_true_range()
        except Exception:
            return pd.Series([0] * len(df), index=df.index)

    def calculate_stochastic(self, df, k_period=14, d_period=3):
        try:
            stoch = StochasticOscillator(high=df['High'], low=df['Low'], close=df['Close'], window=k_period, smooth_window=d_period)
            return {'k': stoch.stoch(), 'd': stoch.stoch_signal()}
        except Exception:
            return {'k': pd.Series([50] * len(df)), 'd': pd.Series([50] * len(df))}

    def calculate_obv(self, df):
        try:
            return OnBalanceVolumeIndicator(close=df['Close'], volume=df['Volume']).on_balance_volume()
        except Exception:
            return pd.Series([0] * len(df), index=df.index)

    def calculate_adx(self, df, period=14):
        try:
            return ADXIndicator(high=df['High'], low=df['Low'], close=df['Close'], window=period).adx()
        except Exception:
            return pd.Series([25] * len(df), index=df.index)

    def calculate_cci(self, df, period=20):
        try:
            return CCIIndicator(high=df['High'], low=df['Low'], close=df['Close'], window=period).cci()
        except Exception:
            return pd.Series([0] * len(df), index=df.index)

    def calculate_williams_r(self, df, period=14):
        try:
            return WilliamsRIndicator(high=df['High'], low=df['Low'], close=df['Close'], lbp=period).williams_r()
        except Exception:
            return pd.Series([-50] * len(df), index=df.index)

    def calculate_mfi(self, df, period=14):
        try:
            return MFIIndicator(high=df['High'], low=df['Low'], close=df['Close'], volume=df['Volume'], window=period).money_flow_index()
        except Exception:
            return pd.Series([50] * len(df), index=df.index)

    def calculate_momentum(self, df, period=10):
        try:
            return df['Close'].diff(period)
        except Exception:
            return pd.Series([0] * len(df), index=df.index)

    def calculate_vwap(self, df):
        try:
            typical_price = (df['High'] + df['Low'] + df['Close']) / 3
            return (typical_price * df['Volume']).cumsum() / df['Volume'].cumsum()
        except Exception:
            return df['Close']

    def generate_signals(self, df):
        if df is None or len(df) < 2:
            return {}
        latest = df.iloc[-1]
        prev = df.iloc[-2]
        signals = {}
        rsi = latest.get('RSI', 50)
        if rsi < 30:
            signals['RSI'] = {'signal': 'BUY', 'value': rsi, 'reason': 'Oversold'}
        elif rsi > 70:
            signals['RSI'] = {'signal': 'SELL', 'value': rsi, 'reason': 'Overbought'}
        else:
            signals['RSI'] = {'signal': 'HOLD', 'value': rsi, 'reason': 'Neutral'}
        macd = latest.get('MACD', 0)
        macd_signal = latest.get('MACD_Signal', 0)
        prev_macd = prev.get('MACD', 0)
        prev_signal = prev.get('MACD_Signal', 0)
        if prev_macd <= prev_signal and macd > macd_signal:
            signals['MACD'] = {'signal': 'BUY', 'value': macd, 'reason': 'Bullish crossover'}
        elif prev_macd >= prev_signal and macd < macd_signal:
            signals['MACD'] = {'signal': 'SELL', 'value': macd, 'reason': 'Bearish crossover'}
        else:
            signals['MACD'] = {'signal': 'HOLD', 'value': macd, 'reason': 'No crossover'}
        close = latest.get('Close', 0)
        bb_upper = latest.get('BB_Upper', close)
        bb_lower = latest.get('BB_Lower', close)
        if close > bb_upper:
            signals['BB'] = {'signal': 'SELL', 'value': close, 'reason': 'Above upper band'}
        elif close < bb_lower:
            signals['BB'] = {'signal': 'BUY', 'value': close, 'reason': 'Below lower band'}
        else:
            signals['BB'] = {'signal': 'HOLD', 'value': close, 'reason': 'Within bands'}
        stoch_k = latest.get('Stoch_K', 50)
        if stoch_k < 20:
            signals['Stochastic'] = {'signal': 'BUY', 'value': stoch_k, 'reason': 'Oversold'}
        elif stoch_k > 80:
            signals['Stochastic'] = {'signal': 'SELL', 'value': stoch_k, 'reason': 'Overbought'}
        else:
            signals['Stochastic'] = {'signal': 'HOLD', 'value': stoch_k, 'reason': 'Neutral'}
        adx = latest.get('ADX', 25)
        signals['ADX'] = {'signal': 'STRONG_TREND' if adx > 25 else 'WEAK_TREND', 'value': adx, 'reason': 'Strong trend' if adx > 25 else 'Weak/sideways'}
        buy_count = sum(1 for s in signals.values() if s['signal'] == 'BUY')
        sell_count = sum(1 for s in signals.values() if s['signal'] == 'SELL')
        if buy_count > sell_count:
            signals['overall'] = {'signal': 'BUY', 'strength': buy_count / len(signals) * 100}
        elif sell_count > buy_count:
            signals['overall'] = {'signal': 'SELL', 'strength': sell_count / len(signals) * 100}
        else:
            signals['overall'] = {'signal': 'HOLD', 'strength': 50}
        return signals

    def get_support_resistance(self, df, window=20):
        if df is None or len(df) < window:
            return {'support': 0, 'resistance': 0}
        close = df['Close'].values
        return {'support': float(min(close[-window:])), 'resistance': float(max(close[-window:]))}

    def get_trend(self, df):
        if df is None or len(df) < 50:
            return 'unknown'
        close = df['Close'].iloc[-1]
        sma20 = df['Close'].rolling(20).mean().iloc[-1]
        sma50 = df['Close'].rolling(50).mean().iloc[-1]
        if close > sma20 > sma50:
            return 'uptrend'
        elif close < sma20 < sma50:
            return 'downtrend'
        return 'sideways'


# Module-level singleton and wrapper functions
_tech = TechnicalIndicators()


def calculate_all(df):
    return _tech.calculate_all(df)


def generate_signals(df):
    return _tech.generate_signals(df)


def calculate_rsi(df, period=14):
    result = _tech.calculate_rsi(df, period)
    if hasattr(result, 'iloc'):
        return float(result.iloc[-1]) if len(result) > 0 else 50.0
    return 50.0
