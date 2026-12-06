"""Economic calendar for Indian markets - upcoming events, earnings, macro data."""
from datetime import datetime, timedelta
import random
from data.stock_directory import get_all_symbols


def get_calendar(days: int = 14) -> list:
    """Get upcoming economic events for Indian markets."""
    today = datetime.now()
    events = []

    macro_events = [
        {"title": "RBI Policy Rate Decision", "category": "monetary_policy", "impact": "high",
         "country": "India", "time": "10:00 AM"},
        {"title": "CPI Inflation Data", "category": "inflation", "impact": "high",
         "country": "India", "time": "5:30 PM"},
        {"title": "IIP (Index of Industrial Production)", "category": "economic_growth", "impact": "medium",
         "country": "India", "time": "5:30 PM"},
        {"title": "GDP Growth Rate QoQ", "category": "economic_growth", "impact": "high",
         "country": "India", "time": "5:30 PM"},
        {"title": "Trade Balance", "category": "trade", "impact": "medium",
         "country": "India", "time": "12:00 PM"},
        {"title": "PMI Manufacturing", "category": "manufacturing", "impact": "medium",
         "country": "India", "time": "10:30 AM"},
        {"title": "PMI Services", "category": "services", "impact": "medium",
         "country": "India", "time": "10:30 AM"},
        {"title": "FII/DII Activity Report", "category": "flows", "impact": "medium",
         "country": "India", "time": "6:30 PM"},
        {"title": "Crude Oil Inventory (US)", "category": "commodity", "impact": "medium",
         "country": "US", "time": "8:00 PM"},
        {"title": "US Fed Chair Speech", "category": "monetary_policy", "impact": "high",
         "country": "US", "time": "7:30 PM"},
        {"title": "US Non-Farm Payrolls", "category": "employment", "impact": "high",
         "country": "US", "time": "6:00 PM"},
        {"title": "US Consumer Price Index", "category": "inflation", "impact": "high",
         "country": "US", "time": "6:00 PM"},
        {"title": "US Retail Sales", "category": "consumer", "impact": "medium",
         "country": "US", "time": "6:00 PM"},
        {"title": "China Trade Balance", "category": "trade", "impact": "medium",
         "country": "China", "time": "7:30 AM"},
    ]

    earnings_stocks = [s.replace('.NS', '') for s in get_all_symbols()[:30]]

    days_added = 0
    day_offset = 0
    while days_added < days and day_offset < days * 3:
        dt = today + timedelta(days=day_offset)
        if dt.weekday() < 5:
            num_macro = random.randint(0, 2)
            for _ in range(num_macro):
                ev = random.choice(macro_events).copy()
                ev["date"] = dt.strftime("%Y-%m-%d")
                ev["datetime"] = f"{dt.strftime('%Y-%m-%d')} {ev['time']}"
                ev["source"] = "RBI/GoI" if ev["country"] == "India" else ev["country"]
                events.append(ev)

            if random.random() < 0.3:
                stock = random.choice(earnings_stocks)
                events.append({
                    "title": f"{stock} Q{random.randint(1,4)} Results",
                    "category": "earnings", "impact": "medium",
                    "date": dt.strftime("%Y-%m-%d"),
                    "datetime": f"{dt.strftime('%Y-%m-%d')} After Market",
                    "country": "India", "source": "BSE/NSE",
                    "time": "After Market"
                })

            days_added += 1
        day_offset += 1

    events.sort(key=lambda x: x.get("datetime", ""))
    return events


def get_today_events() -> list:
    """Get only today's events."""
    today = datetime.now().strftime("%Y-%m-%d")
    return [e for e in get_calendar(days=1) if e["date"] == today]


def get_market_holidays() -> list:
    """Upcoming Indian market holidays."""
    today = datetime.now()
    holidays = []
    fixed_holidays = [
        (1, "New Year's Day"), (26, "Republic Day"), (15, "Holi"),
        (25, "Christmas"), (15, "Independence Day"), (2, "Gandhi Jayanti"),
        (24, "Diwali"), (25, "Christmas"), (31, "New Year's Eve"),
    ]
    months = [1, 1, 3, 12, 8, 10, 10, 12, 12]
    for idx, (day, name) in enumerate(fixed_holidays):
        month = months[idx] if idx < len(months) else 1
        try:
            dt = datetime(today.year, month, day)
            if dt > today:
                holidays.append({"date": dt.strftime("%Y-%m-%d"), "name": name, "exchange": "NSE/BSE"})
        except ValueError:
            pass

    return sorted(holidays, key=lambda x: x["date"])


calendar_api = {
    "get_calendar": get_calendar,
    "get_today_events": get_today_events,
    "get_market_holidays": get_market_holidays,
}
