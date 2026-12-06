"""Scheduled tasks for background operations."""
from datetime import datetime
from typing import Dict, Any, List

try:
    from apscheduler.schedulers.background import BackgroundScheduler
    from apscheduler.triggers.cron import CronTrigger
    from apscheduler.triggers.interval import IntervalTrigger
    HAS_APSCHEDULER = True
except ImportError:
    HAS_APSCHEDULER = False

from config import settings
from data import fetcher, indicators, database
from ai import analyzer
from realtime.cache import cache
from realtime.sse import sse_manager


class TaskScheduler:
    """Background task scheduler."""

    def __init__(self):
        self._scheduler = None
        self._running = False

    def start(self):
        if not HAS_APSCHEDULER:
            print("[Scheduler] APScheduler not installed")
            return
        if self._running:
            return

        self._scheduler = BackgroundScheduler()

        # Market hours scan every 15 minutes
        self._scheduler.add_job(
            task_scan_watchlist,
            IntervalTrigger(minutes=15),
            id='scan_watchlist',
            name='Scan Watchlist'
        )

        # Daily analysis at market close
        self._scheduler.add_job(
            task_daily_analysis,
            CronTrigger(hour=15, minute=30, day_of_week='mon-fri'),
            id='daily_analysis',
            name='Daily Analysis'
        )

        # Market overview every 5 minutes during market hours
        self._scheduler.add_job(
            task_market_overview,
            IntervalTrigger(minutes=5),
            id='market_overview',
            name='Market Overview'
        )

        # Clean old data weekly
        self._scheduler.add_job(
            task_cleanup,
            CronTrigger(hour=2, minute=0, day_of_week='sun'),
            id='cleanup',
            name='Weekly Cleanup'
        )

        self._scheduler.start()
        self._running = True
        print("[Scheduler] Started")

    def stop(self):
        if self._scheduler:
            self._scheduler.shutdown(wait=False)
            self._running = False
            print("[Scheduler] Stopped")

    def run_now(self, task_id: str):
        if self._scheduler:
            job = self._scheduler.get_job(task_id)
            if job:
                job.func()

    @property
    def jobs(self) -> List[Dict]:
        if not self._scheduler:
            return []
        return [{
            "id": job.id,
            "name": job.name,
            "next_run": str(job.next_run_time) if job.next_run_time else None
        } for job in self._scheduler.get_jobs()]


scheduler = TaskScheduler()


def task_scan_watchlist():
    """Scan all watchlist stocks for signals."""
    try:
        symbols = database.get_watchlist()
        signals = []
        for s in symbols:
            symbol = s.get("symbol") if isinstance(s, dict) else s
            try:
                df = fetcher.get_stock_data(symbol, period="1mo")
                if df is not None and not df.empty:
                    analysis = analyzer.analyze_stock(symbol, {"prices": df["Close"].tolist(), "info": {}})
                    if analysis.get("rating", 0) >= 7:
                        signals.append({"symbol": symbol, "analysis": sse_manager.send_signal({
                            "symbol": symbol, "rating": analysis["rating"],
                            "strategy": analysis.get("strategy", "")
                        })})
            except Exception:
                pass

        cache.set("last_scan", {"time": datetime.now().isoformat(), "signals": len(signals)}, ttl=300)
    except Exception as e:
        print(f"[Task] Scan error: {e}")


def task_daily_analysis():
    """Run full analysis on watchlist at market close."""
    try:
        symbols = database.get_watchlist()
        analyses = []
        for s in symbols:
            symbol = s.get("symbol") if isinstance(s, dict) else s
            try:
                df = fetcher.get_stock_data(symbol, period="3mo")
                if df is not None and not df.empty:
                    result = analyzer.analyze_stock(symbol, {
                        "prices": df["Close"].tolist(),
                        "info": fetcher.get_stock_info(symbol) or {}
                    })
                    result["symbol"] = symbol
                    analyses.append(result)
                    database.save_analysis(result)
            except Exception:
                pass

        cache.set("daily_analysis", {
            "time": datetime.now().isoformat(),
            "count": len(analyses),
            "top": sorted(analyses, key=lambda x: x.get("rating", 0), reverse=True)[:5]
        })
        print(f"[Task] Daily analysis complete: {len(analyses)} stocks")
    except Exception as e:
        print(f"[Task] Daily analysis error: {e}")


def task_market_overview():
    """Update market overview cache."""
    from realtime.aggregator import get_market_overview
    try:
        overview = get_market_overview()
        cache.set("market_overview", overview, ttl=120)
    except Exception as e:
        print(f"[Task] Overview error: {e}")


def task_cleanup():
    """Clean old cached data."""
    try:
        database.cleanup_old_data(days=90)
        cache.clear()
        print("[Task] Cleanup complete")
    except Exception as e:
        print(f"[Task] Cleanup error: {e}")
