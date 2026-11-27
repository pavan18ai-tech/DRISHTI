from datetime import datetime, timezone
from time import monotonic, sleep
from uuid import uuid4

import httpx

API_URL = "http://127.0.0.1:8000/api"
CLASSROOM_ID = "CR101"
POWER_WATTS = 250
READING_INTERVAL_SECONDS = 15
EMPTY_SECONDS = 6 * 60
OCCUPIED_SECONDS = 45


def main() -> None:
    sensor_id = f"SIM-{uuid4().hex[:8]}"
    started_at = monotonic()

    with httpx.Client(timeout=15.0) as client:
        while True:
            elapsed = monotonic() - started_at
            if elapsed >= EMPTY_SECONDS + OCCUPIED_SECONDS:
                print("Simulation complete.")
                return

            occupied = elapsed >= EMPTY_SECONDS
            status = "occupied" if occupied else "empty"
            timestamp = datetime.now(timezone.utc).isoformat()

            occupancy = {
                "classroomId": CLASSROOM_ID,
                "occupancyStatus": status,
                "personCount": 1 if occupied else 0,
                "dataSource": "simulated",
                "observedAt": timestamp,
            }
            energy = {
                "classroomId": CLASSROOM_ID,
                "powerWatts": POWER_WATTS,
                "energyKwh": round(POWER_WATTS * elapsed / 3_600_000, 6),
                "fanStatus": True,
                "lightStatus": True,
                "sensorId": sensor_id,
                "dataSource": "simulated",
                "recordedAt": timestamp,
            }

            client.post(f"{API_URL}/occupancy", json=occupancy).raise_for_status()
            client.post(f"{API_URL}/energy", json=energy).raise_for_status()

            print(f"{elapsed:.0f}s | {CLASSROOM_ID} | {status} | {POWER_WATTS} W", flush=True)
            sleep(READING_INTERVAL_SECONDS)


if __name__ == "__main__":
    try:
        main()
    except httpx.HTTPError as error:
        raise SystemExit(f"Simulation stopped: {error}") from error
    except KeyboardInterrupt:
        print("\nSimulation stopped.")