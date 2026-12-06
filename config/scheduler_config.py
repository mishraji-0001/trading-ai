from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger

scheduler = BackgroundScheduler()


def setup_scheduler(tasks):
    scheduler.add_job(tasks['market_scan'], CronTrigger(hour=9, minute=15, day_of_week='mon-fri'), id='market_scan_open', name='Market Scan - Opening')
    scheduler.add_job(tasks['market_scan'], CronTrigger(hour=15, minute=30, day_of_week='mon-fri'), id='market_scan_close', name='Market Scan - Closing')
    scheduler.add_job(tasks['portfolio_update'], IntervalTrigger(minutes=5), id='portfolio_update', name='Portfolio Update')
    scheduler.add_job(tasks['sentiment_check'], IntervalTrigger(minutes=30), id='sentiment_check', name='Sentiment Check')
    scheduler.add_job(tasks['technical_alerts'], IntervalTrigger(minutes=15), id='technical_alerts', name='Technical Alerts')
    scheduler.add_job(tasks['data_cleanup'], CronTrigger(hour=0, minute=0), id='data_cleanup', name='Daily Data Cleanup')
    scheduler.start()
