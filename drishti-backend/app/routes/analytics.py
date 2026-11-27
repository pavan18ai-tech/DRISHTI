from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from os import getenv
from typing import Literal

from fastapi import APIRouter, HTTPException
from app.occupancy_history import get_vacant_fraction, load_occupancy_history
from app.routes.energy import INDIA_TIME, list_energy_readings

router = APIRouter(prefix="/api/analytics", tags=["Analytics"])

GroupBy = Literal["day", "week", "month"]


def period_start(day: date, group_by: GroupBy) -> date:
    if group_by == "week":
        return day - timedelta(days=day.weekday())
    if group_by == "month":
        return day.replace(day=1)
    return day


def get_tariff() -> Decimal | None:
    value = getenv("ELECTRICITY_TARIFF_PER_KWH", "").strip()
    if not value:
        return None

    try:
        tariff = Decimal(value)
        if not tariff.is_finite() or tariff < 0:
            raise ValueError
    except (InvalidOperation, ValueError) as error:
        raise HTTPException(
            status_code=503,
            detail="Electricity tariff must be a non-negative number.",
        ) from error

    return tariff


@router.get("/energy")
def get_energy_analytics(
    classroomId: str | None = None,
    startDate: date | None = None,
    endDate: date | None = None,
    groupBy: GroupBy = "day",
):
    tariff = get_tariff()
    readings = list_energy_readings(
        classroomId=classroomId,
        startDate=startDate,
        endDate=endDate,
    )
    occupancy_history = {}
    if len(readings) >= 2:
        occupancy_history = load_occupancy_history(
            start=datetime.fromisoformat(readings[-1]["recordedAt"]),
            end=datetime.fromisoformat(readings[0]["recordedAt"]),
            classroom_id=classroomId,
        )

    wasted_kwh = Decimal("0")
    assessed_intervals = 0

    previous_by_meter = {}
    consumption_by_room = {}
    consumption_by_period = {}
    total_kwh = Decimal("0")
    measured_intervals = 0

    for reading in reversed(readings):
        room = reading["classroomId"]
        meter = (room, reading["sensorId"], reading["dataSource"])
        recorded_at = datetime.fromisoformat(reading["recordedAt"])
        meter_total = Decimal(str(reading["energyKwh"]))

        previous = previous_by_meter.get(meter)
        previous_by_meter[meter] = (recorded_at, meter_total)

        if previous is None:
            continue

        previous_time, previous_total = previous
        if recorded_at <= previous_time or meter_total < previous_total:
            continue

        used_kwh = meter_total - previous_total
        vacant_fraction = get_vacant_fraction(
            occupancy_history.get(room, []), previous_time, recorded_at
        )
        if vacant_fraction is not None:
            wasted_kwh += used_kwh * vacant_fraction
            assessed_intervals += 1
        local_day = recorded_at.astimezone(INDIA_TIME).date()
        period = period_start(local_day, groupBy)

        total_kwh += used_kwh
        measured_intervals += 1
        consumption_by_room[room] = consumption_by_room.get(room, 0) + used_kwh
        consumption_by_period[period] = (
            consumption_by_period.get(period, 0) + used_kwh
        )

    estimated_cost = None
    if measured_intervals and tariff is not None:
        estimated_cost = (total_kwh * tariff).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )

    return {
        "groupBy": groupBy,
        "readingCount": len(readings),
        "measuredIntervals": measured_intervals,
                "occupancyAssessedIntervals": assessed_intervals,
        "estimatedWastedEnergyKwh": (
            float(round(wasted_kwh, 6)) if assessed_intervals else None
        ),
        "totalEnergyKwh": float(total_kwh) if measured_intervals else None,
        "averagePowerWatts": (
            sum(reading["powerWatts"] for reading in readings) / len(readings)
            if readings else None
        ),
        "tariffPerKwh": float(tariff) if tariff is not None else None,
        "estimatedElectricityCost": (
            float(estimated_cost) if estimated_cost is not None else None
        ),
        "currency": "INR",
        "classrooms": [
            {"classroomId": room, "energyKwh": float(consumption)}
            for room, consumption in sorted(consumption_by_room.items())
        ],
        "periods": [
            {"periodStart": period.isoformat(), "energyKwh": float(consumption)}
            for period, consumption in sorted(consumption_by_period.items())
        ],
    }