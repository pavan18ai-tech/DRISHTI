import logging

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from app.database import get_supabase_client

router = APIRouter(prefix="/api", tags=["Health"])
logger = logging.getLogger(__name__)


@router.get("/health")
def check_health():
    try:
        (
            get_supabase_client()
            .table("classrooms")
            .select("classroom_id")
            .limit(1)
            .execute()
        )
    except Exception as error:
        logger.warning("Supabase health check failed: %s", type(error).__name__)
        return JSONResponse(
            status_code=503,
            content={"status": "degraded", "database": "unavailable"},
        )

    return {"status": "ok", "database": "connected"}