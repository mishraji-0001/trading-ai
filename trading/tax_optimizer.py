"""
Tax Optimizer - capital gains calculation, tax harvesting, wash sale detection.
"""
from datetime import datetime, timedelta
from typing import List, Dict, Optional
import json
import os


TAX_RATES = {
    'STCG': {'equity': 0.20, 'debt': 0.30},
    'LTCG': {'equity': 0.12, 'debt': 0.10},  # 12.5% above 1.25L as per Budget 2024
    'STT': {'buy': 0.001, 'sell': 0.001, 'sell_fno': 0.005, 'exercise': 0.125},
    'SECURITY_TXN': 0.00003,
    'STAMP_DUTY': 0.00015,
    'GST': 0.18,
    'BROKERAGE': 0.0003,
    'EXCHANGE_TXN': 0.0000345,
    'SEBI_CHARGES': 0.00001,
    'LTCG_EXEMPTION': 125000,  # Rs 1.25 lakh exemption for LTCG
}


def calculate_capital_gains(trades: List[Dict], financial_year: str = '2024-25') -> Dict:
    stcg_trades = []
    ltcg_trades = []
    total_stcg = 0
    total_ltcg = 0

    for trade in trades:
        buy_date = datetime.strptime(trade['buy_date'], '%Y-%m-%d')
        sell_date = datetime.strptime(trade['sell_date'], '%Y-%m-%d')
        holding_days = (sell_date - buy_date).days
        qty = trade['quantity']
        buy_price = trade['buy_price']
        sell_price = trade['sell_price']
        pnl = (sell_price - buy_price) * qty

        is_long = holding_days > 365
        tax_type = 'LTCG' if is_long else 'STCG'
        rate = TAX_RATES[tax_type]['equity']

        if tax_type == 'LTCG' and pnl > 0:
            taxable = max(pnl - TAX_RATES['LTCG_EXEMPTION'], 0)
        else:
            taxable = pnl

        tax = taxable * rate if taxable > 0 else 0

        entry = {
            'symbol': trade.get('symbol', 'UNKNOWN'),
            'buy_date': trade['buy_date'], 'sell_date': trade['sell_date'],
            'holding_days': holding_days, 'quantity': qty,
            'buy_price': buy_price, 'sell_price': sell_price,
            'pnl': round(pnl, 2), 'tax_type': tax_type,
            'tax_rate': rate, 'taxable_amount': round(taxable, 2),
            'tax': round(tax, 2),
        }

        if is_long:
            ltcg_trades.append(entry)
            total_ltcg += pnl
        else:
            stcg_trades.append(entry)
            total_stcg += pnl

    net_ltcg_tax = sum(t['tax'] for t in ltcg_trades)
    net_stcg_tax = sum(t['tax'] for t in stcg_trades)
    total_tax = net_ltcg_tax + net_stcg_tax
    total_pnl = total_stcg + total_ltcg

    return {
        'financial_year': financial_year,
        'summary': {
            'total_trades': len(trades),
            'profitable_trades': sum(1 for t in trades if (t['sell_price'] - t['buy_price']) * t['quantity'] > 0),
            'losing_trades': sum(1 for t in trades if (t['sell_price'] - t['buy_price']) * t['quantity'] <= 0),
            'total_pnl': round(total_pnl, 2),
            'total_stcg': round(total_stcg, 2),
            'total_ltcg': round(total_ltcg, 2),
            'total_stcg_tax': round(net_stcg_tax, 2),
            'total_ltcg_tax': round(net_ltcg_tax, 2),
            'total_tax': round(total_tax, 2),
            'effective_tax_rate': round(total_tax / max(total_pnl, 1) * 100, 2),
            'post_tax_pnl': round(total_pnl - total_tax, 2),
        },
        'stcg': stcg_trades,
        'ltcg': ltcg_trades,
    }


