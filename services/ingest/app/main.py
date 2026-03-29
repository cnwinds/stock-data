from __future__ import annotations

import argparse

from services.ingest.app.daemon import run_daemon
from services.ingest.app.runner import IngestRunner


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingest service runner")
    parser.add_argument(
        "command",
        choices=["daemon", "sync-stock-basic", "sync-daily", "refresh-recent", "bootstrap"],
        help="Command to run",
    )
    parser.add_argument("--symbol", default="000001.SZ", help="ts_code, required for sync-daily")
    parser.add_argument("--start-date", default="20250101", help="YYYYMMDD")
    parser.add_argument("--end-date", default="20260329", help="YYYYMMDD")
    parser.add_argument("--lookback-days", type=int, default=7, help="lookback days for refresh-recent")
    parser.add_argument("--batch-days", type=int, default=3, help="batch trade days for bootstrap")
    args = parser.parse_args()

    if args.command == "daemon":
        run_daemon()
        return

    runner = IngestRunner()

    if args.command == "sync-stock-basic":
        count = runner.sync_stock_basic()
        print(f"synced stock_basic rows: {count}")
        return

    if args.command == "sync-daily":
        count = runner.sync_daily_for_symbol(args.symbol, args.start_date, args.end_date)
        print(f"synced daily rows: {count} symbol={args.symbol}")
        return

    if args.command == "refresh-recent":
        result = runner.refresh_recent_daily(args.lookback_days)
        print(f"refresh recent result: {result}")
        return

    if args.command == "bootstrap":
        result = runner.bootstrap_catch_up(batch_days=args.batch_days)
        print(f"bootstrap result: {result}")
        return


if __name__ == "__main__":
    main()
