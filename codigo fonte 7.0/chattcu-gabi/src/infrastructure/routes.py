from fastapi import APIRouter

from src.controller.health_check import router as health_check_controller
from src.controller.process_audio_controller import router as process_audio_controller

router = APIRouter()

router.include_router(
    health_check_controller, prefix="/api/health", tags=["health-check"]
)

router.include_router(process_audio_controller, prefix="/api", tags=["gabi"])
