"""
Options Strategy Builder - comprehensive options analysis and strategy builder.
"""
import math
from datetime import datetime, timedelta
from dataclasses import dataclass, asdict
from typing import List, Dict, Optional, Tuple
from data.fetcher import get_stock_data, get_stock_info


STRATEGIES = {
    'covered_call': {'name': 'Covered Call', 'category': 'Income',
        'description': 'Own stock + sell call. Limited upside, generates premium income.',
        'best_for': 'Neutral to slightly bullish outlook on held stock'},
    'protective_put': {'name': 'Protective Put', 'category': 'Hedging',
        'description': 'Own stock + buy put. Insurance against downside.',
        'best_for': 'Bullish but want downside protection'},
    'long_straddle': {'name': 'Long Straddle', 'category': 'Volatility',
        'description': 'Buy call + buy put at same strike. Profit from big move either direction.',
        'best_for': 'High volatility expectation, unsure of direction'},
    'short_straddle': {'name': 'Short Straddle', 'category': 'Income',
        'description': 'Sell call + sell put at same strike. Profit from low volatility.',
        'best_for': 'Expecting stock to stay near strike price'},
    'long_strangle': {'name': 'Long Strangle', 'category': 'Volatility',
        'description': 'Buy OTM call + buy OTM put. Cheaper than straddle, needs bigger move.',
        'best_for': 'Expecting big move but want lower cost'},
    'bull_call_spread': {'name': 'Bull Call Spread', 'category': 'Directional',
        'description': 'Buy call + sell higher strike call. Limited profit/loss.',
        'best_for': 'Moderately bullish outlook'},
    'bear_put_spread': {'name': 'Bear Put Spread', 'category': 'Directional',
        'description': 'Buy put + sell lower strike put. Limited profit/loss on downside.',
        'best_for': 'Moderately bearish outlook'},
    'iron_condor': {'name': 'Iron Condor', 'category': 'Income',
        'description': 'Sell put spread + sell call spread. Profit from low volatility.',
        'best_for': 'Neutral outlook, expecting low volatility'},
    'butterfly_spread': {'name': 'Butterfly Spread', 'category': 'Neutral',
        'description': 'Buy call + sell 2 calls + buy call at equidistant strikes.',
        'best_for': 'Stock at specific price at expiry'},
    'collar': {'name': 'Collar', 'category': 'Hedging',
        'description': 'Own stock + buy put + sell call. Zero-cost hedge.',
        'best_for': 'Protecting gains with zero net cost'},
    'calendar_spread': {'name': 'Calendar Spread', 'category': 'Time Decay',
        'description': 'Sell near-term call + buy same strike far-term call.',
        'best_for': 'Low near-term volatility, higher later'},
    'diagonal_spread': {'name': 'Diagonal Spread', 'category': 'Time Decay',
        'description': 'Like calendar but different strikes.',
        'best_for': 'Slight directional bias with time decay'},
}


def _black_scholes(S, K, T, r, sigma, option_type):
    if T <= 0:
        return max(S - K, 0) if option_type == 'CALL' else max(K - S, 0)
    try:
        d1 = (math.log(S / K) + (r + sigma**2 / 2) * T) / (sigma * math.sqrt(T))
        d2 = d1 - sigma * math.sqrt(T)
        n = lambda x: 0.5 * (1 + math.erf(x / math.sqrt(2)))
        if option_type == 'CALL':
            return S * n(d1) - K * math.exp(-r * T) * n(d2)
        return K * math.exp(-r * T) * n(-d2) - S * n(-d1)
    except:
        return 0


def _greeks(S, K, T, r, sigma, option_type):
    if T <= 0:
        return {'delta': 0, 'gamma': 0, 'theta': 0, 'vega': 0, 'rho': 0}
    try:
        d1 = (math.log(S / K) + (r + sigma**2 / 2) * T) / (sigma * math.sqrt(T))
        d2 = d1 - sigma * math.sqrt(T)
        n = lambda x: 0.5 * (1 + math.erf(x / math.sqrt(2)))
        np_ = math.exp(-d1**2 / 2) / math.sqrt(2 * math.pi)
        if option_type == 'CALL':
            delta = n(d1)
            theta = (-S * np_ * sigma / (2 * math.sqrt(T)) - r * K * math.exp(-r * T) * n(d2)) / 365
            rho = K * T * math.exp(-r * T) * n(d2) / 100
        else:
            delta = n(d1) - 1
            theta = (-S * np_ * sigma / (2 * math.sqrt(T)) + r * K * math.exp(-r * T) * n(-d2)) / 365
            rho = -K * T * math.exp(-r * T) * n(-d2) / 100
        gamma = np_ / (S * sigma * math.sqrt(T))
        vega = S * np_ * math.sqrt(T) / 100
        return {'delta': round(delta, 4), 'gamma': round(gamma, 4),
                'theta': round(theta, 2), 'vega': round(vega, 2), 'rho': round(rho, 2)}
    except:
        return {'delta': 0, 'gamma': 0, 'theta': 0, 'vega': 0, 'rho': 0}


