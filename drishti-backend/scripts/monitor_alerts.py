import argparse
from datetime import datetime
from time import sleep
from urllib.parse import quote

import httpx

API_URL = "http://127.0.0.1:8000/api"


def check_classrooms(client: httpx.Client) -> None:
    response = client.get(f"{API_URL}/classrooms")
    response.raise_for_status()

    for classroom in response.json():
        if not classroom["isActive"]:
            continue

        classroom_id = classroom["classroomId"]
        encoded_id = quote(classroom_id, safe="")

        try:
            response = client.post(f"{API_URL}/alerts/evaluate/{encoded_id}")
            response.raise_for_status()
            result = response.json()

            print(
                f"  {classroom_id}"
                f" | detected={result['detectedAlertTypes']}"
                f" | created={result['createdAlertTypes']}"
                f" | already open={result['alreadyOpenAlertTypes']}"
                f" | resolved={result['resolvedAlertTypes']}",
                flush=True,
            )
        except httpx.HTTPError as error:
            print(f"  {classroom_id} | check failed: {error}", flush=True)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run DRISHTI alert checks.")
    parser.add_argument("--interval", type=int, default=30, help="Seconds between checks.")
    parser.add_argument("--once", action="store_true", help="Run one check and exit.")
    args = parser.parse_args()

    if args.interval < 1:
        parser.error("--interval must be at least 1 second")

    with httpx.Client(timeout=15.0) as client:
        while True:
            print(f"[{datetime.now():%H:%M:%S}] Checking classrooms", flush=True)
            try:
                check_classrooms(client)
            except httpx.HTTPError as error:
                print(f"  Could not fetch classrooms: {error}", flush=True)

            if args.once:
                return

            sleep(args.interval)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nDRISHTI monitor stopped.")