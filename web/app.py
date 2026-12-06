"""Main Flask application with all API routes."""
import os
import json
import secrets
from datetime import datetime
from functools import wraps
from typing import Dict, Any

from flask import (Flask, render_template, jsonify, request, Response,
                   session, send_from_directory)

from config import settings
from data import fetcher, indicators, sentiment, stock_directory, screener, database
from ai import analyzer, reporter
from ai.backtester import backtesting_engine
from ai.predictor import prediction_engine
from ai.risk_detector import risk_detector
from ai.pattern_detector import detect_patterns, summarize_patterns
from data.calendar_api import get_calendar, get_today_events, get_market_holidays
from data.company_analyzer import (get_company_overview, get_resistance_support,
                                    get_shareholding_pattern, get_corporate_actions, get_similar_stocks)
from data.market_news import get_market_news, get_stock_news
from data.market_sections import (get_commodities, get_upcoming_ipos, get_mutual_funds,
                                   get_bonds, get_fno_data, get_corporate_fds,
                                   get_insurance_products, get_pms_products, get_mld_products)
from trading.paper_trading import (get_account as paper_account, place_order as paper_place_order,
                                   get_positions as paper_positions, get_trade_history as paper_history,
                                   get_summary as paper_summary, reset_account as paper_reset)
from trading.calculators import calculate_brokerage, calculate_margin, get_broker_list, get_margin_info
from ai.trade_assistant import trade_assistant
from ai.regime_detector import regime_detector
from ai.smart_alerts import smart_alerts_api
from data.correlation import correlation_api
from data.multi_timeframe import multi_timeframe
from data.volume_analysis import volume_analysis_api
from trading.options_builder import (build_strategy, get_all_strategies, get_option_chain, analyze_option)
from data.earnings import get_upcoming_earnings, get_stock_earnings, get_earnings_heatmap
from data.sentiment_dashboard import get_stock_sentiment, get_market_sentiment, get_social_trending
from trading.tax_optimizer import (calculate_capital_gains, calculate_transaction_costs,
                                   detect_wash_sales, suggest_tax_harvesting, get_tax_regime_comparison)
from realtime.websocket_streamer import get_ws_stats
from realtime.streamer import streamer
from realtime.aggregator import aggregator
from realtime.cache import cache, cached
from realtime.sse import sse_manager
from scheduler.tasks import scheduler
from scheduler.alerts import alert_manager
from security.auth import auth_manager, require_auth, require_admin
from security.validator import validate_symbol, validate_username, sanitize_string
from security.rate_limiter import auth_rate_limit, api_rate_limit, read_only_rate_limit
from security.monitor import security_monitor
from security.logger import security_logger


def _get_user_id():
    """Get numeric user ID from JWT subject (username)."""
    username = request.user.get("sub", "admin") if hasattr(request, 'user') else "admin"
    return username


def create_app() -> Flask:
    app = Flask(__name__, static_folder="static", template_folder="templates")
    app.secret_key = settings.JWT_SECRET_KEY

    from security.cors import configure_cors
    configure_cors(app)

    app.config["SESSION_COOKIE_SECURE"] = False
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

    register_routes(app)
    scheduler.start()
    streamer.start(interval=60)

    return app


