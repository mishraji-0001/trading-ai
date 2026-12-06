"""Paper trading engine - simulated trading with virtual capital."""
import json
import os
import uuid
from datetime import datetime
from typing import Dict, List, Any, Optional

PAPER_DB = os.path.join(os.path.dirname(__file__), "..", "prediction_data", "paper_trades.json")


def _load_db() -> Dict[str, Any]:
    if os.path.exists(PAPER_DB):
        with open(PAPER_DB, "r") as f:
            return json.load(f)
    return {"capital": 1000000, "trades": [], "positions": {}, "history": []}


def _save_db(db: Dict[str, Any]):
    os.makedirs(os.path.dirname(PAPER_DB), exist_ok=True)
    with open(PAPER_DB, "w") as f:
        json.dump(db, f, indent=2, default=str)


def get_account() -> Dict[str, Any]:
    db = _load_db()
    total_invested = sum(
        p["qty"] * p["avg_price"] for p in db["positions"].values()
    )
    return {
        "capital": db["capital"],
        "total_invested": total_invested,
        "available_cash": db["capital"],
        "positions_count": len(db["positions"]),
        "total_trades": len(db["trades"]),
    }


def place_order(symbol: str, side: str, qty: int, price: float) -> Dict[str, Any]:
    db = _load_db()
    symbol = symbol.upper()
    cost = qty * price

    if side == "BUY":
        if cost > db["capital"]:
            return {"error": "Insufficient capital"}
        db["capital"] -= cost
        pos = db["positions"].get(symbol, {"qty": 0, "avg_price": 0, "invested": 0})
        total_qty = pos["qty"] + qty
        total_invested = pos["invested"] + cost
        pos["qty"] = total_qty
        pos["avg_price"] = total_invested / total_qty if total_qty > 0 else 0
        pos["invested"] = total_invested
        pos["symbol"] = symbol
        db["positions"][symbol] = pos

    elif side == "SELL":
        pos = db["positions"].get(symbol)
        if not pos or pos["qty"] < qty:
            return {"error": "Insufficient shares"}
        proceeds = qty * price
        db["capital"] += proceeds
        pos["qty"] -= qty
        pos["invested"] = pos["qty"] * pos["avg_price"]
        if pos["qty"] <= 0:
            del db["positions"][symbol]

    else:
        return {"error": "Invalid side (BUY/SELL)"}

    trade = {
        "id": str(uuid.uuid4())[:8],
        "symbol": symbol,
        "side": side,
        "qty": qty,
        "price": price,
        "total": cost if side == "BUY" else qty * price,
        "timestamp": datetime.now().isoformat(),
    }
    db["trades"].append(trade)
    db["history"].append(trade)
    _save_db(db)
    return trade


def get_positions() -> List[Dict[str, Any]]:
    db = _load_db()
    positions = []
    for sym, pos in db["positions"].items():
        positions.append({
            "symbol": sym,
            "qty": pos["qty"],
            "avg_price": round(pos["avg_price"], 2),
            "invested": round(pos["invested"], 2),
            "current_price": pos["avg_price"],
            "pnl": 0,
            "pnl_pct": 0,
        })
    return positions


def get_trade_history(limit: int = 50) -> List[Dict[str, Any]]:
    db = _load_db()
    trades = db.get("trades", [])
    return trades[-limit:]


def get_summary() -> Dict[str, Any]:
    db = _load_db()
    trades = db.get("trades", [])
    positions = db.get("positions", {})

    total_invested = sum(p["qty"] * p["avg_price"] for p in positions.values())
    total_trades = len(trades)
    winning = sum(1 for t in trades if t["side"] == "SELL")
    total_value = db["capital"] + total_invested

    return {
        "capital": db["capital"],
        "total_invested": total_invested,
        "portfolio_value": round(total_value, 2),
        "total_trades": total_trades,
        "open_positions": len(positions),
        "initial_capital": 1000000,
        "return_pct": round(((total_value - 1000000) / 1000000) * 100, 2),
    }


def reset_account() -> Dict[str, Any]:
    db = {"capital": 1000000, "trades": [], "positions": {}, "history": []}
    _save_db(db)
    return {"message": "Account reset to ₹10,00,000"}


paper_trading = {
    "get_account": get_account,
    "place_order": place_order,
    "get_positions": get_positions,
    "get_trade_history": get_trade_history,
    "get_summary": get_summary,
    "reset_account": reset_account,
}
