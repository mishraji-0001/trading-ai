"""Market sections - Commodities, IPOs, Mutual Funds, Bonds, F&O, etc."""
import random
from datetime import datetime, timedelta
from typing import Dict, List, Any
from data.stock_directory import get_all_symbols, STOCK_DATA


def get_commodities() -> List[Dict[str, Any]]:
    """Get commodity prices (gold, silver, crude, etc.)."""
    commodities = [
        {"name": "Gold", "symbol": "GOLD", "unit": "10 gms", "exchange": "MCX",
         "base_price": 68500, "volatility": 0.02},
        {"name": "Silver", "symbol": "SILVER", "unit": "KG", "exchange": "MCX",
         "base_price": 82000, "volatility": 0.03},
        {"name": "Crude Oil", "symbol": "CRUDE", "unit": "BBL", "exchange": "MCX",
         "base_price": 6100, "volatility": 0.025},
        {"name": "Natural Gas", "symbol": "NATGAS", "unit": "MMBtu", "exchange": "MCX",
         "base_price": 245, "volatility": 0.04},
        {"name": "Copper", "symbol": "COPPER", "unit": "KG", "exchange": "MCX",
         "base_price": 780, "volatility": 0.015},
        {"name": "Aluminium", "symbol": "ALUMINIUM", "unit": "KG", "exchange": "MCX",
         "base_price": 205, "volatility": 0.015},
        {"name": "Zinc", "symbol": "ZINC", "unit": "KG", "exchange": "MCX",
         "base_price": 235, "volatility": 0.02},
        {"name": "Nickel", "symbol": "NICKEL", "unit": "KG", "exchange": "MCX",
         "base_price": 1550, "volatility": 0.025},
        {"name": "Cotton", "symbol": "COTTON", "unit": "Bales", "exchange": "NCDEX",
         "base_price": 57000, "volatility": 0.02},
        {"name": "Soybean", "symbol": "SOYBEAN", "unit": "10 Kg", "exchange": "NCDEX",
         "base_price": 4800, "volatility": 0.015},
    ]

    result = []
    for c in commodities:
        change = random.uniform(-c["volatility"], c["volatility"]) * 100
        price = round(c["base_price"] * (1 + change / 100), 2)
        result.append({
            "name": c["name"],
            "symbol": c["symbol"],
            "price": price,
            "change_pct": round(change, 2),
            "unit": c["unit"],
            "exchange": c["exchange"],
            "high": round(price * 1.01, 2),
            "low": round(price * 0.99, 2),
        })
    return result


def get_upcoming_ipos() -> List[Dict[str, Any]]:
    """Get upcoming IPOs in Indian market."""
    ipos = [
        {"name": "Ola Electric Mobility", "symbol": "OLA", "type": "Mainboard",
         "price_band": "₹72-76", "lot_size": 190, "open_date": "2025-08-02",
         "close_date": "2025-08-06", "status": "Upcoming", "size": "₹6,145 Cr"},
        {"name": "FirstCry (Brainbees)", "symbol": "FIRSTCRY", "type": "Mainboard",
         "price_band": "₹440-460", "lot_size": 32, "open_date": "2025-08-07",
         "close_date": "2025-08-09", "status": "Upcoming", "size": "₹18,000 Cr"},
        {"name": "Hyundai Motor India", "symbol": "HYUNDAI", "type": "Mainboard",
         "price_band": "₹1700-1800", "lot_size": 8, "open_date": "2025-08-14",
         "close_date": "2025-08-16", "status": "Upcoming", "size": "₹25,000 Cr"},
        {"name": "Niva Bupa Health Insurance", "symbol": "NIVABUPA", "type": "Mainboard",
         "price_band": "₹280-300", "lot_size": 50, "open_date": "2025-08-01",
         "close_date": "2025-08-05", "status": "Upcoming", "size": "₹3,500 Cr"},
        {"name": "BoAt Lifestyle", "symbol": "BOAT", "type": "Mainboard",
         "price_band": "₹380-400", "lot_size": 37, "open_date": "2025-07-28",
         "close_date": "2025-07-30", "status": "Upcoming", "size": "₹2,000 Cr"},
        {"name": "SME: GreenTech Solutions", "symbol": "GREENTEC", "type": "SME",
         "price_band": "₹85-90", "lot_size": 1600, "open_date": "2025-07-30",
         "close_date": "2025-08-01", "status": "Upcoming", "size": "₹45 Cr"},
        {"name": "SME: CloudFirst India", "symbol": "CLDFIRST", "type": "SME",
         "price_band": "₹120-125", "lot_size": 1000, "open_date": "2025-08-01",
         "close_date": "2025-08-04", "status": "Upcoming", "size": "₹80 Cr"},
    ]
    return ipos