def register_routes(app: Flask):

    @app.route("/")
    def index():
        return render_template("index.html")

    @app.route("/api/health")
    def health():
        return jsonify({
            "status": "healthy",
            "version": "1.0.0",
            "scheduler": scheduler.jobs
        })

    # ── Auth ──────────────────────────────────────────────

    @app.route("/api/auth/login", methods=["POST"])
    @auth_rate_limit()
    def login():
        data = request.get_json(silent=True)
        if not data:
            return jsonify({"error": "No data provided"}), 400
        username = sanitize_string(data.get("username", ""))
        password = data.get("password", "")
        if not username or not password:
            return jsonify({"error": "Username and password required"}), 400
        success, msg, result = auth_manager.authenticate(username, password)
        if success:
            security_monitor.record_request(request.remote_addr, "/api/auth/login", 200)
            return jsonify(result)
        security_monitor.record_request(request.remote_addr, "/api/auth/login", 401)
        return jsonify({"error": msg}), 401

    @app.route("/api/auth/register", methods=["POST"])
    @auth_rate_limit()
    def register():
        data = request.get_json(silent=True)
        if not data:
            return jsonify({"error": "No data provided"}), 400
        username = sanitize_string(data.get("username", ""))
        password = data.get("password", "")
        if not validate_username(username):
            return jsonify({"error": "Invalid username (3-30 chars, alphanumeric)"}), 400
        success, msg = auth_manager.register(username, password)
        if success:
            return jsonify({"message": msg}), 201
        return jsonify({"error": msg}), 400

    @app.route("/api/auth/refresh", methods=["POST"])
    def refresh_token():
        data = request.get_json(silent=True)
        refresh_token = data.get("refresh_token", "") if data else ""
        success, new_token = auth_manager.refresh_access_token(refresh_token)
        if success:
            return jsonify({"token": new_token})
        return jsonify({"error": "Invalid refresh token"}), 401

    @app.route("/api/auth/me")
    @require_auth
    def get_me():
        user = auth_manager.get_user(request.user.get("sub"))
        return jsonify(user or {"error": "User not found"})

    # ── Stocks ────────────────────────────────────────────

    @app.route("/api/stocks")
    @read_only_rate_limit()
    def list_stocks():
        search = request.args.get("search", "").upper()
        sector = request.args.get("sector", "")
        stocks = stock_directory.get_all_stocks()
        if search:
            stocks = [s for s in stocks if search in s["symbol"] or search in s.get("name", "")]
        if sector:
            stocks = [s for s in stocks if s.get("sector") == sector]
        return jsonify({"stocks": stocks, "count": len(stocks)})

    @app.route("/api/stocks/symbols")
    @read_only_rate_limit()
    def all_symbols():
        return jsonify({"symbols": stock_directory.get_all_symbols()})

    @app.route("/api/stocks/<symbol>")
    @read_only_rate_limit()
    def get_stock(symbol):
        symbol = symbol.upper()
        if not validate_symbol(symbol):
            return jsonify({"error": "Invalid symbol"}), 400
        snapshot = aggregator.get_stock_snapshot(symbol)
        return jsonify(snapshot)

    @app.route("/api/stocks/<symbol>/history")
    @read_only_rate_limit()
    def get_history(symbol):
        symbol = symbol.upper()
        period = request.args.get("period", "1mo")
        try:
            df = fetcher.get_stock_data(symbol, period=period)
            if df is None or df.empty:
                return jsonify({"error": "No data found"}), 404
            # Convert DataFrame to JSON-safe format
            dates = []
            if hasattr(df.index, 'strftime'):
                dates = df.index.strftime("%Y-%m-%d").tolist()
            elif 'Date' in df.columns:
                dates = df['Date'].astype(str).tolist()
            else:
                dates = [str(i) for i in range(len(df))]
            data = {
                "dates": dates,
                "open": [round(float(x), 2) for x in df["Open"].tolist()],
                "high": [round(float(x), 2) for x in df["High"].tolist()],
                "low": [round(float(x), 2) for x in df["Low"].tolist()],
                "close": [round(float(x), 2) for x in df["Close"].tolist()],
                "volume": [int(x) for x in df["Volume"].tolist()],
            }
            return jsonify(data)
        except Exception as e:
            return jsonify({"error": str(e)}), 500

    @app.route("/api/stocks/<symbol>/indicators")
    @read_only_rate_limit()
    def get_indicators(symbol):
        symbol = symbol.upper()
        try:
            df = fetcher.get_stock_data(symbol, period="3mo")
            if df is None or df.empty:
                return jsonify({"error": "No data"}), 404
            result = indicators.calculate_all(df)
            # Convert DataFrame to dict for JSON
            if hasattr(result, 'to_dict'):
                last_row = result.iloc[-1] if len(result) > 0 else result
                out = {}
                for col in result.columns:
                    val = last_row[col]
                    if hasattr(val, 'item'):
                        val = val.item()
                    try:
                        float(val)
                        out[col] = round(float(val), 4)
                    except (TypeError, ValueError):
                        out[col] = str(val)
                return jsonify(out)
            return jsonify(result)
        except Exception as e:
            return jsonify({"error": str(e)}), 500

    @app.route("/api/stocks/<symbol>/signals")
    @read_only_rate_limit()
    def get_signals(symbol):
        symbol = symbol.upper()
        try:
            df = fetcher.get_stock_data(symbol, period="3mo")
            if df is None or df.empty:
                return jsonify({"error": "No data"}), 404
            df = indicators.calculate_all(df)
            signals = indicators.generate_signals(df)
            # Ensure JSON-safe
            return jsonify(signals)
        except Exception as e:
            return jsonify({"error": str(e)}), 500

    @app.route("/api/stocks/<symbol>/analyze")
    @api_rate_limit()
    def analyze_stock(symbol):
        symbol = symbol.upper()
        if not validate_symbol(symbol):
            return jsonify({"error": "Invalid symbol"}), 400
        try:
            df = fetcher.get_stock_data(symbol, period="3mo")
            info = fetcher.get_stock_info(symbol) or {}
            prices = df["Close"].tolist() if df is not None and not df.empty else []
            result = analyzer.analyze_stock(symbol, {"prices": prices, "info": info})
            return jsonify(result)
        except Exception as e:
            return jsonify({"error": str(e)}), 500

    @app.route("/api/stocks/<symbol>/report")
    @api_rate_limit()
    def get_report(symbol):
        symbol = symbol.upper()
        try:
            df = fetcher.get_stock_data(symbol, period="3mo")
            info = fetcher.get_stock_info(symbol) or {}
            prices = df["Close"].tolist() if df is not None and not df.empty else []
            analysis = analyzer.analyze_stock(symbol, {"prices": prices, "info": info})
            report_text = reporter.generate_analysis_report(symbol, analysis)
            return jsonify({"report": report_text, "data": analysis})
        except Exception as e:
            return jsonify({"error": str(e)}), 500

    @app.route("/api/stocks/<symbol>/sentiment")
    @read_only_rate_limit()
    def get_sentiment(symbol):
        symbol = symbol.upper()
        try:
            result = sentiment.analyze_stock_sentiment(symbol)
            return jsonify(result)
        except Exception as e:
            return jsonify({"error": str(e)}), 500

    # ── Watchlist ─────────────────────────────────────────

    @app.route("/api/watchlist")
    @require_auth
    @read_only_rate_limit()
    def get_watchlist():
        user_id = _get_user_id()
        items = database.get_watchlist(user_id)
        return jsonify({"watchlist": items})

    @app.route("/api/watchlist", methods=["POST"])
    @require_auth
    @api_rate_limit()
    def add_to_watchlist():
        user_id = _get_user_id()
        data = request.get_json(silent=True)
        symbol = sanitize_string((data or {}).get("symbol", "")).upper()
        if not validate_symbol(symbol):
            return jsonify({"error": "Invalid symbol"}), 400
        try:
            database.add_to_watchlist(user_id, symbol)
            streamer.add_symbol(symbol)
            return jsonify({"message": f"{symbol} added to watchlist"}), 201
        except Exception as e:
            return jsonify({"error": str(e)}), 500

    @app.route("/api/watchlist/<symbol>", methods=["DELETE"])
    @require_auth
    def remove_from_watchlist(symbol):
        user_id = _get_user_id()
        symbol = symbol.upper()
        try:
            database.remove_from_watchlist(user_id, symbol)
            return jsonify({"message": f"{symbol} removed"})
        except Exception as e:
            return jsonify({"error": str(e)}), 500

    # ── Screener ──────────────────────────────────────────

    @app.route("/api/screener/run", methods=["POST"])
    @api_rate_limit()
    def run_screener():
        data = request.get_json(silent=True) or {}
        screen_name = data.get("screen", "top_gainers")
        custom_criteria = data.get("criteria")
        try:
            if custom_criteria:
                results = screener.custom_screen(custom_criteria)
            else:
                results = screener.run_screen(screen_name)
            return jsonify(results)
        except Exception as e:
            return jsonify({"error": str(e), "results": []}), 500

    @app.route("/api/screener/presets")
    @read_only_rate_limit()
    def get_presets():
        return jsonify({"presets": list(screener.PRESET_SCREENS.keys())})

    # ── Portfolio ─────────────────────────────────────────

    @app.route("/api/portfolio")
    @require_auth
    @read_only_rate_limit()
    def get_portfolio():
        user_id = _get_user_id()
        holdings = database.get_portfolio(user_id)
        return jsonify({"holdings": holdings})

    @app.route("/api/portfolio", methods=["POST"])
    @require_auth
    @api_rate_limit()
    def add_holding():
        user_id = _get_user_id()
        data = request.get_json(silent=True)
        if not data:
            return jsonify({"error": "No data"}), 400
        symbol = sanitize_string(data.get("symbol", "")).upper()
        quantity = data.get("quantity", 0)
        buy_price = data.get("buy_price", 0)
        if not validate_symbol(symbol):
            return jsonify({"error": "Invalid symbol"}), 400
        try:
            database.add_holding(user_id, symbol, int(quantity), float(buy_price))
            return jsonify({"message": "Holding added"}), 201
        except Exception as e:
            return jsonify({"error": str(e)}), 500

    @app.route("/api/portfolio/<symbol>", methods=["DELETE"])
    @require_auth
    def remove_holding(symbol):
        user_id = _get_user_id()
        try:
            database.remove_holding(user_id, symbol.upper())
            return jsonify({"message": f"{symbol.upper()} removed"})
        except Exception as e:
            return jsonify({"error": str(e)}), 500

    # ── Alerts ────────────────────────────────────────────

    @app.route("/api/alerts")
    @require_auth
    def get_alerts():
        user_id = _get_user_id()
        alerts = alert_manager.get_user_alerts(user_id)
        return jsonify({"alerts": alerts})

    @app.route("/api/alerts", methods=["POST"])
    @require_auth
    @api_rate_limit()
    def create_alert():
        user_id = _get_user_id()
        data = request.get_json(silent=True)
        if not data:
            return jsonify({"error": "No data"}), 400
        symbol = sanitize_string(data.get("symbol", "")).upper()
        alert_type = data.get("type", "price")
        condition = data.get("condition", "above")
        value = data.get("value", 0)
        if not validate_symbol(symbol):
            return jsonify({"error": "Invalid symbol"}), 400
        alert = alert_manager.create_alert(user_id, symbol, alert_type, condition, float(value))
        return jsonify(alert), 201

    @app.route("/api/alerts/<alert_id>", methods=["DELETE"])
    @require_auth
    def delete_alert(alert_id):
        user_id = _get_user_id()
        alert_manager.delete_alert(user_id, alert_id)
        return jsonify({"message": "Alert deleted"})

    # ── Market ────────────────────────────────────────────

    @app.route("/api/market/overview")
    @read_only_rate_limit()
    def market_overview():
        overview = aggregator.get_market_overview()
        return jsonify(overview)

    @app.route("/api/market/indices")
    @read_only_rate_limit()
    def market_indices():
        overview = aggregator.get_market_overview()
        return jsonify(overview.get("indices", []))

    # ── Admin ─────────────────────────────────────────────

    @app.route("/api/security/monitor")
    @require_auth
    @require_admin
    def security_monitoring():
        return jsonify(security_monitor.get_threat_summary())

    @app.route("/api/security/logs")
    @require_auth
    @require_admin
    def security_logs():
        event_type = request.args.get("type")
        limit = int(request.args.get("limit", 100))
        events = security_logger.get_events(event_type, limit)
        return jsonify({"events": events})

    @app.route("/api/scheduler/jobs")
    @require_auth
    @require_admin
    def scheduler_jobs():
        return jsonify({"jobs": scheduler.jobs})

    @app.route("/api/scheduler/run/<task_id>", methods=["POST"])
    @require_auth
    @require_admin
    def run_task(task_id):
        try:
            scheduler.run_now(task_id)
            return jsonify({"message": f"Task {task_id} triggered"})
        except Exception as e:
            return jsonify({"error": str(e)}), 500

    @app.route("/api/cache/stats")
    @require_auth
    @require_admin
    def cache_stats():
        return jsonify({"size": cache.size})

    @app.route("/api/cache/clear", methods=["POST"])
    @require_auth
    @require_admin
    def clear_cache():
        cache.clear()
        return jsonify({"message": "Cache cleared"})

    # ── SSE Stream ────────────────────────────────────────

    @app.route("/api/stream/<client_id>")
    def stream(client_id):
        def event_stream():
            q = sse_manager.create_client(client_id)
            try:
                while True:
                    try:
                        msg = q.get(timeout=30)
                        yield msg
                    except:
                        yield ": keepalive\n\n"
            except GeneratorExit:
                sse_manager.remove_client(client_id)
        return Response(event_stream(), mimetype="text/event-stream")

    @app.route("/api/sectors")
    @read_only_rate_limit()
    def get_sectors():
        sectors = stock_directory.get_sectors()
        return jsonify({"sectors": sectors})

    @app.route("/api/report/portfolio")
    @require_auth
    @api_rate_limit()
    def portfolio_report():
        user_id = _get_user_id()
        holdings = database.get_portfolio(user_id)
        if not holdings:
            return jsonify({"report": "No holdings found"})
        analysis = analyzer.analyze_portfolio(holdings)
        summary = reporter.generate_portfolio_summary(analysis.get("analyses", []))
        return jsonify({"summary": summary, "analysis": analysis})

    # ── Prediction Engine ──────────────────────────────────

    @app.route("/api/predict/<symbol>")
    @api_rate_limit()
    def predict_stock(symbol):
        symbol = symbol.upper()
        if not validate_symbol(symbol):
            return jsonify({"error": "Invalid symbol"}), 400
        try:
            df = fetcher.get_stock_data(symbol, period="3mo")
            if df is None or df.empty:
                return jsonify({"error": "No data available"}), 404
            prices = df["Close"].tolist()
            volumes = df["Volume"].tolist() if "Volume" in df.columns else None
            result = prediction_engine.predict(symbol, prices, volumes)
            return jsonify(result)
        except Exception as e:
            return jsonify({"error": str(e)}), 500

    @app.route("/api/predict/<symbol>/train", methods=["POST"])
    @api_rate_limit()
    def train_prediction(symbol):
        symbol = symbol.upper()
        if not validate_symbol(symbol):
            return jsonify({"error": "Invalid symbol"}), 400
        try:
            df = fetcher.get_stock_data(symbol, period="1y")
            if df is None or df.empty:
                return jsonify({"error": "No data for training"}), 404
            prices = df["Close"].tolist()
            result = prediction_engine.train_from_csv(symbol, prices)
            return jsonify(result)
        except Exception as e:
            return jsonify({"error": str(e)}), 500

    @app.route("/api/predict/<symbol>/accuracy")
    @read_only_rate_limit()
    def prediction_accuracy(symbol):
        symbol = symbol.upper()
        try:
            result = prediction_engine.get_accuracy_report(symbol)
            return jsonify(result)
        except Exception as e:
            return jsonify({"error": str(e)}), 500

    # ── Risk Detection ────────────────────────────────────

    @app.route("/api/risk/<symbol>")
    @api_rate_limit()
    def risk_analysis(symbol):
        symbol = symbol.upper()
        if not validate_symbol(symbol):
            return jsonify({"error": "Invalid symbol"}), 400
        try:
            df = fetcher.get_stock_data(symbol, period="3mo")
            if df is None or df.empty:
                return jsonify({"error": "No data"}), 404
            prices = df["Close"].tolist()
            volumes = df["Volume"].tolist() if "Volume" in df.columns else None
            result = risk_detector.analyze(symbol, prices, volumes)
            return jsonify(result)
        except Exception as e:
            return jsonify({"error": str(e)}), 500

    @app.route("/api/risk/<symbol>/trend")
    @read_only_rate_limit()
    def risk_trend(symbol):
        symbol = symbol.upper()
        try:
            result = risk_detector.get_risk_trend(symbol)
            return jsonify(result)
        except Exception as e:
            return jsonify({"error": str(e)}), 500

    # ── Pattern Detection ─────────────────────────────────

    @app.route("/api/patterns/<symbol>")
    @read_only_rate_limit()
    def detect_stock_patterns(symbol):
        symbol = symbol.upper()
        try:
            df = fetcher.get_stock_data(symbol, period="3mo")
            if df is None or df.empty:
                return jsonify({"error": "No data"}), 404
            o = df["Open"].tolist()
            h = df["High"].tolist()
            l = df["Low"].tolist()
            c = df["Close"].tolist()
            dates = df.index.strftime("%Y-%m-%d").tolist() if hasattr(df.index, 'strftime') else [str(i) for i in range(len(c))]
            patterns = detect_patterns(o, h, l, c)
            for p in patterns:
                p["date"] = dates[p["index"]] if p["index"] < len(dates) else "unknown"
            summary = summarize_patterns(patterns)
            return jsonify(summary)
        except Exception as e:
            return jsonify({"error": str(e)}), 500

    # ── Economic Calendar ─────────────────────────────────

    @app.route("/api/calendar")
    @read_only_rate_limit()
    def economic_calendar():
        days = int(request.args.get("days", 14))
        events = get_calendar(days=min(days, 30))
        return jsonify({"events": events, "count": len(events)})

    @app.route("/api/calendar/today")
    @read_only_rate_limit()
    def today_calendar():
        events = get_today_events()
        return jsonify({"events": events})

    @app.route("/api/calendar/holidays")
    @read_only_rate_limit()
    def market_holidays():
        holidays = get_market_holidays()
        return jsonify({"holidays": holidays})

    # ── Paper Trading ─────────────────────────────────────

    @app.route("/api/paper/account")
    @read_only_rate_limit()
    def paper_account_info():
        return jsonify(paper_account())

    @app.route("/api/paper/order", methods=["POST"])
    @api_rate_limit()
    def paper_order():
        data = request.get_json(silent=True)
        if not data:
            return jsonify({"error": "No data"}), 400
        symbol = sanitize_string(data.get("symbol", "")).upper()
        side = data.get("side", "").upper()
        qty = int(data.get("qty", 0))
        price = float(data.get("price", 0))
        if not validate_symbol(symbol) or side not in ("BUY", "SELL"):
            return jsonify({"error": "Invalid order"}), 400
        result = paper_place_order(symbol, side, qty, price)
        if "error" in result:
            return jsonify(result), 400
        return jsonify(result), 201

    @app.route("/api/paper/positions")
    @read_only_rate_limit()
    def paper_pos():
        return jsonify({"positions": paper_positions()})

    @app.route("/api/paper/history")
    @read_only_rate_limit()
    def paper_hist():
        limit = int(request.args.get("limit", 50))
        return jsonify({"trades": paper_history(limit)})

    @app.route("/api/paper/summary")
    @read_only_rate_limit()
    def paper_sum():
        return jsonify(paper_summary())

    @app.route("/api/paper/reset", methods=["POST"])
    @api_rate_limit()
    def paper_reset_acc():
        return jsonify(paper_reset())

    # ── Backtesting ───────────────────────────────────────

    @app.route("/api/backtest/strategies")
    @read_only_rate_limit()
    def list_strategies():
        return jsonify({"strategies": backtesting_engine["get_strategies"]()})

    @app.route("/api/backtest/run", methods=["POST"])
    @api_rate_limit()
    def run_backtest():
        data = request.get_json(silent=True)
        if not data:
            return jsonify({"error": "No data"}), 400
        symbol = sanitize_string(data.get("symbol", "")).upper()
        strategy = data.get("strategy", "sma_crossover")
        params = data.get("params", {})
        initial = float(data.get("initial_capital", 1000000))
        if not validate_symbol(symbol):
            return jsonify({"error": "Invalid symbol"}), 400
        try:
            df = fetcher.get_stock_data(symbol, period="1y")
            if df is None or df.empty:
                return jsonify({"error": "No data"}), 404
            closes = df["Close"].tolist()
            result = backtesting_engine["run_backtest"](symbol, strategy, closes, initial, params)
            return jsonify(result)
        except Exception as e:
            return jsonify({"error": str(e)}), 500

    # ── Company Deep Dive ─────────────────────────────────

    @app.route("/api/company/<symbol>/overview")
    @read_only_rate_limit()
    def company_overview(symbol):
        symbol = symbol.upper()
        if not validate_symbol(symbol):
            return jsonify({"error": "Invalid symbol"}), 400
        result = get_company_overview(symbol)
        return jsonify(result)

    @app.route("/api/company/<symbol>/resistance-support")
    @read_only_rate_limit()
    def company_resistance_support(symbol):
        symbol = symbol.upper()
        if not validate_symbol(symbol):
            return jsonify({"error": "Invalid symbol"}), 400
        result = get_resistance_support(symbol)
        return jsonify(result)

    @app.route("/api/company/<symbol>/shareholding")
    @read_only_rate_limit()
    def company_shareholding(symbol):
        symbol = symbol.upper()
        if not validate_symbol(symbol):
            return jsonify({"error": "Invalid symbol"}), 400
        result = get_shareholding_pattern(symbol)
        return jsonify(result)

    @app.route("/api/company/<symbol>/corporate-actions")
    @read_only_rate_limit()
    def company_corporate_actions(symbol):
        symbol = symbol.upper()
        if not validate_symbol(symbol):
            return jsonify({"error": "Invalid symbol"}), 400
        result = get_corporate_actions(symbol)
        return jsonify({"actions": result})

    @app.route("/api/company/<symbol>/similar")
    @read_only_rate_limit()
    def company_similar(symbol):
        symbol = symbol.upper()
        if not validate_symbol(symbol):
            return jsonify({"error": "Invalid symbol"}), 400
        result = get_similar_stocks(symbol)
        return jsonify({"similar": result})

    # ── Calculators ───────────────────────────────────────

    @app.route("/api/calculator/brokers")
    @read_only_rate_limit()
    def calculator_brokers():
        return jsonify({"brokers": get_broker_list()})

    @app.route("/api/calculator/brokerage", methods=["POST"])
    @read_only_rate_limit()
    def calculator_brokerage():
        data = request.get_json(silent=True)
        if not data:
            return jsonify({"error": "No data"}), 400
        broker = data.get("broker", "zerodha")
        segment = data.get("segment", "equity_delivery")
        side = data.get("side", "buy")
        price = float(data.get("price", 0))
        quantity = int(data.get("quantity", 0))
        if price <= 0 or quantity <= 0:
            return jsonify({"error": "Invalid price or quantity"}), 400
        result = calculate_brokerage(broker, segment, side, price, quantity)
        return jsonify(result)

    @app.route("/api/calculator/margin", methods=["POST"])
    @read_only_rate_limit()
    def calculator_margin():
        data = request.get_json(silent=True)
        if not data:
            return jsonify({"error": "No data"}), 400
        price = float(data.get("price", 0))
        quantity = int(data.get("quantity", 0))
        segment = data.get("segment", "equity_intraday")
        product = data.get("product", "MIS")
        if price <= 0 or quantity <= 0:
            return jsonify({"error": "Invalid price or quantity"}), 400
        result = calculate_margin(price, quantity, segment, product)
        return jsonify(result)

    @app.route("/api/calculator/margin-info")
    @read_only_rate_limit()
    def calculator_margin_info():
        return jsonify(get_margin_info())

    # ── Market News ───────────────────────────────────────

    @app.route("/api/news")
    @read_only_rate_limit()
    def market_news():
        category = request.args.get("category", "all")
        limit = int(request.args.get("limit", 20))
        news = get_market_news(category, limit)
        return jsonify({"news": news, "count": len(news)})

    @app.route("/api/news/<symbol>")
    @read_only_rate_limit()
    def stock_news(symbol):
        symbol = symbol.upper()
        limit = int(request.args.get("limit", 10))
        news = get_stock_news(symbol, limit)
        return jsonify({"news": news, "count": len(news)})

    # ── Market Sections ───────────────────────────────────

    @app.route("/api/sections/commodities")
    @read_only_rate_limit()
    def commodities():
        return jsonify({"commodities": get_commodities()})

    @app.route("/api/sections/ipos")
    @read_only_rate_limit()
    def ipos():
        return jsonify({"ipos": get_upcoming_ipos()})

    @app.route("/api/sections/mutual-funds")
    @read_only_rate_limit()
    def mutual_funds():
        category = request.args.get("category", "all")
        return jsonify({"funds": get_mutual_funds(category)})

    @app.route("/api/sections/bonds")
    @read_only_rate_limit()
    def bonds():
        return jsonify({"bonds": get_bonds()})

    @app.route("/api/sections/fno")
    @read_only_rate_limit()
    def fno_data():
        return jsonify(get_fno_data())

    @app.route("/api/sections/corporate-fds")
    @read_only_rate_limit()
    def corporate_fds():
        return jsonify({"fds": get_corporate_fds()})

    @app.route("/api/sections/insurance")
    @read_only_rate_limit()
    def insurance():
        return jsonify({"products": get_insurance_products()})

    @app.route("/api/sections/pms")
    @read_only_rate_limit()
    def pms():
        return jsonify({"products": get_pms_products()})

    @app.route("/api/sections/mld")
    @read_only_rate_limit()
    def mld():
        return jsonify({"products": get_mld_products()})

    # ── AI Trade Assistant ────────────────────────────────

    @app.route("/api/assistant/<symbol>")
    @read_only_rate_limit()
    def trade_assistant_insights(symbol):
        symbol = symbol.upper()
        if not validate_symbol(symbol):
            return jsonify({"error": "Invalid symbol"}), 400
        result = trade_assistant["get_insights"](symbol)
        return jsonify(result)

    # ── Market Regime Detector ────────────────────────────

    @app.route("/api/regime/<symbol>")
    @read_only_rate_limit()
    def market_regime(symbol):
        symbol = symbol.upper()
        if not validate_symbol(symbol):
            return jsonify({"error": "Invalid symbol"}), 400
        result = regime_detector["detect"](symbol)
        return jsonify(result)

    # ── Correlation Matrix ────────────────────────────────

    @app.route("/api/correlation")
    @read_only_rate_limit()
    def correlation_matrix():
        symbols = request.args.get("symbols", "")
        period = request.args.get("period", "3mo")
        if symbols:
            sym_list = [s.strip().upper() for s in symbols.split(",") if s.strip()]
        else:
            sym_list = None
        result = correlation_api["get_matrix"](sym_list, period)
        return jsonify(result)

    # ── Multi-Timeframe Confluence ────────────────────────

    @app.route("/api/confluence/<symbol>")
    @read_only_rate_limit()
    def confluence_analysis(symbol):
        symbol = symbol.upper()
        if not validate_symbol(symbol):
            return jsonify({"error": "Invalid symbol"}), 400
        result = multi_timeframe["get_confluence"](symbol)
        return jsonify(result)

    # ── Smart Alerts ──────────────────────────────────────

    @app.route("/api/smart-alerts/<symbol>")
    @read_only_rate_limit()
    def smart_alerts(symbol):
        symbol = symbol.upper()
        if not validate_symbol(symbol):
            return jsonify({"error": "Invalid symbol"}), 400
        result = smart_alerts_api["check"](symbol)
        return jsonify(result)

    # ── Volume Profile + VWAP ─────────────────────────────

    @app.route("/api/volume/<symbol>")
    @read_only_rate_limit()
    def volume_profile(symbol):
        symbol = symbol.upper()
        period = request.args.get("period", "1mo")
        if not validate_symbol(symbol):
            return jsonify({"error": "Invalid symbol"}), 400
        result = volume_analysis_api["get_analysis"](symbol, period)
        return jsonify(result)

    # ── Options Strategy Builder ──────────────────────────

    @app.route("/api/options/strategies")
    @read_only_rate_limit()
    def options_strategies():
        return jsonify({"strategies": get_all_strategies()})

    @app.route("/api/options/build", methods=["POST"])
    @read_only_rate_limit()
    def options_build():
        data = request.get_json(silent=True)
        if not data:
            return jsonify({"error": "No data"}), 400
        strategy = data.get("strategy", "covered_call")
        symbol = data.get("symbol", "RELIANCE.NS").upper()
        expiry_days = int(data.get("expiry_days", 30))
        offset = float(data.get("offset", 0.02))
        contracts = int(data.get("contracts", 1))
        from data.fetcher import get_stock_info
        info = get_stock_info(symbol)
        spot = info.get("currentPrice") or info.get("regularMarketPrice") or 0
        if not spot:
            return jsonify({"error": "Cannot get stock price"}), 400
        result = build_strategy(strategy, spot, expiry_days, offset, contracts=contracts)
        if not result:
            return jsonify({"error": "Invalid strategy"}), 400
        result["symbol"] = symbol
        return jsonify(result)

    @app.route("/api/options/chain/<symbol>")
    @read_only_rate_limit()
    def options_chain(symbol):
        symbol = symbol.upper()
        if not validate_symbol(symbol):
            return jsonify({"error": "Invalid symbol"}), 400
        return jsonify(get_option_chain(symbol))

    @app.route("/api/options/analyze", methods=["POST"])
    @read_only_rate_limit()
    def options_analyze():
        data = request.get_json(silent=True)
        if not data:
            return jsonify({"error": "No data"}), 400
        option_type = data.get("type", "CALL").upper()
        strike = float(data.get("strike", 0))
        spot = float(data.get("spot", 0))
        expiry_days = int(data.get("expiry_days", 30))
        sigma = float(data.get("iv", 25)) / 100
        if strike <= 0 or spot <= 0:
            return jsonify({"error": "Invalid strike or spot"}), 400
        return jsonify(analyze_option(option_type, strike, spot, expiry_days, sigma))

    # ── Earnings Calendar ─────────────────────────────────

    @app.route("/api/earnings")
    @read_only_rate_limit()
    def earnings_upcoming():
        days = int(request.args.get("days", 30))
        return jsonify({"earnings": get_upcoming_earnings(days)})

    @app.route("/api/earnings/<symbol>")
    @read_only_rate_limit()
    def earnings_stock(symbol):
        symbol = symbol.upper()
        if not validate_symbol(symbol):
            return jsonify({"error": "Invalid symbol"}), 400
        return jsonify(get_stock_earnings(symbol))

    @app.route("/api/earnings/heatmap")
    @read_only_rate_limit()
    def earnings_heatmap():
        return jsonify({"sectors": get_earnings_heatmap()})

    # ── Sentiment Dashboard ───────────────────────────────

    @app.route("/api/sentiment/<symbol>")
    @read_only_rate_limit()
    def sentiment_stock(symbol):
        symbol = symbol.upper()
        if not validate_symbol(symbol):
            return jsonify({"error": "Invalid symbol"}), 400
        return jsonify(get_stock_sentiment(symbol))

    @app.route("/api/sentiment/market")
    @read_only_rate_limit()
    def sentiment_market():
        return jsonify(get_market_sentiment())

    @app.route("/api/sentiment/trending")
    @read_only_rate_limit()
    def sentiment_trending():
        return jsonify({"trending": get_social_trending()})

    # ── Tax Optimizer ─────────────────────────────────────

    @app.route("/api/tax/capital-gains", methods=["POST"])
    @read_only_rate_limit()
    def tax_capital_gains():
        data = request.get_json(silent=True)
        if not data or "trades" not in data:
            return jsonify({"error": "No trades data"}), 400
        fy = data.get("financial_year", "2024-25")
        return jsonify(calculate_capital_gains(data["trades"], fy))

    @app.route("/api/tax/transaction-cost", methods=["POST"])
    @read_only_rate_limit()
    def tax_transaction_cost():
        data = request.get_json(silent=True)
        if not data:
            return jsonify({"error": "No data"}), 400
        value = float(data.get("trade_value", 0))
        qty = int(data.get("quantity", 0))
        is_sell = data.get("is_sell", True)
        is_fno = data.get("is_fno", False)
        if value <= 0:
            return jsonify({"error": "Invalid trade value"}), 400
        return jsonify(calculate_transaction_costs(value, qty, is_sell, is_fno))

    @app.route("/api/tax/wash-sales", methods=["POST"])
    @read_only_rate_limit()
    def tax_wash_sales():
        data = request.get_json(silent=True)
        if not data or "trades" not in data:
            return jsonify({"error": "No trades data"}), 400
        window = int(data.get("window_days", 30))
        return jsonify({"wash_sales": detect_wash_sales(data["trades"], window)})

    @app.route("/api/tax/harvest", methods=["POST"])
    @read_only_rate_limit()
    def tax_harvest():
        data = request.get_json(silent=True)
        if not data or "portfolio" not in data:
            return jsonify({"error": "No portfolio data"}), 400
        return jsonify(suggest_tax_harvesting(data["portfolio"]))

    @app.route("/api/tax/regime")
    @read_only_rate_limit()
    def tax_regime():
        income = float(request.args.get("income", 1000000))
        return jsonify(get_tax_regime_comparison(income))

    # ── WebSocket Stats ───────────────────────────────────

    @app.route("/api/ws/stats")
    @read_only_rate_limit()
    def ws_stats():
        return jsonify(get_ws_stats())

    # ── Error Handlers ────────────────────────────────────

    @app.errorhandler(404)
    def not_found(e):
        return jsonify({"error": "Endpoint not found"}), 404

    @app.errorhandler(500)
    def server_error(e):
        return jsonify({"error": "Internal server error"}), 500

    @app.errorhandler(429)
    def rate_limited(e):
        return jsonify({"error": "Rate limit exceeded"}), 429

    @app.after_request
    def add_security_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        return response
