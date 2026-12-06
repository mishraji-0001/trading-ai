import requests
import re
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class SentimentAnalyzer:
    def __init__(self, news_api_key=None):
        self.news_api_key = news_api_key
        self.positive_words = {'surge', 'rally', 'gain', 'profit', 'bullish', 'upgrade', 'buy', 'outperform', 'strong', 'growth', 'record', 'high', 'rise', 'jump', 'soar', 'boom', 'positive', 'upbeat', 'optimistic', 'recovery', 'breakthrough', 'milestone', 'dividend', 'expansion', 'innovation', 'partnership'}
        self.negative_words = {'crash', 'fall', 'loss', 'bearish', 'downgrade', 'sell', 'underperform', 'weak', 'decline', 'drop', 'plunge', 'slump', 'collapse', 'bankruptcy', 'negative', 'pessimistic', 'recession', 'crisis', 'default', 'fraud', 'scandal', 'lawsuit', 'regulatory', 'warning', 'risk', 'debt', 'layoff'}

    def analyze_headline(self, headline):
        if not headline:
            return {'score': 0, 'confidence': 0, 'label': 'neutral'}
        words = set(re.findall(r'\b\w+\b', headline.lower()))
        positive_count = len(words & self.positive_words)
        negative_count = len(words & self.negative_words)
        total = positive_count + negative_count
        if total == 0:
            return {'score': 0, 'confidence': 0.3, 'label': 'neutral'}
        score = (positive_count - negative_count) / total
        confidence = min(0.9, 0.5 + total * 0.1)
        label = 'positive' if score > 0.2 else ('negative' if score < -0.2 else 'neutral')
        return {'score': round(score, 3), 'confidence': round(confidence, 3), 'label': label}

    def analyze_stock_news(self, symbol):
        news = self._fetch_news(symbol)
        if not news:
            return {'overall_score': 0, 'overall_confidence': 0, 'articles': [], 'label': 'neutral', 'article_count': 0}
        analyzed = []
        total_score = total_confidence = 0
        for article in news:
            headline = article.get('title', '')
            result = self.analyze_headline(headline)
            analyzed.append({'title': headline, 'source': article.get('source', {}).get('name', 'Unknown'), 'url': article.get('url', ''), 'published': article.get('publishedAt', ''), 'score': result['score'], 'confidence': result['confidence'], 'label': result['label']})
            total_score += result['score']
            total_confidence += result['confidence']
        avg_score = total_score / len(analyzed) if analyzed else 0
        avg_confidence = total_confidence / len(analyzed) if analyzed else 0
        label = 'positive' if avg_score > 0.15 else ('negative' if avg_score < -0.15 else 'neutral')
        return {'overall_score': round(avg_score, 3), 'overall_confidence': round(avg_confidence, 3), 'articles': analyzed[:10], 'label': label, 'article_count': len(analyzed)}

    def get_market_sentiment(self):
        headlines = ["Market rallies on strong earnings", "Nifty hits new high", "FII buying continues", "RBI holds rates steady", "IT sector leads gains", "Banking stocks surge", "Market profit booking", "Foreign investors increase allocation"]
        scores = [self.analyze_headline(h)['score'] for h in headlines]
        avg = sum(scores) / len(scores) if scores else 0
        return {'score': round(avg, 3), 'label': 'bullish' if avg > 0.2 else ('bearish' if avg < -0.2 else 'neutral'), 'confidence': 0.6, 'sample_headlines': headlines[:5]}

    def get_fear_greed_index(self):
        indicators = {'market_momentum': 65, 'stock_breadth': 55, 'put_call_ratio': 45, 'market_volatility': 60, 'safe_haven': 40}
        avg = sum(indicators.values()) / len(indicators)
        label = 'greed' if avg > 60 else ('neutral' if avg > 50 else ('fear' if avg > 40 else 'extreme_fear'))
        return {'value': round(avg), 'label': label, 'indicators': indicators, 'timestamp': datetime.now().isoformat()}

    def _fetch_news(self, symbol):
        clean_symbol = symbol.replace('.NS', '').replace('.BO', '')
        if self.news_api_key:
            return self._newsapi_search(clean_symbol)
        return self._generate_mock_news(clean_symbol)

    def _newsapi_search(self, query):
        try:
            response = requests.get('https://newsapi.org/v2/everything', params={'q': f'{query} stock market India', 'apiKey': self.news_api_key, 'language': 'en', 'sortBy': 'publishedAt', 'pageSize': 10}, timeout=10)
            if response.status_code == 200:
                return response.json().get('articles', [])
        except Exception as e:
            logger.error(f"NewsAPI error: {e}")
        return []

    def _generate_mock_news(self, symbol):
        templates = [f"{symbol} shares rise on positive results", f"{symbol} announces expansion plan", f"Analysts upgrade {symbol}", f"{symbol} reports strong revenue growth", f"Market bullish on {symbol} prospects"]
        return [{'title': t, 'source': {'name': 'Market News'}, 'url': f'https://example.com/news/{i}', 'publishedAt': datetime.now().isoformat()} for i, t in enumerate(templates)]


# Module-level wrapper
_analyzer = SentimentAnalyzer()


def analyze_stock_sentiment(symbol):
    return _analyzer.analyze_stock_news(symbol)


def get_market_sentiment():
    return _analyzer.get_market_sentiment()
