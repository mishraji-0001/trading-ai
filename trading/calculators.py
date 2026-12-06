"""Margin and brokerage calculators for Indian stock market."""
from typing import Dict, Any


# Brokerage structures for major Indian brokers
BROKERS = {
    "zerodha": {
        "name": "Zerodha",
        "equity_delivery": {"brokerage": 0, "min": 0},
        "equity_intraday": {"brokerage_pct": 0.03, "min": 20},
        "futures": {"brokerage_pct": 0.03, "min": 20},
        "options": {"brokerage_pct": 0.03, "min": 20},
        "stt_delivery": 0.001,
        "stt_intraday": 0.00025,
        "stt_futures": 0.000125,
        "stt_options": 0.0005,
        "transaction_charges_eq": 0.0000345,
        "transaction_charges_derivatives": 0.00002,
        "sebi_charges": 0.000001,
        "stamp_charges_buy": 0.00015,
        "gst": 0.18,
    },
    "upstox": {
        "name": "Upstox",
        "equity_delivery": {"brokerage_pct": 0.05, "min": 0},
        "equity_intraday": {"brokerage_pct": 0.03, "min": 20},
        "futures": {"brokerage_pct": 0.03, "min": 20},
        "options": {"brokerage_pct": 0.03, "min": 20},
        "stt_delivery": 0.001,
        "stt_intraday": 0.00025,
        "stt_futures": 0.000125,
        "stt_options": 0.0005,
        "transaction_charges_eq": 0.0000345,
        "transaction_charges_derivatives": 0.00002,
        "sebi_charges": 0.000001,
        "stamp_charges_buy": 0.00015,
        "gst": 0.18,
    },
    "angel_one": {
        "name": "Angel One",
        "equity_delivery": {"brokerage_pct": 0.1, "min": 0},
        "equity_intraday": {"brokerage_pct": 0.03, "min": 20},
        "futures": {"brokerage_pct": 0.03, "min": 20},
        "options": {"brokerage_pct": 0.03, "min": 20},
        "stt_delivery": 0.001,
        "stt_intraday": 0.00025,
        "stt_futures": 0.000125,
        "stt_options": 0.0005,
        "transaction_charges_eq": 0.0000345,
        "transaction_charges_derivatives": 0.00002,
        "sebi_charges": 0.000001,
        "stamp_charges_buy": 0.00015,
        "gst": 0.18,
    },
    "icici_direct": {
        "name": "ICICI Direct",
        "equity_delivery": {"brokerage_pct": 0.275, "min": 0},
        "equity_intraday": {"brokerage_pct": 0.0275, "min": 0},
        "futures": {"brokerage_pct": 0.0275, "min": 0},
        "options": {"brokerage_pct": 0.0275, "min": 0},
        "stt_delivery": 0.001,
        "stt_intraday": 0.00025,
        "stt_futures": 0.000125,
        "stt_options": 0.0005,
        "transaction_charges_eq": 0.0000345,
        "transaction_charges_derivatives": 0.00002,
        "sebi_charges": 0.000001,
        "stamp_charges_buy": 0.00015,
        "gst": 0.18,
    },
    "groww": {
        "name": "Groww",
        "equity_delivery": {"brokerage": 0, "min": 0},
        "equity_intraday": {"brokerage_pct": 0.03, "min": 20},
        "futures": {"brokerage_pct": 0.03, "min": 20},
        "options": {"brokerage_pct": 0.03, "min": 20},
        "stt_delivery": 0.001,
        "stt_intraday": 0.00025,
        "stt_futures": 0.000125,
        "stt_options": 0.0005,
        "transaction_charges_eq": 0.0000345,
        "transaction_charges_derivatives": 0.00002,
        "sebi_charges": 0.000001,
        "stamp_charges_buy": 0.00015,
        "gst": 0.18,
    },
}

# Margin multipliers (exchange规定)
MARGIN_INFO = {
    "equity_delivery": {"description": "100% margin (no leverage)", "multiplier": 1.0},
    "equity_intraday": {"description": "Up to 5x (20% margin)", "multiplier": 0.2},
    "futures": {"description": "~10-15% of contract value", "multiplier": 0.12},
    "options_short": {"description": "~10-20% of contract value", "multiplier": 0.15},
    "options_long": {"description": "100% premium payment", "multiplier": 1.0},
}


