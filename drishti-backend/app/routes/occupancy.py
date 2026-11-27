from datetime import date, datetime, time, timedelta, timezone
from typing import Literal

from fastapi import APIRouter, HTTPException, Query
from httpx import RequestError
from postgrest.exceptions import APIError
from pydantic import BaseModel, Field, model_validator

from app.database import get_supabase_client

router = APIRouter(prefix="/api/occupancy", tags=["Occupancy"])

OccupancyStatus = Literal["occupied", "empty", "unknown"]
INDIA_TIME = timezone(timedelta(hours=5, minutes=30))
OCCUPANCY_COLUMNS = (
    "id,classroom_id,occupancy_status,person_count,data_source,"
    "observed_at,created_at"
)


class OccupancyReading(BaseModel):
    classroomId: str = Field(min_length=1)
    occupancyStatus: OccupancyStatus
    personCount: int = Field(ge=0, strict=True)
    dataSource: Literal["manual", "simulated", "ai_vision"]
    observedAt: datetime

    @model_validator(mode="after")
    def check_person_count(self):
        if self.occupancyStatus == "empty" and self.personCount != 0:
            raise ValueError("An empty classroom must have a person count of zero.")
        if self.occupancyStatus == "occupied" and self.personCount == 0:
            raise ValueError("An occupied classroom must have at least one person.")
        return self


def to_occupancy_response(row):
    return {
        "id": row["id"],
        "classroomId": row["classroom_id"],
        "occupancyStatus": row["occupancy_status"],
        "personCount": row["person_count"],
        "dataSource": row["data_source"],
        "observedAt": row["observed_at"],
        "createdAt": row["created_at"],
    }


@router.get("")
def list_occupancy(
    classroomId: str | None = None,
    observed_date: date | None = Query(default=None, alias="date"),
    occupancyStatus: OccupancyStatus | None = None,
):
    latest_by_classroom = {}
    offset = 0
    page_size = 100

    try:
        query = (
            get_supabase_client()
            .table("occupancy_logs")
            .select(OCCUPANCY_COLUMNS)
            .order("observed_at", desc=True)
            .order("created_at", desc=True)
            .order("id", desc=True)
        )

        if classroomId is not None:
            query = query.eq("classroom_id", classroomId)

        if observed_date is not None:
            start = datetime.combine(observed_date, time.min, tzinfo=INDIA_TIME)
            query = query.gte("observed_at", start.isoformat())
            if observed_date < date.max:
                end = start + timedelta(days=1)
                query = query.lt("observed_at", end.isoformat())

        if classroomId is not None:
            rows = query.limit(1).execute().data
            latest_by_classroom = {row["classroom_id"]: row for row in rows}
        else:
            while True:
                rows = query.range(offset, offset + page_size - 1).execute().data
                if not rows:
                    break
                for row in rows:
                    latest_by_classroom.setdefault(row["classroom_id"], row)
                offset += len(rows)

    except (APIError, RequestError, RuntimeError) as error:
        raise HTTPException(
            status_code=503,
            detail="Could not read occupancy readings.",
        ) from error

    return [
        to_occupancy_response(row)
        for row in latest_by_classroom.values()
        if occupancyStatus is None or row["occupancy_status"] == occupancyStatus
    ]


@router.post("", status_code=201)
def create_occupancy_reading(reading: OccupancyReading):
    observed_at = reading.observedAt
    if observed_at.tzinfo is None:
        observed_at = observed_at.replace(tzinfo=timezone.utc)

    row = {
        "classroom_id": reading.classroomId,
        "occupancy_status": reading.occupancyStatus,
        "person_count": reading.personCount,
        "data_source": reading.dataSource,
        "observed_at": observed_at.isoformat(),
    }

    try:
        response = get_supabase_client().table("occupancy_logs").insert(row).execute()
    except APIError as error:
        if error.code == "23503":
            raise HTTPException(status_code=404, detail="Classroom not found.") from error
        raise HTTPException(status_code=503, detail="Could not save occupancy reading.") from error
    except (RequestError, RuntimeError) as error:
        raise HTTPException(status_code=503, detail="Could not save occupancy reading.") from error

    return to_occupancy_response(response.data[0])