def get_mutual_funds(category: str = "all") -> List[Dict[str, Any]]:
    """Get top mutual funds."""
    funds = [
        {"name": "HDFC Mid-Cap Opportunities", "category": "Mid Cap", "nav": 152.80,
         "returns_1y": 38.5, "returns_3y": 22.4, "returns_5y": 24.1, "risk": "High", "aum": "₹52,000 Cr"},
        {"name": "ICICI Prudential Technology", "category": "Sectoral", "nav": 178.20,
         "returns_1y": 42.3, "returns_3y": 25.8, "returns_5y": 28.2, "risk": "Very High", "aum": "₹12,500 Cr"},
        {"name": "SBI Bluechip Fund", "category": "Large Cap", "nav": 68.45,
         "returns_1y": 18.2, "returns_3y": 15.6, "returns_5y": 16.8, "risk": "Moderate", "aum": "₹42,000 Cr"},
        {"name": "Mirae Asset Emerging Bluechip", "category": "Mid Cap", "nav": 98.70,
         "returns_1y": 35.8, "returns_3y": 21.2, "returns_5y": 23.5, "risk": "High", "aum": "₹28,000 Cr"},
        {"name": "Axis Small Cap Fund", "category": "Small Cap", "nav": 62.30,
         "returns_1y": 45.2, "returns_3y": 28.4, "returns_5y": 30.1, "risk": "Very High", "aum": "₹22,000 Cr"},
        {"name": "Parag Parikh Flexi Cap", "category": "Flexi Cap", "nav": 72.15,
         "returns_1y": 28.5, "returns_3y": 19.8, "returns_5y": 21.2, "risk": "Moderate", "aum": "₹55,000 Cr"},
        {"name": "Nippon India Liquid Fund", "category": "Liquid", "nav": 52.80,
         "returns_1y": 7.2, "returns_3y": 6.8, "returns_5y": 6.5, "risk": "Low", "aum": "₹25,000 Cr"},
        {"name": "HDFC Corporate Bond Fund", "category": "Corporate Bond", "nav": 28.90,
         "returns_1y": 8.5, "returns_3y": 7.8, "returns_5y": 8.2, "risk": "Low", "aum": "₹18,000 Cr"},
    ]
    if category and category != "all":
        funds = [f for f in funds if f["category"].lower() == category.lower()]
    return funds


def get_bonds() -> List[Dict[str, Any]]:
    """Get bond listings."""
    return [
        {"name": "GOI 10Y Bond", "type": "Government", "coupon": "7.18%", "maturity": "2034",
         "rating": "AAA", "yield": "7.15%", "min_invest": "₹10,000"},
        {"name": "GOI 5Y Bond", "type": "Government", "coupon": "6.95%", "maturity": "2029",
         "rating": "AAA", "yield": "6.92%", "min_invest": "₹10,000"},
        {"name": "NHAI Bond", "type": "PSU", "coupon": "7.50%", "maturity": "2028",
         "rating": "AAA", "yield": "7.45%", "min_invest": "₹50,000"},
        {"name": "HDFC Ltd Bond", "type": "Corporate", "coupon": "7.80%", "maturity": "2027",
         "rating": "AAA", "yield": "7.75%", "min_invest": "₹1,00,000"},
        {"name": "Reliance Industries NCD", "type": "Corporate", "coupon": "8.10%", "maturity": "2029",
         "rating": "AAA", "yield": "8.05%", "min_invest": "₹2,00,000"},
    ]


def get_fno_data() -> Dict[str, Any]:
    """Get F&O market data."""
    indices = [
        {"name": "NIFTY 50", "ltp": 24150, "change_pct": 0.35, "oi_change": 125000},
        {"name": "BANK NIFTY", "ltp": 51200, "change_pct": 0.52, "oi_change": -85000},
        {"name": "NIFTY FIN", "ltp": 21800, "change_pct": 0.28, "oi_change": 45000},
    ]

    top_gainers_fno = []
    top_losers_fno = []
    rng = random.Random(datetime.now().hour)
    all_syms = get_all_symbols()
    for sym in all_syms[:20]:
        info = STOCK_DATA.get(sym, {})
        change = round(rng.uniform(-5, 5), 2)
        entry = {"symbol": sym.replace('.NS', ''), "ltp": round(rng.uniform(100, 5000), 2),
                 "change_pct": change, "oi_change": rng.randint(-30000, 30000)}
        if change > 0:
            top_gainers_fno.append(entry)
        else:
            top_losers_fno.append(entry)
    top_gainers_fno.sort(key=lambda x: x['change_pct'], reverse=True)
    top_losers_fno.sort(key=lambda x: x['change_pct'])
    top_gainers_fno = top_gainers_fno[:10]
    top_losers_fno = top_losers_fno[:10]

    return {
        "indices": indices,
        "top_gainers": top_gainers_fno,
        "top_losers": top_losers_fno,
        "total_ce_oi": 12500000,
        "total_pe_oi": 11800000,
        "put_call_ratio": round(11800000 / 12500000, 2),
    }