def calculate_brokerage(broker: str, segment: str, side: str,
                         price: float, quantity: int, lot_size: int = 1) -> Dict[str, Any]:
    """Calculate full brokerage and charges for a trade."""
    if broker not in BROKERS:
        return {"error": f"Unknown broker. Available: {list(BROKERS.keys())}"}

    b = BROKERS[broker]
    trade_value = price * quantity

    # Brokerage
    brok_config = b.get(segment, {}).get(segment, b.get("equity_delivery", {}))
    if "brokerage" in brok_config:
        brokerage = brok_config["brokerage"]
    elif "brokerage_pct" in brok_config:
        brokerage = trade_value * brok_config["brokerage_pct"] / 100
    else:
        brokerage = 0
    brokerage = max(brokerage, brok_config.get("min", 0))

    # STT
    if segment == "equity_delivery":
        stt = trade_value * b["stt_delivery"]
    elif segment == "equity_intraday":
        stt = trade_value * b["stt_intraday"]
    elif segment == "futures":
        stt = trade_value * b["stt_futures"]
    elif segment == "options":
        stt = trade_value * b["stt_options"]
    else:
        stt = 0

    # Transaction charges
    if "equity" in segment:
        transaction = trade_value * b["transaction_charges_eq"]
    else:
        transaction = trade_value * b["transaction_charges_derivatives"]

    # SEBI charges
    sebi = trade_value * b["sebi_charges"]

    # Stamp charges (on buy side)
    if side == "buy":
        stamp = trade_value * b["stamp_charges_buy"]
    else:
        stamp = 0

    # GST (on brokerage + transaction + sebi)
    gst = (brokerage + transaction + sebi) * b["gst"]

    total_charges = brokerage + stt + transaction + sebi + stamp + gst
    net_amount = trade_value + total_charges if side == "buy" else trade_value - total_charges

    return {
        "broker": b["name"],
        "segment": segment,
        "side": side,
        "price": price,
        "quantity": quantity,
        "trade_value": round(trade_value, 2),
        "brokerage": round(brokerage, 2),
        "stt": round(stt, 2),
        "transaction_charges": round(transaction, 2),
        "sebi_charges": round(sebi, 2),
        "stamp_duty": round(stamp, 2),
        "gst": round(gst, 2),
        "total_charges": round(total_charges, 2),
        "net_amount": round(net_amount, 2),
        "charge_pct": round(total_charges / trade_value * 100, 4) if trade_value > 0 else 0,
    }


def calculate_margin(price: float, quantity: int, segment: str,
                     product: str = "MIS") -> Dict[str, Any]:
    """Calculate required margin for a position."""
    trade_value = price * quantity

    if product == "CNC" or segment == "equity_delivery":
        required = trade_value
        leverage = "1x"
        description = "100% margin - Delivery"
    elif product == "MIS":
        if segment == "equity_intraday":
            required = trade_value * 0.2
            leverage = "5x"
            description = "Intraday - Up to 5x leverage"
        elif segment == "futures":
            required = trade_value * 0.12
            leverage = "~8x"
            description = "Futures - ~12% margin required"
        elif segment == "options":
            required = trade_value * 0.15
            leverage = "~7x"
            description = "Options Short - ~15% margin required"
        else:
            required = trade_value
            leverage = "1x"
            description = "No leverage"
    else:
        required = trade_value
        leverage = "1x"
        description = "Full margin"

    return {
        "price": price,
        "quantity": quantity,
        "trade_value": round(trade_value, 2),
        "required_margin": round(required, 2),
        "leverage": leverage,
        "product": product,
        "segment": segment,
        "description": description,
        "available_with_5x": round(trade_value / 5, 2),
        "available_with_10x": round(trade_value / 10, 2),
        "available_with_20x": round(trade_value / 20, 2),
    }


def get_broker_list() -> list:
    """Get list of available brokers."""
    return [{"id": k, "name": v["name"]} for k, v in BROKERS.items()]


def get_margin_info() -> dict:
    """Get margin requirements for all segments."""
    return MARGIN_INFO
