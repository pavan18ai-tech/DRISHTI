from datetime import datetime, timedelta, timezone
from math import isfinite
from os import getenv

from fastapi import APIRouter, HTTPException
from httpx import RequestError
from postgrest.exceptions import APIError

from app.database import get_supabase_client
from app.decision_engine import decide_alert_types
from app.occupancy_history import load_occupancy_history
from app.routes.classrooms import get_classroom

router = APIRouter(prefix="/api/alerts", tags=["Alerts"])

MESSAGES = {
    "energy_wastage": "The classroom has remained empty while drawing power.",
    "sensor_error": "No recent energy reading is available.",
    "occupancy_error": "No recent occupancy reading is available.",
}


def read_setting(name: str, default: str, *, allow_zero: bool = False) -> float:
    try:
        value = float(getenv(name, default))
        if not isfinite(value) or value < 0 or (value == 0 and not allow_zero):
            raise ValueError
        return value
    except ValueError as error:
        raise HTTPException(
            status_code=503,
            detail=f"Invalid alert setting: {name}.",
        ) from error


@router.post("/evaluate/{classroomId}")
def evaluate_classroom(classroomId: str):
    classroom = get_classroom(classroomId)
    if not classroom["isActive"]:
        raise HTTPException(status_code=409, detail="Classroom is inactive.")

    empty_duration = timedelta(
        minutes=read_setting("EMPTY_DURATION_MINUTES", "5")
    )
    occupancy_age = timedelta(
        minutes=read_setting("MAX_OCCUPANCY_DATA_AGE_MINUTES", "2")
    )
    energy_age = timedelta(
        minutes=read_setting("MAX_ENERGY_DATA_AGE_MINUTES", "2")
    )
    threshold = read_setting("POWER_THRESHOLD_WATTS", "50", allow_zero=True)

    now = datetime.now(timezone.utc)
    history = load_occupancy_history(
        now - empty_duration,
        now,
        classroomId,
        max_age=occupancy_age,
        data_source="simulated",
    )

    try:
        client = get_supabase_client()
        readings = (
            client.table("energy_readings")
            .select("recorded_at,power_watts")
            .eq("classroom_id", classroomId)
            .eq("data_source", "simulated")
            .lte("recorded_at", now.isoformat())
            .order("recorded_at", desc=True)
            .order("created_at", desc=True)
            .order("id", desc=True)
            .limit(1)
            .execute()
            .data
        )

        latest_energy = None
        if readings:
            row = readings[0]
            latest_energy = (
                datetime.fromisoformat(row["recorded_at"]),
                float(row["power_watts"]),
            )
        observations = history.get(classroomId, [])
        detected = decide_alert_types(
            now,
            observations,
            latest_energy,
            power_threshold_watts=threshold,
            empty_duration=empty_duration,
            max_occupancy_age=occupancy_age,
            max_energy_age=energy_age,
        )
        detected = decide_alert_types(
            now,
            history.get(classroomId, []),
            latest_energy,
            power_threshold_watts=threshold,
            empty_duration=empty_duration,
            max_occupancy_age=occupancy_age,
            max_energy_age=energy_age,
        )

        created = []
        already_open = []

        for alert_type in sorted(detected):
            try:
                client.table("alerts").insert({
                    "classroom_id": classroomId,
                    "alert_type": alert_type,
                    "message": MESSAGES[alert_type],
                    "severity": "medium",
                    "data_source": "simulated",
                }).execute()
                created.append(alert_type)
            except APIError as error:
                if error.code != "23505":
                    raise
                already_open.append(alert_type)
        recovered_types = []
        occupancy_is_fresh = "occupancy_error" not in detected
        energy_is_fresh = "sensor_error" not in detected

        if occupancy_is_fresh:
            recovered_types.append("occupancy_error")

        if energy_is_fresh:
            recovered_types.append("sensor_error")

        room_is_occupied = (
            occupancy_is_fresh
            and bool(observations)
            and observations[-1][1] == "occupied"
        )
        power_is_low = (
            energy_is_fresh
            and latest_energy is not None
            and latest_energy[1] <= threshold
        )

        if room_is_occupied or power_is_low:
            recovered_types.append("energy_wastage")

        resolved = []
        if recovered_types:
            updated = (
                client.table("alerts")
                .update({
                    "alert_status": "resolved",
                    "resolved_at": now.isoformat(),
                })
                .eq("classroom_id", classroomId)
                .eq("data_source", "simulated")
                .in_("alert_type", recovered_types)
                .in_("alert_status", ["active", "acknowledged"])
                .select("alert_type")
                .execute()
            )
            resolved = sorted(row["alert_type"] for row in updated.data)   

    except (APIError, RequestError, RuntimeError) as error:
        raise HTTPException(
            status_code=503, detail="Could not evaluate or save alerts."
        ) from error

    return {
        "classroomId": classroomId,
        "detectedAlertTypes": sorted(detected),
        "createdAlertTypes": created,
        "alreadyOpenAlertTypes": already_open,
        "resolvedAlertTypes": resolved,
    }