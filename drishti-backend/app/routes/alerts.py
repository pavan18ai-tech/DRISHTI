from datetime import datetime, timezone
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, HTTPException
from httpx import RequestError
from postgrest.exceptions import APIError

from app.database import get_supabase_client

router = APIRouter(prefix="/api/alerts", tags=["Alerts"])

AlertType = Literal["energy_wastage", "sensor_error", "occupancy_error"]
AlertStatus = Literal["active", "acknowledged", "resolved"]
Severity = Literal["low", "medium", "high"]

ALERT_COLUMNS = (
    "id,classroom_id,alert_type,message,severity,alert_status,"
    "data_source,created_at,resolved_at,resolved_by"
)


def to_alert_response(row):
    return {
        "id": row["id"],
        "classroomId": row["classroom_id"],
        "alertType": row["alert_type"],
        "message": row["message"],
        "severity": row["severity"],
        "alertStatus": row["alert_status"],
        "dataSource": row["data_source"],
        "createdAt": row["created_at"],
        "resolvedAt": row["resolved_at"],
        "resolvedBy": row["resolved_by"],
    }


@router.get("")
def list_alerts(
    classroomId: str | None = None,
    alertType: AlertType | None = None,
    alertStatus: AlertStatus | None = None,
    severity: Severity | None = None,
):
    alerts = []
    offset = 0
    page_size = 100

    try:
        query = (
            get_supabase_client()
            .table("alerts")
            .select(ALERT_COLUMNS)
            .order("created_at", desc=True)
            .order("id", desc=True)
        )

        for column, value in {
            "classroom_id": classroomId,
            "alert_type": alertType,
            "alert_status": alertStatus,
            "severity": severity,
        }.items():
            if value is not None:
                query = query.eq(column, value)

        while True:
            rows = query.range(offset, offset + page_size - 1).execute().data
            if not rows:
                return alerts

            alerts.extend(to_alert_response(row) for row in rows)
            offset += len(rows)

    except (APIError, RequestError, RuntimeError) as error:
        raise HTTPException(status_code=503, detail="Could not read alerts.") from error


def change_alert_status(
    alert_id: UUID,
    target_status: Literal["acknowledged", "resolved"],
):
    changes = {"alert_status": target_status}
    allowed_statuses = ["active"]

    if target_status == "resolved":
        allowed_statuses.append("acknowledged")
        changes["resolved_at"] = datetime.now(timezone.utc).isoformat()

    try:
        client = get_supabase_client()
        updated = (
            client.table("alerts")
            .update(changes)
            .eq("id", str(alert_id))
            .in_("alert_status", allowed_statuses)
            .select(ALERT_COLUMNS)
            .execute()
        )

        if updated.data:
            return to_alert_response(updated.data[0])

        existing = (
            client.table("alerts")
            .select(ALERT_COLUMNS)
            .eq("id", str(alert_id))
            .limit(1)
            .execute()
        )
    except (APIError, RequestError, RuntimeError) as error:
        raise HTTPException(
            status_code=503, detail="Could not update alert."
        ) from error

    if not existing.data:
        raise HTTPException(status_code=404, detail="Alert not found.")

    row = existing.data[0]
    if row["alert_status"] == target_status:
        return to_alert_response(row)

    raise HTTPException(
        status_code=409,
        detail="Cannot acknowledge a resolved alert.",
    )


@router.patch("/{alertId}/acknowledge")
def acknowledge_alert(alertId: UUID):
    return change_alert_status(alertId, "acknowledged")


@router.patch("/{alertId}/resolve")
def resolve_alert(alertId: UUID):
    return change_alert_status(alertId, "resolved")