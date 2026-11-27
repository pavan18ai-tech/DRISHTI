from datetime import datetime, timedelta


def decide_alert_types(
    now: datetime,
    occupancy_history: list[tuple[datetime, str]],
    latest_energy: tuple[datetime, float] | None,
    *,
    power_threshold_watts: float = 50,
    empty_duration: timedelta = timedelta(minutes=5),
    max_occupancy_age: timedelta = timedelta(minutes=2),
    max_energy_age: timedelta = timedelta(minutes=2),
) -> set[str]:
    observations = sorted(occupancy_history, key=lambda row: row[0])
    latest_occupancy = observations[-1] if observations else None

    alerts = set()
    if latest_occupancy is None or not (
        timedelta(0) <= now - latest_occupancy[0] <= max_occupancy_age
    ):
        alerts.add("occupancy_error")

    if latest_energy is None or not (
        timedelta(0) <= now - latest_energy[0] <= max_energy_age
    ):
        alerts.add("sensor_error")

    if alerts:
        return alerts

    if latest_occupancy[1] != "empty" or latest_energy[1] <= power_threshold_watts:
        return set()

    cutoff = now - empty_duration
    previous_time = now
    for observed_at, status in reversed(observations):
        if status != "empty" or previous_time - observed_at > max_occupancy_age:
            return set()
        if observed_at <= cutoff:
            return {"energy_wastage"}
        previous_time = observed_at

    return set()