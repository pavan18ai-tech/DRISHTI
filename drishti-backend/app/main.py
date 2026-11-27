from fastapi import FastAPI

from app.config import APP_NAME
from app.routes.alerts import router as alerts_router
from app.routes.analytics import router as analytics_router
from app.routes.classrooms import router as classrooms_router
from app.routes.dashboard import router as dashboard_router
from app.routes.energy import router as energy_router
from app.routes.health import router as health_router
from app.routes.occupancy import router as occupancy_router
from app.routes.evaluation import router as evaluation_router

app = FastAPI(title=APP_NAME)
app.include_router(classrooms_router)
app.include_router(occupancy_router)
app.include_router(energy_router)
app.include_router(alerts_router)
app.include_router(evaluation_router)
app.include_router(dashboard_router)
app.include_router(analytics_router)
app.include_router(health_router)


@app.get("/")
def read_root() -> dict[str, str]:
    return {"message": "DRISHTI backend is running"}