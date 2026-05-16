import logging

from fastapi import FastAPI

from app.config.settings import settings
from app.routes.report import router

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
)

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=(
        "Production-grade IoT log ingestion API. "
        "Upload a CSV of sensor readings and receive a full statistical report "
        "with anomaly detection and data quality assessment."
    ),
)

app.include_router(router)


@app.get("/health", tags=["ops"])
async def health_check():
    return {"status": "ok", "version": settings.app_version}