def calculate_transaction_costs(trade_value: float, quantity: int = 0, is_sell: bool = True, is_fno: bool = False) -> Dict:
    brokerage = trade_value * TAX_RATES['BROKERAGE']
    stt = trade_value * (TAX_RATES['STT']['sell_fno'] if is_fno else (TAX_RATES['STT']['sell'] if is_sell else TAX_RATES['STT']['buy']))
    exchange_txn = trade_value * TAX_RATES['EXCHANGE_TXN']
    sebi = trade_value * TAX_RATES['SEBI_CHARGES']
    stamp = trade_value * TAX_RATES['STAMP_DUTY']
    gst = (brokerage + exchange_txn) * TAX_RATES['GST']
    security_txn = trade_value * TAX_RATES['SECURITY_TXN']
    total = brokerage + stt + exchange_txn + sebi + stamp + gst + security_txn

    return {
        'trade_value': round(trade_value, 2),
        'brokerage': round(brokerage, 2),
        'stt': round(stt, 2),
        'exchange_txn': round(exchange_txn, 2),
        'sebi_charges': round(sebi, 2),
        'stamp_duty': round(stamp, 2),
        'gst': round(gst, 2),
        'security_txn_fee': round(security_txn, 2),
        'total_charges': round(total, 2),
        'charge_percentage': round(total / max(trade_value, 1) * 100, 4),
    }


def detect_wash_sales(trades: List[Dict], window_days: int = 30) -> List[Dict]:
    wash_sales = []
    sells_by_symbol = {}
    for t in trades:
        sym = t.get('symbol', 'UNKNOWN')
        if sym not in sells_by_symbol:
            sells_by_symbol[sym] = []
        sells_by_symbol[sym].append(t)

    for symbol, symbol_trades in sells_by_symbol.items():
        sells = [t for t in symbol_trades if t.get('action', 'SELL') == 'SELL']
        buys = [t for t in symbol_trades if t.get('action', 'BUY') == 'BUY']

        for sell in sells:
            sell_date = datetime.strptime(sell['sell_date'], '%Y-%m-%d')
            sell_pnl = (sell['sell_price'] - sell['buy_price']) * sell['quantity']

            if sell_pnl < 0:
                for buy in buys:
                    buy_date = datetime.strptime(buy['sell_date'] if 'sell_date' in buy else buy.get('buy_date', '2000-01-01'), '%Y-%m-%d')
                    days_diff = abs((buy_date - sell_date).days)
                    if 0 < days_diff <= window_days:
                        wash_sales.append({
                            'symbol': symbol,
                            'loss_trade': {
                                'date': sell['sell_date'], 'pnl': round(sell_pnl, 2),
                                'quantity': sell['quantity'],
                            },
                            'repurchase': {
                                'date': buy.get('buy_date', buy.get('sell_date', '')),
                                'days_after': days_diff, 'quantity': buy['quantity'],
                            },
                            'disallowed_loss': round(abs(sell_pnl), 2),
                            'risk': 'HIGH' if days_diff <= 15 else 'MEDIUM',
                            'recommendation': f'Consider waiting {window_days - days_diff} more days before repurchasing {symbol}',
                        })
    return wash_sales


