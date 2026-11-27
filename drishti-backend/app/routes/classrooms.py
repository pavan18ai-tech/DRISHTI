from fastapi import APIRouter, HTTPException
from httpx import RequestError
from postgrest.exceptions import APIError

from app.database import get_supabase_client

router = APIRouter(prefix="/api/classrooms", tags=["Classrooms"])
CLASSROOM_COLUMNS = "classroom_id,classroom_name,building,floor,is_active"


def to_classroom_response(row):
    return {
        "classroomId": row["classroom_id"],
        "classroomName": row["classroom_name"],
        "building": row["building"],
        "floor": row["floor"],
        "isActive": row["is_active"],
    }


@router.get("")
def list_classrooms():
    classrooms = []
    page_size = 100
    offset = 0

    try:
        client = get_supabase_client()

        while True:
            response = (
                client.table("classrooms")
                .select(CLASSROOM_COLUMNS)
                .order("classroom_id")
                .range(offset, offset + page_size - 1)
                .execute()
            )

            if not response.data:
                return classrooms

            classrooms.extend(to_classroom_response(row) for row in response.data)
            offset += len(response.data)

    except (APIError, RequestError, RuntimeError) as error:
        raise HTTPException(
            status_code=503,
            detail="Classroom data is temporarily unavailable.",
        ) from error


@router.get("/{classroomId}")
def get_classroom(classroomId: str):
    try:
        response = (
            get_supabase_client()
            .table("classrooms")
            .select(CLASSROOM_COLUMNS)
            .eq("classroom_id", classroomId)
            .limit(1)
            .execute()
        )
    except (APIError, RequestError, RuntimeError) as error:
        raise HTTPException(
            status_code=503,
            detail="Classroom data is temporarily unavailable.",
        ) from error

    if not response.data:
        raise HTTPException(status_code=404, detail="Classroom not found.")

    return to_classroom_response(response.data[0])