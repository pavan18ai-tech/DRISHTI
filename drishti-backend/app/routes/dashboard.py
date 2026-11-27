from fastapi import APIRouter

from app.routes.alerts import list_alerts
from app.routes.classrooms import list_classrooms
from app.routes.energy import list_energy_readings
from app.routes.occupancy import list_occupancy

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])


@router.get("/stats")
def get_dashboard_stats():
    classrooms = list_classrooms()
    occupancy = list_occupancy(observed_date=None)
    active_alerts = list_alerts(alertStatus="active")

    latest_energy_by_classroom = {}
    for reading in list_energy_readings():
        latest_energy_by_classroom.setdefault(reading["classroomId"], reading)

    return {
        "totalClassrooms": len(classrooms),
        "occupiedClassrooms": sum(
            reading["occupancyStatus"] == "occupied" for reading in occupancy
        ),
        "emptyClassrooms": sum(
            reading["occupancyStatus"] == "empty" for reading in occupancy
        ),
        "activeAlerts": len(active_alerts),
        "totalPowerWatts": sum(
            reading["powerWatts"] for reading in latest_energy_by_classroom.values()
        ),
        "totalEnergyKwh": sum(
            reading["energyKwh"] for reading in latest_energy_by_classroom.values()
        ),
    }