def suggest_tax_harvesting(portfolio: List[Dict]) -> Dict:
    gains = []
    losses = []
    for pos in portfolio:
        pnl = (pos.get('current_price', pos.get('buy_price', 0)) - pos.get('buy_price', 0)) * pos.get('quantity', 0)
        holding_days = (datetime.now() - datetime.strptime(pos.get('buy_date', datetime.now().strftime('%Y-%m-%d')), '%Y-%m-%d')).days
        entry = {
            'symbol': pos.get('symbol', 'UNKNOWN'),
            'current_price': pos.get('current_price', pos.get('buy_price', 0)),
            'buy_price': pos.get('buy_price', 0),
            'quantity': pos.get('quantity', 0),
            'pnl': round(pnl, 2),
            'holding_days': holding_days,
            'is_long': holding_days > 365,
            'urgency': 'HIGH' if holding_days > 340 and pnl > 0 else 'MEDIUM' if holding_days > 300 and pnl > 0 else 'LOW',
        }
        if pnl > 0:
            gains.append(entry)
        else:
            losses.append(entry)

    gains.sort(key=lambda x: x['holding_days'], reverse=True)
    losses.sort(key=lambda x: x['pnl'])

    total_gains = sum(g['pnl'] for g in gains)
    total_losses = sum(abs(l['pnl']) for l in losses)
    net = total_gains - total_losses

    suggestions = []
    if total_losses > 0 and total_gains > 0:
        harvest_amount = min(total_losses, total_gains)
        tax_saved = harvest_amount * TAX_RATES['STCG']['equity']
        suggestions.append({
            'action': 'Tax Loss Harvesting',
            'description': f'Sell loss-making positions worth Rs {round(harvest_amount, 0):,.0f} to offset gains',
            'potential_tax_saving': round(tax_saved, 2),
            'priority': 'HIGH',
        })

    for g in gains:
        if g['holding_days'] > 340 and g['holding_days'] <= 365:
            days_left = 365 - g['holding_days']
            ltcg_tax = max(g['pnl'] - TAX_RATES['LTCG_EXEMPTION'], 0) * TAX_RATES['LTCG']['equity']
            stcg_tax = g['pnl'] * TAX_RATES['STCG']['equity']
            saving = stcg_tax - ltcg_tax
            suggestions.append({
                'action': f'Hold {g["symbol"]} for {days_left} more days',
                'description': f'Convert Rs {g["pnl"]:,.0f} STCG to LTCG, save Rs {saving:,.0f} in tax',
                'potential_tax_saving': round(saving, 2),
                'priority': 'MEDIUM',
            })

    for g in gains:
        if g['holding_days'] > 365 and g['pnl'] > TAX_RATES['LTCG_EXEMPTION']:
            excess = g['pnl'] - TAX_RATES['LTCG_EXEMPTION']
            suggestions.append({
                'action': f'Book partial profit in {g["symbol"]}',
                'description': f'Redeem within Rs {TAX_RATES["LTCG_EXEMPTION"]:,.0f} exemption limit',
                'potential_tax_saving': round(excess * TAX_RATES['LTCG']['equity'], 2),
                'priority': 'HIGH',
            })

    suggestions.sort(key=lambda x: x['potential_tax_saving'], reverse=True)

    return {
        'summary': {
            'total_unrealized_gains': round(total_gains, 2),
            'total_unrealized_losses': round(total_losses, 2),
            'net_unrealized': round(net, 2),
            'positions_in_gain': len(gains),
            'positions_in_loss': len(losses),
        },
        'gains': gains[:10],
        'losses': losses[:10],
        'suggestions': suggestions,
        'fy_end': 'March 31, 2025',
    }


def get_tax_regime_comparison(income: float) -> Dict:
    old_regime = 0
    if income <= 250000:
        old_regime = 0
    elif income <= 500000:
        old_regime = (income - 250000) * 0.05
    elif income <= 1000000:
        old_regime = 12500 + (income - 500000) * 0.20
    else:
        old_regime = 112500 + (income - 1000000) * 0.30

    new_regime = 0
    if income <= 300000:
        new_regime = 0
    elif income <= 600000:
        new_regime = (income - 300000) * 0.05
    elif income <= 900000:
        new_regime = 15000 + (income - 600000) * 0.10
    elif income <= 1200000:
        new_regime = 45000 + (income - 900000) * 0.15
    elif income <= 1500000:
        new_regime = 90000 + (income - 1200000) * 0.20
    else:
        new_regime = 150000 + (income - 1500000) * 0.30

    cess_old = old_regime * 0.04
    cess_new = new_regime * 0.04
    total_old = old_regime + cess_old
    total_new = new_regime + cess_new

    return {
        'income': income,
        'old_regime': {'tax': round(old_regime, 2), 'cess': round(cess_old, 2), 'total': round(total_old, 2)},
        'new_regime': {'tax': round(new_regime, 2), 'cess': round(cess_new, 2), 'total': round(total_new, 2)},
        'recommendation': 'Old Regime' if total_old < total_new else 'New Regime',
        'savings': round(abs(total_old - total_new), 2),
    }
