"""
Measures GET /candidate/jobs request, SQL, pool-checkout, and Query.all timings.
Read-only script instrumentation only. Bind parameters are not printed.
"""

from __future__ import annotations

import statistics
import sys
import time
from pathlib import Path

from sqlalchemy import event
from sqlalchemy.orm import Query

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.app import create_app
from backend.app.model.auth.session_modes_model import MODE_CANDIDATE
from backend.app.extensions import db
from backend.app.model.entities.user_model import User

ENDPOINT = "/candidate/jobs"
REQUEST_COUNT = 10


def milliseconds_since(started: float) -> float:
    return (time.perf_counter() - started) * 1000


def percentile(values: list[float], p: float) -> float:
    ordered = sorted(values)
    if len(ordered) == 1:
        return ordered[0]
    rank = (p / 100) * (len(ordered) - 1)
    low = int(rank)
    high = min(low + 1, len(ordered) - 1)
    fraction = rank - low
    return ordered[low] + (ordered[high] - ordered[low]) * fraction


def print_summary(title: str, values: list[float]) -> None:
    print(title)
    print(f"  average: {statistics.mean(values):.2f} ms")
    print(f"  median:  {statistics.median(values):.2f} ms")
    print(f"  minimum: {min(values):.2f} ms")
    print(f"  maximum: {max(values):.2f} ms")
    print(f"  p95:     {percentile(values, 95):.2f} ms")


def main() -> None:
    app = create_app()
    request_ms: list[float] = []
    sql_ms: list[float] = []
    checkout_ms: list[float] = []
    fetch_orm_ms: list[float] = []
    sql_counts: list[int] = []
    current: dict = {
        "sql_ms": 0.0,
        "checkout_ms": 0.0,
        "fetch_orm_ms": 0.0,
        "count": 0,
        "fetch_orm_measured": False,
        "execute_ended": None,
    }

    def before_cursor_execute(
        _conn, _cursor, _statement, _parameters, context, _executemany
    ):
        context._bench_started = time.perf_counter()

    def after_cursor_execute(
        _conn, _cursor, _statement, _parameters, context, _executemany
    ):
        now = time.perf_counter()
        current["sql_ms"] += milliseconds_since(context._bench_started)
        current["count"] += 1
        current["execute_ended"] = now

    def reset_current() -> None:
        current["sql_ms"] = 0.0
        current["checkout_ms"] = 0.0
        current["fetch_orm_ms"] = 0.0
        current["count"] = 0
        current["fetch_orm_measured"] = False
        current["execute_ended"] = None

    with app.app_context():
        engine = db.engine
        event.listen(engine, "before_cursor_execute", before_cursor_execute)
        event.listen(engine, "after_cursor_execute", after_cursor_execute)
        user = db.session.query(User.id).order_by(User.id).first()
        if user is None:
            print("No user row found; cannot call the authenticated read-only endpoint.")
            return
        user_id = user.id
        original_pool_connect = engine.pool.connect
        original_query_all = Query.all

    def timed_pool_connect(*args, **kwargs):
        started = time.perf_counter()
        try:
            return original_pool_connect(*args, **kwargs)
        finally:
            current["checkout_ms"] += milliseconds_since(started)

    def timed_query_all(self):
        current["execute_ended"] = None
        result = original_query_all(self)
        ended = current["execute_ended"]
        if ended is not None:
            current["fetch_orm_ms"] += milliseconds_since(ended)
            current["fetch_orm_measured"] = True
        return result

    client = app.test_client()
    with client.session_transaction() as sess:
        sess["user_id"] = user_id
        sess["mode"] = MODE_CANDIDATE

    print(f"Endpoint: GET {ENDPOINT} ({REQUEST_COUNT} sequential requests)")
    print("SQL statements are counted only; bind parameters are not printed.")
    print(
        "Fetch/ORM is Query.all() time after after_cursor_execute; "
        "fetch vs ORM cannot be split from this script."
    )
    print()

    engine.pool.connect = timed_pool_connect
    Query.all = timed_query_all
    try:
        for index in range(1, REQUEST_COUNT + 1):
            reset_current()
            started = time.perf_counter()
            response = client.get(ENDPOINT)
            elapsed = milliseconds_since(started)
            request_ms.append(elapsed)
            sql_ms.append(current["sql_ms"])
            checkout_ms.append(current["checkout_ms"])
            sql_counts.append(current["count"])
            if current["fetch_orm_measured"]:
                fetch_orm_ms.append(current["fetch_orm_ms"])
                fetch_orm_text = f"{current['fetch_orm_ms']:.2f} ms"
            else:
                fetch_orm_text = "n/a"
            print(
                f"  {index:2d}: request {elapsed:.2f} ms | "
                f"checkout {current['checkout_ms']:.2f} ms | "
                f"sql {current['sql_ms']:.2f} ms | "
                f"fetch/orm {fetch_orm_text} | "
                f"queries {current['count']} | "
                f"status {response.status_code}"
            )
    finally:
        engine.pool.connect = original_pool_connect
        Query.all = original_query_all
        event.remove(engine, "before_cursor_execute", before_cursor_execute)
        event.remove(engine, "after_cursor_execute", after_cursor_execute)

    print()
    print_summary("Request summary (Flask test client, in-process)", request_ms)
    print()
    print_summary(
        "Pool checkout summary (pool.connect, includes pre-ping)", checkout_ms
    )
    print()
    print_summary("SQL cursor.execute summary", sql_ms)
    print()
    if fetch_orm_ms:
        print_summary(
            "Fetch/ORM summary (Query.all after after_cursor_execute)",
            fetch_orm_ms,
        )
    else:
        print(
            "Fetch/ORM summary: not measured. "
            "This endpoint did not complete Query.all() after a cursor execute."
        )
    print()
    print("SQL query count per request")
    print(f"  min: {min(sql_counts)}  max: {max(sql_counts)}")


if __name__ == "__main__":
    main()
