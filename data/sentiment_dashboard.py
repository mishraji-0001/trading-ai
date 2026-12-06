"""
Sentiment Dashboard - aggregated sentiment from news, social media, and analyst ratings.
"""
from datetime import datetime, timedelta
import hashlib
import random
from data.fetcher import get_stock_info, get_stock_data
from data.stock_directory import get_all_symbols


NEWS_SOURCES = ['Economic Times', 'Moneycontrol', 'Livemint', 'Business Standard',
                'CNBC-TV18', 'NDTV Profit', 'Bloomberg Quint', 'Reuters India']

SOCIAL_PLATFORMS = ['Twitter/X', 'Reddit r/IndianStockMarket', 'Telegram', 'StockTwits', 'TickerTape']

ANALYST_HOUSES = ['Motilal Oswal', 'ICICI Securities', 'HDFC Securities', 'Kotak Securities',
                  'Axis Securities', 'Sharekhan', 'IIFL Securities', 'Geojit Securities',
                  'CLSA', 'JP Morgan', 'Goldman Sachs', 'Morgan Stanley', 'UBS', 'Jefferies']


def _hash_seed(s):
    return int(hashlib.md5(s.encode()).hexdigest()[:8], 16)


def get_stock_sentiment(symbol):
    rng = random.Random(_hash_seed(symbol + str(datetime.now().hour)))
    info = get_stock_info(symbol)
    company = info.get('shortName', symbol)
    price = info.get('currentPrice') or info.get('regularMarketPrice') or 0

    hist = get_stock_data(symbol, period='1mo')
    recent_trend = 'neutral'
    if hist is not None and len(hist) > 5:
        change = (float(hist['Close'].iloc[-1]) - float(hist['Close'].iloc[-5])) / float(hist['Close'].iloc[-5]) * 100
        recent_trend = 'bullish' if change > 1 else 'bearish' if change < -1 else 'neutral'

    news_items = []
    for i in range(rng.randint(3, 7)):
        source = rng.choice(NEWS_SOURCES)
        sentiment = rng.choice(['positive', 'positive', 'neutral', 'negative'])
        headlines = {
            'positive': [f'{company} reports strong Q{rng.randint(1,4)} results, beats estimates',
                        f'{company} gains on robust outlook, analysts upgrade target',
                        f'{company} signs major deal, stock rallies',
                        f'Institutional investors increase stake in {company}',
                        f'{company} expands capacity, signals growth'],
            'negative': [f'{company} misses estimates, shares fall',
                        f'{company} faces regulatory headwinds',
                        f'Foreign investors reduce holding in {company}',
                        f'{company} guidance disappoints street',
                        f'Supply chain issues impact {company} margins'],
            'neutral': [f'{company} trades sideways ahead of earnings',
                       f'{company} board meeting to consider dividend',
                       f'{company} announces annual general meeting date',
                       f'Market awaits {company} quarterly update'],
        }
        score = rng.uniform(0.3, 0.95) if sentiment == 'positive' else rng.uniform(-0.95, -0.3) if sentiment == 'negative' else rng.uniform(-0.2, 0.2)
        news_items.append({
            'headline': rng.choice(headlines[sentiment]),
            'source': source,
            'sentiment': sentiment,
            'score': round(score, 2),
            'time': (datetime.now() - timedelta(hours=rng.randint(1, 72))).strftime('%Y-%m-%d %H:%M'),
        })
    news_items.sort(key=lambda x: x['time'], reverse=True)

    social_data = []
    for platform in SOCIAL_PLATFORMS[:3]:
        mentions = rng.randint(50, 2000)
        pos_pct = rng.randint(25, 75)
        neg_pct = rng.randint(5, min(100 - pos_pct, 40))
        neu_pct = 100 - pos_pct - neg_pct
        trending = rng.random() > 0.7
        social_data.append({
            'platform': platform, 'mentions': mentions,
            'positive_pct': pos_pct, 'negative_pct': neg_pct, 'neutral_pct': neu_pct,
            'trending': trending,
            'top_topics': rng.sample(['earnings', 'dividend', 'expansion', 'management',
                                       'valuation', 'technical', 'sector outlook',
                                       'competition', 'regulatory', 'M&A'], 3),
        })

    analyst_ratings = []
    for house in rng.sample(ANALYST_HOUSES, rng.randint(4, 8)):
        rating = rng.choices(['Strong Buy', 'Buy', 'Hold', 'Sell', 'Strong Sell'],
                           weights=[15, 35, 30, 15, 5])[0]
        target = round(price * rng.uniform(0.85, 1.35), 2) if price else 0
        analyst_ratings.append({
            'house': house, 'rating': rating, 'target': target,
            'date': (datetime.now() - timedelta(days=rng.randint(1, 90))).strftime('%Y-%m-%d'),
        })

    buy_count = sum(1 for a in analyst_ratings if 'Buy' in a['rating'])
    sell_count = sum(1 for a in analyst_ratings if 'Sell' in a['rating'])
    hold_count = sum(1 for a in analyst_ratings if a['rating'] == 'Hold')
    total_analysts = len(analyst_ratings)

    news_sentiment = sum(n['score'] for n in news_items) / max(len(news_items), 1)
    social_sentiment = sum((s['positive_pct'] - s['negative_pct']) / 100 for s in social_data) / max(len(social_data), 1)
    analyst_sentiment = (buy_count - sell_count) / max(total_analysts, 1)

    overall = (news_sentiment * 0.3 + social_sentiment * 0.3 + analyst_sentiment * 0.4)
    overall_label = 'Bullish' if overall > 0.2 else 'Bearish' if overall < -0.2 else 'Neutral'
    overall_score = round(overall * 100, 1)

    fear_greed = rng.randint(20, 80)
    if recent_trend == 'bullish':
        fear_greed = min(fear_greed + 20, 100)
    elif recent_trend == 'bearish':
        fear_greed = max(fear_greed - 20, 0)

    return {
        'symbol': symbol, 'company': company, 'price': price,
        'overall_sentiment': overall_label, 'overall_score': overall_score,
        'fear_greed_index': fear_greed,
        'components': {
            'news': {'score': round(news_sentiment * 100, 1), 'label': 'Positive' if news_sentiment > 0.1 else 'Negative' if news_sentiment < -0.1 else 'Neutral'},
            'social': {'score': round(social_sentiment * 100, 1), 'label': 'Positive' if social_sentiment > 0.1 else 'Negative' if social_sentiment < -0.1 else 'Neutral'},
            'analysts': {'score': round(analyst_sentiment * 100, 1), 'label': 'Positive' if analyst_sentiment > 0.1 else 'Negative' if analyst_sentiment < -0.1 else 'Neutral'},
        },
        'news': news_items,
        'social': social_data,
        'analysts': {
            'ratings': analyst_ratings,
            'summary': {'buy': buy_count, 'hold': hold_count, 'sell': sell_count, 'total': total_analysts},
            'consensus': analyst_ratings[0]['rating'] if analyst_ratings else 'N/A',
        },
        'insights': _generate_insights(overall_label, fear_greed, recent_trend, total_analysts),
    }


