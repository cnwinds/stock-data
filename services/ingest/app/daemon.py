from __future__ import annotations

import signal
import time

from apscheduler.schedulers.background import BackgroundScheduler

from services.ingest.app.config import settings
from services.ingest.app.runner import IngestRunner


class IngestDaemon:
    def __init__(self) -> None:
        self._runner = IngestRunner()
        self._scheduler = BackgroundScheduler(timezone=settings.timezone)
        self._stop = False

    def run(self) -> None:
        self._runner.mark_qmt_unavailable()
        self._run_startup_jobs()

        self._scheduler.add_job(
            self._job_bootstrap,
            "interval",
            seconds=settings.bootstrap_interval_seconds,
            id="bootstrap_history",
            max_instances=1,
            coalesce=True,
            replace_existing=True,
        )
        self._scheduler.add_job(
            self._job_refresh,
            "interval",
            minutes=settings.refresh_interval_minutes,
            id="refresh_recent_daily",
            max_instances=1,
            coalesce=True,
            replace_existing=True,
        )
        self._scheduler.add_job(
            self._job_stock_basic,
            "interval",
            hours=settings.stock_basic_interval_hours,
            id="sync_stock_basic",
            max_instances=1,
            coalesce=True,
            replace_existing=True,
        )

        self._scheduler.start()
        self._register_signals()
        print("[ingest-daemon] started")

        while not self._stop:
            time.sleep(1)

        self._scheduler.shutdown(wait=False)
        print("[ingest-daemon] stopped")

    def _run_startup_jobs(self) -> None:
        self._job_stock_basic()
        self._job_refresh()

    def _job_stock_basic(self) -> None:
        try:
            count = self._runner.sync_stock_basic()
            print(f"[ingest-daemon] sync_stock_basic rows={count}")
        except Exception as exc:  # noqa: BLE001
            print(f"[ingest-daemon] sync_stock_basic failed: {exc}")

    def _job_refresh(self) -> None:
        try:
            result = self._runner.refresh_recent_daily(settings.refresh_lookback_days)
            print(f"[ingest-daemon] refresh_recent_daily result={result}")
        except Exception as exc:  # noqa: BLE001
            print(f"[ingest-daemon] refresh_recent_daily failed: {exc}")

    def _job_bootstrap(self) -> None:
        try:
            result = self._runner.bootstrap_catch_up(
                batch_days=settings.bootstrap_batch_days,
                window_days=settings.bootstrap_window_days,
            )
            print(f"[ingest-daemon] bootstrap_catch_up result={result}")
        except Exception as exc:  # noqa: BLE001
            print(f"[ingest-daemon] bootstrap_catch_up failed: {exc}")

    def _register_signals(self) -> None:
        signal.signal(signal.SIGINT, self._handle_stop)
        signal.signal(signal.SIGTERM, self._handle_stop)

    def _handle_stop(self, signum: int, _frame) -> None:  # type: ignore[no-untyped-def]
        print(f"[ingest-daemon] received signal={signum}, shutting down")
        self._stop = True


def run_daemon() -> None:
    daemon = IngestDaemon()
    daemon.run()


if __name__ == "__main__":
    run_daemon()
