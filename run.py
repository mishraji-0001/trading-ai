"""Entry point for Trading AI."""
import os
import sys
import argparse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def main():
    parser = argparse.ArgumentParser(description="Trading AI Platform")
    parser.add_argument("--host", default="127.0.0.1", help="Host to bind")
    parser.add_argument("--port", type=int, default=5000, help="Port to bind")
    parser.add_argument("--debug", action="store_true", help="Debug mode")
    parser.add_argument("--no-auth", action="store_true", help="Disable auth (dev only)")
    parser.add_argument("--ws", action="store_true", help="Enable WebSocket streaming")
    args = parser.parse_args()

    from config import settings
    settings.FLASK_ENV = "development" if args.debug else "production"

    print("=" * 50)
    print("  Trading AI - Indian Stock Terminal")
    print("=" * 50)
    print(f"  Server:  http://{args.host}:{args.port}")
    print(f"  Auth:    {'DISABLED (dev)' if args.no_auth else 'ENABLED'}")
    print(f"  Market:  NSE / BSE (.NS/.BO)")
    print(f"  WS:      {'ENABLED' if args.ws else 'SSE fallback'}")
    print("=" * 50)

    from web.app import create_app
    app = create_app()

    if args.ws:
        try:
            from realtime.websocket_streamer import setup_websocket
            ws = setup_websocket(app)
            print("[OK] WebSocket streaming enabled at /ws")
        except Exception as e:
            print(f"[WARN] WebSocket setup failed: {e}, using SSE")

    if args.no_auth:
        print("[!] Auth disabled - DEV MODE ONLY")

    app.run(host=args.host, port=args.port, debug=args.debug, threaded=True)


if __name__ == "__main__":
    main()
