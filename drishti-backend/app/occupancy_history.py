from bisect import bisect_right
from datetime import datetime, timedelta
from decimal import Decimal

from fastapi import HTTPException
from httpx import RequestError
from postgrest.exceptions import APIError

from app.database import get_supabase_client

MAX_OCCUPANCY_AGE = timedelta(minutes=5)


def load_occupancy_history(
    start: datetime,
    end: datetime,
    classroom_id: str | None,
    *,
    max_age: timedelta = MAX_OCCUPANCY_AGE,
    data_source: str | None = None,
):
    history = {}
    offset = 0
    page_size = 100

    try:
        query = (
            get_supabase_client()
            .table("occupancy_logs")
            .select("classroom_id,observed_at,occupancy_status")
            .gte("observed_at", (start - max_age).isoformat())
            .lte("observed_at", end.isoformat())
            .order("observed_at")
            .order("created_at")
            .order("id")
        )

        if classroom_id is not None:
            query = query.eq("classroom_id", classroom_id)
        if data_source is not None:
            query = query.eq("data_source", data_source)

        while True:
            rows = query.range(offset, offset + page_size - 1).execute().data
            if not rows:
                return history

            for row in rows:
                history.setdefault(row["classroom_id"], []).append(
                    (
                        datetime.fromisoformat(row["observed_at"]),
                        row["occupancy_status"],
                    )
                )

            offset += len(rows)

    except (APIError, RequestError, RuntimeError) as error:
        raise HTTPException(
            status_code=503,
            detail="Could not read occupancy history for analytics.",
        ) from error


def get_vacant_fraction(history, start: datetime, end: datetime) -> Decimal | None:
    index = bisect_right(history, start, key=lambda reading: reading[0]) - 1
    if index < 0:
        return None

    cursor = start
    vacant_time = timedelta()

    while cursor < end:
        observed_at, status = history[index]
        segment_end = end
        if index + 1 < len(history):
            segment_end = min(end, history[index + 1][0])

        if segment_end > cursor:
            if status == "unknown" or segment_end - observed_at > MAX_OCCUPANCY_AGE:
                return None
            if status == "empty":
                vacant_time += segment_end - cursor

        cursor = segment_end
        index += 1

    return (
        Decimal(str(vacant_time.total_seconds()))
        / Decimal(str((end - start).total_seconds()))
    )