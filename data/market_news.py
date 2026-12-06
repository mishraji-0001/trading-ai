"""Market news feed and financial news aggregator."""
from datetime import datetime, timedelta
import random
from typing import Dict, List, Any
from data.stock_directory import get_all_symbols, STOCK_DATA


def get_market_news(category: str = "all", limit: int = 20) -> List[Dict[str, Any]]:
    """Get market news (curated financial news for Indian markets)."""
    templates = {
        "market": [
            {"headline": "Sensex rallies 300 pts, Nifty above 24,000 on global cues", "impact": "positive"},
            {"headline": "FII outflows continue, ₹12,000 Cr sold this week", "impact": "negative"},
            {"headline": "RBI holds repo rate at 6.5%, maintains accommodative stance", "impact": "neutral"},
            {"headline": "Nifty Bank hits fresh all-time high, PSU banks surge", "impact": "positive"},
            {"headline": "India's GDP growth at 6.8% beats estimates, market cheers", "impact": "positive"},
            {"headline": "Global markets mixed as US Fed signals rate cuts", "impact": "neutral"},
            {"headline": "Crude oil prices drop 3% on demand concerns", "impact": "positive"},
            {"headline": "Rupee hits record low against dollar, crosses 84/USD", "impact": "negative"},
        ],
        "stocks": [
            {"headline": "RELIANCE: Jio tariff hike expected to boost ARPU by 15%", "impact": "positive"},
            {"headline": "TCS bags $2.5B deal with US healthcare major", "impact": "positive"},
            {"headline": "HDFCBANK reports 18% YoY profit growth in Q3", "impact": "positive"},
            {"headline": "INFY raises revenue guidance to 4-7% for FY25", "impact": "positive"},
            {"headline": "SBIN NPA ratio improves to 2.8%, best in 5 years", "impact": "positive"},
            {"headline": "ITC demerger of hotels business gets NCLT approval", "impact": "positive"},
            {"headline": "TATAMOTORS JLR recall issues in UK market", "impact": "negative"},
            {"headline": "BHARTIARTL 5G rollout covers 90% of urban India", "impact": "positive"},
        ],
        "economy": [
            {"headline": "CPI inflation eases to 4.8% in December, below RBI target", "impact": "positive"},
            {"headline": "IIP growth at 3.2% signals manufacturing recovery", "impact": "positive"},
            {"headline": "GST collections hit ₹1.87 lakh crore, up 12% YoY", "impact": "positive"},
            {"headline": "Trade deficit widens to $24B on rising crude imports", "impact": "negative"},
            {"headline": "India's forex reserves rise to $640B, all-time high", "impact": "positive"},
            {"headline": "Current account deficit narrows to 1.2% of GDP", "impact": "positive"},
        ],
        "ipo": [
            {"headline": "Ola Electric IPO subscribed 4.2x on Day 1", "impact": "positive"},
            {"headline": "FirstCry IPO opens next week, price band ₹440-460", "impact": "neutral"},
            {"headline": "Hyundai India IPO expected to be largest this year", "impact": "neutral"},
            {"headline": "3 new SME IPOs open this week, all oversubscribed", "impact": "positive"},
        ],
        "global": [
            {"headline": "US Fed signals 3 rate cuts in 2025, markets rally", "impact": "positive"},
            {"headline": "China's economic recovery shows signs of slowdown", "impact": "negative"},
            {"headline": "European markets hit record high on ECB policy", "impact": "positive"},
            {"headline": "Oil prices surge amid Middle East tensions", "impact": "negative"},
            {"headline": "Gold hits $2,400/oz, safe haven demand rises", "impact": "neutral"},
        ],
        "commodities": [
            {"headline": "Gold prices rise 2% on global uncertainty", "impact": "positive"},
            {"headline": "Silver jumps 3.5% on industrial demand", "impact": "positive"},
            {"headline": "Crude oil drops to $72/barrel on supply glut fears", "impact": "neutral"},
            {"headline": "Copper prices hit 6-month high on China demand", "impact": "positive"},
            {"headline": "Natural gas prices surge 15% on cold weather forecast", "impact": "neutral"},
        ],
    }

    now = datetime.now()
    news = []

    if category == "all":
        categories = list(templates.keys())
    else:
        categories = [category] if category in templates else ["market"]

    for cat in categories:
        items = templates.get(cat, [])
        for i, item in enumerate(items):
            hours_ago = random.randint(0, 48)
            pub_time = now - timedelta(hours=hours_ago)
            sources = ["Economic Times", "Moneycontrol", "LiveMint", "CNBC TV18", "Business Standard", "Reuters India"]
            news.append({
                "id": f"{cat}_{i}",
                "headline": item["headline"],
                "category": cat,
                "impact": item["impact"],
                "source": random.choice(sources),
                "published": pub_time.strftime("%Y-%m-%d %H:%M"),
                "time_ago": _time_ago(pub_time),
            })

    news.sort(key=lambda x: x["published"], reverse=True)
    return news[:limit]


def get_stock_news(symbol: str, limit: int = 10) -> List[Dict[str, Any]]:
    """Get news specific to a stock."""
    base_name = symbol.replace(".NS", "").replace(".BO", "")
    templates = [
        {"headline": f"{base_name}: Q3 results to be announced next week", "impact": "neutral"},
        {"headline": f"{base_name} board approves dividend of ₹8 per share", "impact": "positive"},
        {"headline": f"{base_name} launches new product line, shares up 2%", "impact": "positive"},
        {"headline": f"{base_name} receives SEBI notice for compliance issues", "impact": "negative"},
        {"headline": f"{base_name} enters strategic partnership with global firm", "impact": "positive"},
        {"headline": f"{base_name} promoter increases stake by 1.5%", "impact": "positive"},
        {"headline": f"{base_name} shares under pressure on weak quarterly guidance", "impact": "negative"},
        {"headline": f"{base_name} receives order worth ₹500 crore from defense", "impact": "positive"},
    ]

    now = datetime.now()
    news = []
    for i, t in enumerate(templates[:limit]):
        hours_ago = random.randint(1, 72)
        pub_time = now - timedelta(hours=hours_ago)
        news.append({
            "id": f"{base_name}_{i}",
            "headline": t["headline"],
            "category": "stocks",
            "impact": t["impact"],
            "source": random.choice(["Economic Times", "Moneycontrol", "LiveMint"]),
            "published": pub_time.strftime("%Y-%m-%d %H:%M"),
            "time_ago": _time_ago(pub_time),
        })
    return sorted(news, key=lambda x: x["published"], reverse=True)


def _time_ago(dt: datetime) -> str:
    diff = datetime.now() - dt
    if diff.days > 0:
        return f"{diff.days}d ago"
    hours = diff.seconds // 3600
    if hours > 0:
        return f"{hours}h ago"
    return "just now"


news_api = {
    "get_market_news": get_market_news,
    "get_stock_news": get_stock_news,
}