def _pnl_range(spot, pct, fn):
    low, high, points = spot * (1 - pct), spot * (1 + pct), 25
    return [{'price': round(low + (high - low) * i / points, 2),
             'pnl': round(fn(low + (high - low) * i / points), 2)} for i in range(points + 1)]


def _recommend_strategy(category, iv):
    if iv > 35:
        return 'High IV - consider selling premium (straddles, iron condors)'
    elif iv < 15:
        return 'Low IV - consider buying options (straddles, spreads)'
    cat_map = {'Income': 'Good for range-bound markets', 'Volatility': 'Expect breakout',
               'Directional': 'Directional bet with defined risk', 'Hedging': 'Protect existing positions',
               'Neutral': 'Pin the price at expiry', 'Time Decay': 'Profit from time decay'}
    return cat_map.get(category, 'Analyze market conditions before entering')


def build_strategy(strategy_key, spot, expiry_days=30, strikes_offset=0.02,
                   sigma=0.25, r=0.065, contracts=1):
    if strategy_key not in STRATEGIES:
        return None
    info = STRATEGIES[strategy_key]
    T = expiry_days / 365
    atm = round(spot / 5) * 5
    upper = round(spot * (1 + strikes_offset) / 5) * 5
    lower = round(spot * (1 - strikes_offset) / 5) * 5
    lot_size = 50
    qty = contracts * lot_size

    p_ac = _black_scholes(spot, atm, T, r, sigma, 'CALL')
    p_ap = _black_scholes(spot, atm, T, r, sigma, 'PUT')
    p_uc = _black_scholes(spot, upper, T, r, sigma, 'CALL')
    p_lp = _black_scholes(spot, lower, T, r, sigma, 'PUT')
    p_lc = _black_scholes(spot, lower, T, r, sigma, 'CALL')

    key = strategy_key
    if key == 'covered_call':
        max_profit = (atm - spot) * qty + p_ac * qty
        max_loss = -spot * qty + p_ac * qty
        be = [spot - p_ac]
        pnl = _pnl_range(spot, 0.3, lambda p: min(p, atm) - spot + p_ac)
    elif key == 'protective_put':
        max_profit = 'Unlimited'
        max_loss = -p_ap * qty
        be = [spot + p_ap]
        pnl = _pnl_range(spot, 0.3, lambda p: max(p - spot, -p_ap))
    elif key == 'long_straddle':
        cost = (p_ac + p_ap) * qty
        max_profit = 'Unlimited'
        max_loss = -cost
        be = [atm - (p_ac + p_ap), atm + (p_ac + p_ap)]
        pnl = _pnl_range(spot, 0.3, lambda p: max(p - atm, atm - p, 0) - p_ac - p_ap)
    elif key == 'short_straddle':
        credit = (p_ac + p_ap) * qty
        max_profit = credit
        max_loss = 'Unlimited'
        be = [atm - (p_ac + p_ap), atm + (p_ac + p_ap)]
        pnl = _pnl_range(spot, 0.3, lambda p: p_ac + p_ap - max(p - atm, atm - p, 0))
    elif key == 'long_strangle':
        cost = (p_uc + p_lp) * qty
        max_profit = 'Unlimited'
        max_loss = -cost
        be = [lower - p_lp, upper + p_uc]
        pnl = _pnl_range(spot, 0.3, lambda p: max(p - upper, lower - p, 0) - p_uc - p_lp)
    elif key == 'bull_call_spread':
        debit = (p_ac - p_uc) * qty
        max_profit = (upper - atm) * qty - debit
        max_loss = -debit
        be = [atm + (p_ac - p_uc)]
        net = p_ac - p_uc
        pnl = _pnl_range(spot, 0.3, lambda p: min(max(p - atm, 0), upper - atm) - net)
    elif key == 'bear_put_spread':
        debit = (p_ap - p_lp) * qty
        max_profit = (atm - lower) * qty - debit
        max_loss = -debit
        be = [atm - (p_ap - p_lp)]
        net = p_ap - p_lp
        pnl = _pnl_range(spot, 0.3, lambda p: min(max(atm - p, 0), atm - lower) - net)
    elif key == 'iron_condor':
        credit = (p_ap - p_lp + p_ac - p_uc) * qty
        sw = atm - lower
        max_profit = credit
        max_loss = sw * qty - credit if credit > 0 else -sw * qty
        be = [lower + (p_ap - p_lp), upper - (p_ac - p_uc)]
        net = (p_ap - p_lp) + (p_ac - p_uc)
        pnl = _pnl_range(spot, 0.3, lambda p: net - min(max(lower + net - p, p - (upper - net), 0), sw))
    elif key == 'butterfly_spread':
        debit = (p_lc - 2 * p_ac + p_uc) * qty
        sw = atm - lower
        max_profit = sw * qty
        max_loss = -abs(debit)
        be = [lower + (p_lc - 2 * p_ac + p_uc), upper - (p_lc - 2 * p_ac + p_uc)]
        net = p_lc - 2 * p_ac + p_uc
        pnl = _pnl_range(spot, 0.3, lambda p: (min(p - lower, upper - p, sw) + net) if lower < p < upper else net - sw)
    elif key == 'collar':
        net = p_ap - p_ac
        max_profit = (atm - spot) - net
        max_loss = -(spot - lower) + net
        be = [spot + net]
        pnl = _pnl_range(spot, 0.3, lambda p: min(max(p - spot, 0), atm - spot) - max(spot - p, 0) + p_ac - p_ap)
    elif key == 'calendar_spread':
        debit = (p_uc - p_ac) * qty
        max_profit = 'Variable'
        max_loss = -abs(debit)
        be = [atm]
        pnl = _pnl_range(spot, 0.15, lambda p: abs(p - atm) * 0.1 - abs(debit) / qty)
    elif key == 'diagonal_spread':
        debit = (p_uc - p_ac) * qty
        max_profit = 'Variable'
        max_loss = -abs(debit)
        be = [atm]
        pnl = _pnl_range(spot, 0.15, lambda p: abs(p - atm) * 0.08 - abs(debit) / qty)
    else:
        return None

    greeks = _greeks(spot, atm, T, r, sigma, 'CALL')
    mp = round(max_profit, 2) if isinstance(max_profit, (int, float)) else max_profit
    ml = round(max_loss, 2) if isinstance(max_loss, (int, float)) else max_loss
    rr = f'{abs(max_profit / max_loss):.1f}:1' if isinstance(max_profit, (int, float)) and isinstance(max_loss, (int, float)) and max_loss != 0 else 'N/A'

    return {
        'name': info['name'], 'category': info['category'],
        'description': info['description'], 'best_for': info['best_for'],
        'spot': round(spot, 2), 'expiry_days': expiry_days,
        'iv': round(sigma * 100, 1), 'contracts': contracts, 'lot_size': lot_size,
        'quantity': qty, 'max_profit': mp, 'max_loss': ml, 'risk_reward': rr,
        'breakeven': [round(b, 2) for b in be], 'greeks': greeks,
        'pnl_diagram': pnl, 'strikes_used': sorted(set([atm, upper, lower])),
        'recommendation': _recommend_strategy(info['category'], sigma * 100),
    }


