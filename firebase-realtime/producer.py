"""Firebase Realtime Database data producer.

Publishes one synthetic stock-tick JSON record per second to a Firebase
Realtime Database. Each record has the shape::

    {
        "id": "012023003434",
        "timestamp": "2026-08-23T10:15:30.123456+00:00",
        "stockTicker": "MSFT",
        "stock": 112.0,
        "ts": 1755940530123          # epoch milliseconds, used for range queries
    }

Configuration is read from environment variables (a local ``.env`` file is
loaded automatically if present):

    FIREBASE_DB_URL                 Realtime Database URL (required), e.g.
                                    https://<project-id>-default-rtdb.firebaseio.com
    GOOGLE_APPLICATION_CREDENTIALS  Path to a service-account JSON key (required)
    PRODUCER_INTERVAL_SECONDS       Seconds between records (default: 1.0)
    PRODUCER_TICKERS                Comma-separated tickers (default: MSFT,AAPL,GOOG,AMZN)

Run with::

    python producer.py
"""
from __future__ import annotations

import os
import random
import time
import uuid
from datetime import datetime, timezone

import firebase_admin
from firebase_admin import credentials, db
from dotenv import load_dotenv


def _init_firebase() -> None:
    """Initialise the Firebase Admin SDK from environment configuration."""
    db_url = os.environ.get("FIREBASE_DB_URL")
    if not db_url:
        raise RuntimeError("FIREBASE_DB_URL environment variable is required.")

    cred_path = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS")
    if not cred_path or not os.path.isfile(cred_path):
        raise RuntimeError(
            "GOOGLE_APPLICATION_CREDENTIALS must point to a service-account JSON key."
        )

    try:
        firebase_admin.get_app()  # already initialised in this process
    except ValueError:
        cred = credentials.Certificate(cred_path)
        firebase_admin.initialize_app(cred, {"databaseURL": db_url})


def _make_record(ticker: str, price: float) -> dict[str, object]:
    """Build a single tick record for the given ticker and price."""
    now = datetime.now(timezone.utc)
    return {
        "id": uuid.uuid4().hex[:12],
        "timestamp": now.isoformat(),
        "stockTicker": ticker,
        "stock": round(price, 2),
        "ts": int(now.timestamp() * 1000),
    }


def run(interval_seconds: float, tickers: list[str]) -> None:
    """Continuously publish one record per interval until interrupted."""
    _init_firebase()
    ticks_ref = db.reference("ticks")

    # Seed a starting price per ticker and random-walk from there.
    prices: dict[str, float] = {t: random.uniform(50.0, 500.0) for t in tickers}

    print(f"Producing records every {interval_seconds}s for: {', '.join(tickers)}")
    while True:
        ticker = random.choice(tickers)
        prices[ticker] = max(1.0, prices[ticker] + random.uniform(-1.5, 1.5))
        record = _make_record(ticker, prices[ticker])

        ticks_ref.push(record)  # server-generated push key preserves insertion order
        print(f"published {record['stockTicker']} {record['stock']} @ {record['timestamp']}")

        time.sleep(interval_seconds)


def main() -> None:
    load_dotenv()
    interval = float(os.environ.get("PRODUCER_INTERVAL_SECONDS", "1.0"))
    tickers = [
        t.strip()
        for t in os.environ.get("PRODUCER_TICKERS", "MSFT,AAPL,GOOG,AMZN").split(",")
        if t.strip()
    ]
    try:
        run(interval, tickers)
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