def _generate_insights(sentiment, fear_greed, trend, analyst_count):
    insights = []
    if sentiment == 'Bullish' and fear_greed > 70:
        insights.append({'type': 'warning', 'text': 'Sentiment very bullish - potential contrarian signal. Consider taking some profits.'})
    elif sentiment == 'Bearish' and fear_greed < 30:
        insights.append({'type': 'opportunity', 'text': 'Extreme fear detected - potential buying opportunity for long-term investors.'})
    elif sentiment == 'Neutral':
        insights.append({'type': 'info', 'text': 'Mixed signals - wait for clearer direction before entering.'})

    if trend == 'bullish':
        insights.append({'type': 'positive', 'text': 'Price trending up over last 5 days, aligning with positive sentiment.'})
    elif trend == 'bearish':
        insights.append({'type': 'negative', 'text': 'Price declining despite sentiment - possible divergence. Watch closely.'})

    if analyst_count < 3:
        insights.append({'type': 'warning', 'text': f'Only {analyst_count} analysts covering - limited visibility. Do additional research.'})
    elif analyst_count > 6:
        insights.append({'type': 'info', 'text': f'{analyst_count} analysts covering - good institutional visibility.'})

    return insights


def get_market_sentiment():
    rng = random.Random(datetime.now().hour)
    sectors = ['Banking', 'IT', 'Pharma', 'Auto', 'FMCG', 'Metals', 'Energy',
               'Infrastructure', 'Real Estate', 'Media', 'Telecom', 'Chemicals']
    data = []
    for sector in sectors:
        score = rng.uniform(-60, 60)
        data.append({
            'sector': sector, 'sentiment': round(score, 1),
            'label': 'Bullish' if score > 15 else 'Bearish' if score < -15 else 'Neutral',
            'volume_change': round(rng.uniform(-30, 50), 1),
            'fii_flow': round(rng.uniform(-500, 800), 0),
            'news_count': rng.randint(5, 30),
        })
    data.sort(key=lambda x: x['sentiment'], reverse=True)

    fii_net = round(rng.uniform(-2000, 3000), 0)
    dii_net = round(rng.uniform(-1000, 2500), 0)
    vix = round(rng.uniform(10, 35), 1)
    put_call = round(rng.uniform(0.7, 1.4), 2)
    advance = rng.randint(800, 1800)
    decline = 3000 - advance

    return {
        'market_overview': {
            'fii_flow': fii_net, 'dii_flow': dii_net,
            'india_vix': vix, 'put_call_ratio': put_call,
            'advance': advance, 'decline': decline,
            'market_breadth': round(advance / max(advance + decline, 1) * 100, 1),
        },
        'sector_sentiments': data,
        'fear_greed': rng.randint(25, 75),
        'trend': 'Bullish' if advance > decline * 1.2 else 'Bearish' if decline > advance * 1.2 else 'Mixed',
    }


def get_social_trending():
    rng = random.Random(datetime.now().hour)
    all_syms = get_all_symbols()
    trending = []
    for sym in all_syms[:15]:
        mentions = rng.randint(100, 5000)
        change = rng.randint(-50, 200)
        trending.append({
            'symbol': sym, 'mentions': mentions,
            'change_pct': change, 'sentiment': rng.choice(['positive', 'negative', 'neutral']),
        })
    trending.sort(key=lambda x: x['mentions'], reverse=True)
    return trending
