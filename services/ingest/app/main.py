from __future__ import annotations

import argparse

from services.ingest.app.runner import IngestRunner


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingest service runner")
    parser.add_argument("command", choices=["sync-stock-basic", "sync-daily"], help="Command to run")
    parser.add_argument("--symbol", default="000001.SZ", help="ts_code, required for sync-daily")
    parser.add_argument("--start-date", default="20250101", help="YYYYMMDD")
    parser.add_argument("--end-date", default="20260329", help="YYYYMMDD")
    args = parser.parse_args()

    runner = IngestRunner()

    if args.command == "sync-stock-basic":
        count = runner.sync_stock_basic()
        print(f"synced stock_basic rows: {count}")
        return

    if args.command == "sync-daily":
        count = runner.sync_daily_for_symbol(args.symbol, args.start_date, args.end_date)
        print(f"synced daily rows: {count} symbol={args.symbol}")
        return


if __name__ == "__main__":
    main()
