from datetime import date, datetime, time, timedelta, timezone
from typing import Literal

from fastapi import APIRouter, HTTPException
from httpx import RequestError
from postgrest.exceptions import APIError
from pydantic import BaseModel, Field, FiniteFloat, StrictBool

from app.database import get_supabase_client

router = APIRouter(prefix="/api/energy", tags=["Energy"])

INDIA_TIME = timezone(timedelta(hours=5, minutes=30))
ENERGY_COLUMNS = (
    "id,classroom_id,power_watts,energy_kwh,fan_status,light_status,"
    "sensor_id,data_source,recorded_at,created_at"
)


class EnergyReading(BaseModel):
    classroomId: str = Field(min_length=1)
    powerWatts: FiniteFloat = Field(ge=0, strict=True)
    energyKwh: FiniteFloat = Field(ge=0, strict=True)
    fanStatus: StrictBool
    lightStatus: StrictBool
    sensorId: str | None = Field(default=None, min_length=1)
    dataSource: Literal["manual", "simulated", "iot_sensor"]
    recordedAt: datetime


def to_energy_response(row):
    return {
        "id": row["id"],
        "classroomId": row["classroom_id"],
        "powerWatts": row["power_watts"],
        "energyKwh": row["energy_kwh"],
        "fanStatus": row["fan_status"],
        "lightStatus": row["light_status"],
        "sensorId": row["sensor_id"],
        "dataSource": row["data_source"],
        "recordedAt": row["recorded_at"],
        "createdAt": row["created_at"],
    }


@router.get("")
def list_energy_readings(
    classroomId: str | None = None,
    startDate: date | None = None,
    endDate: date | None = None,
):
    if startDate is not None and endDate is not None and startDate > endDate:
        raise HTTPException(
            status_code=422,
            detail="startDate must be on or before endDate.",
        )

    readings = []
    offset = 0
    page_size = 100

    try:
        query = (
            get_supabase_client()
            .table("energy_readings")
            .select(ENERGY_COLUMNS)
            .order("recorded_at", desc=True)
            .order("id", desc=True)
        )

        if classroomId is not None:
            query = query.eq("classroom_id", classroomId)

        if startDate is not None:
            start = datetime.combine(startDate, time.min, tzinfo=INDIA_TIME)
            query = query.gte("recorded_at", start.isoformat())

        if endDate is not None and endDate < date.max:
            next_day = endDate + timedelta(days=1)
            end = datetime.combine(next_day, time.min, tzinfo=INDIA_TIME)
            query = query.lt("recorded_at", end.isoformat())

        while True:
            rows = query.range(offset, offset + page_size - 1).execute().data
            if not rows:
                return readings

            readings.extend(to_energy_response(row) for row in rows)
            offset += len(rows)

    except (APIError, RequestError, RuntimeError) as error:
        raise HTTPException(
            status_code=503,
            detail="Could not read energy readings.",
        ) from error


@router.post("", status_code=201)
def create_energy_reading(reading: EnergyReading):
    recorded_at = reading.recordedAt
    if recorded_at.tzinfo is None:
        recorded_at = recorded_at.replace(tzinfo=timezone.utc)

    row = {
        "classroom_id": reading.classroomId,
        "power_watts": reading.powerWatts,
        "energy_kwh": reading.energyKwh,
        "fan_status": reading.fanStatus,
        "light_status": reading.lightStatus,
        "sensor_id": reading.sensorId,
        "data_source": reading.dataSource,
        "recorded_at": recorded_at.isoformat(),
    }

    try:
        response = get_supabase_client().table("energy_readings").insert(row).execute()
    except APIError as error:
        if error.code == "23503":
            raise HTTPException(status_code=404, detail="Classroom not found.") from error
        raise HTTPException(status_code=503, detail="Could not save energy reading.") from error
    except (RequestError, RuntimeError) as error:
        raise HTTPException(status_code=503, detail="Could not save energy reading.") from error

    return to_energy_response(response.data[0])