def get_all_strategies():
    return [{'key': k, 'name': v['name'], 'category': v['category'],
             'description': v['description']} for k, v in STRATEGIES.items()]


def get_option_chain(symbol):
    info = get_stock_info(symbol)
    spot = info.get('currentPrice') or info.get('regularMarketPrice') or 0
    if not spot:
        sd = get_stock_data(symbol, period='5d')
        if sd is not None and len(sd) > 0:
            spot = float(sd['Close'].iloc[-1])
    T, r, sigma = 30/365, 0.065, 0.25
    atm = round(spot / 5) * 5
    calls, puts = [], []
    for offset in range(-5, 6):
        strike = atm + offset * 5
        cp = _black_scholes(spot, strike, T, r, sigma, 'CALL')
        pp = _black_scholes(spot, strike, T, r, sigma, 'PUT')
        cg = _greeks(spot, strike, T, r, sigma, 'CALL')
        pg = _greeks(spot, strike, T, r, sigma, 'PUT')
        calls.append({'strike': strike, 'premium': round(cp, 2),
            'intrinsic': round(max(spot - strike, 0), 2),
            'time_value': round(max(cp - max(spot - strike, 0), 0), 2), **cg})
        puts.append({'strike': strike, 'premium': round(pp, 2),
            'intrinsic': round(max(strike - spot, 0), 2),
            'time_value': round(max(pp - max(strike - spot, 0), 0), 2), **pg})
    calls.reverse()
    return {'symbol': symbol, 'spot': round(spot, 2), 'expiry_days': 30,
            'iv': round(sigma * 100, 1), 'calls': calls, 'puts': puts,
            'put_call_ratio': round(sum(p['premium'] for p in puts) / max(sum(c['premium'] for c in calls), 0.01), 2)}


def analyze_option(option_type, strike, spot, expiry_days, sigma=0.25):
    T, r = expiry_days / 365, 0.065
    premium = _black_scholes(spot, strike, T, r, sigma, option_type)
    g = _greeks(spot, strike, T, r, sigma, option_type)
    intrinsic = max(spot - strike, 0) if option_type == 'CALL' else max(strike - spot, 0)
    return {'type': option_type, 'strike': strike, 'spot': spot, 'expiry_days': expiry_days,
            'premium': round(premium, 2), 'intrinsic': round(intrinsic, 2),
            'time_value': round(max(premium - intrinsic, 0), 2), 'iv': round(sigma * 100, 1), 'greeks': g}