def get_corporate_fds() -> List[Dict[str, Any]]:
    """Get corporate FD options."""
    return [
        {"issuer": "HDFC Ltd", "rating": "AAA", "tenure": "36 months", "rate": "7.50%",
         "min_invest": "₹10,000", "type": "Cumulative"},
        {"issuer": "Bajaj Finance", "rating": "AAA", "tenure": "24 months", "rate": "7.85%",
         "min_invest": "₹15,000", "type": "Non-Cumulative"},
        {"issuer": "Mahindra Finance", "rating": "AAA", "tenure": "60 months", "rate": "7.70%",
         "min_invest": "₹10,000", "type": "Cumulative"},
        {"issuer": "LIC Housing Finance", "rating": "AAA", "tenure": "120 months", "rate": "7.90%",
         "min_invest": "₹25,000", "type": "Cumulative"},
        {"issuer": "Shriram Finance", "rating": "AA+", "tenure": "48 months", "rate": "8.10%",
         "min_invest": "₹10,000", "type": "Cumulative"},
    ]


def get_insurance_products() -> List[Dict[str, Any]]:
    """Get insurance product categories."""
    return [
        {"category": "Term Life Insurance", "providers": ["LIC", "HDFC Life", "ICICI Prudential"],
         "starting_premium": "₹500/month", "coverage": "₹1 Cr+", "best_for": "Income protection"},
        {"category": "Health Insurance", "providers": ["Star Health", "Niva Bupa", "Care Health"],
         "starting_premium": "₹800/month", "coverage": "₹5-10 Lakh", "best_for": "Medical expenses"},
        {"category": "ULIP", "providers": ["HDFC Life", "SBI Life", "Max Life"],
         "starting_premium": "₹3,000/month", "coverage": "Market returns + insurance", "best_for": "Growth + protection"},
        {"category": "Motor Insurance", "providers": ["Bajaj Allianz", "ICICI Lombard", "HDFC ERGO"],
         "starting_premium": "₹2,000/year", "coverage": "Vehicle damage", "best_for": "Mandatory coverage"},
    ]


def get_pms_products() -> List[Dict[str, Any]]:
    """Get PMS (Portfolio Management Services) options."""
    return [
        {"manager": "Motilal Oswal PMS", "strategy": "Value", "min_invest": "₹50 Lakh",
         "returns_1y": 32.5, "aum": "₹45,000 Cr", "risk": "High"},
        {"manager": "ICICI Securities PMS", "strategy": "Growth", "min_invest": "₹50 Lakh",
         "returns_1y": 28.8, "aum": "₹32,000 Cr", "risk": "High"},
        {"manager": "IIFL PMS", "strategy": "Multi-Cap", "min_invest": "₹50 Lakh",
         "returns_1y": 35.2, "aum": "₹28,000 Cr", "risk": "Very High"},
        {"manager": "Kotak PMS", "strategy": "Flexi Cap", "min_invest": "₹50 Lakh",
         "returns_1y": 25.6, "aum": "₹38,000 Cr", "risk": "Moderate"},
    ]


def get_mld_products() -> List[Dict[str, Any]]:
    """Get Market Linked Debentures."""
    return [
        {"issuer": "HDFC Bank", "type": "Principal Protected", "tenure": "3 years",
         "min_invest": "₹10 Lakh", "expected_return": "8-12% p.a.", "risk": "Moderate"},
        {"issuer": "ICICI Bank", "type": "Index Linked", "tenure": "2 years",
         "min_invest": "₹5 Lakh", "expected_return": "10-15% p.a.", "risk": "High"},
    ]


market_sections = {
    "get_commodities": get_commodities,
    "get_upcoming_ipos": get_upcoming_ipos,
    "get_mutual_funds": get_mutual_funds,
    "get_bonds": get_bonds,
    "get_fno_data": get_fno_data,
    "get_corporate_fds": get_corporate_fds,
    "get_insurance_products": get_insurance_products,
    "get_pms_products": get_pms_products,
    "get_mld_products": get_mld_products,
}
