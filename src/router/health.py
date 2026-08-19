from fastapi import APIRouter

from src.schema.health import HealthResponse
from src.service import health as health_service

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
def health_check() -> HealthResponse:
    """Endpoint kiểm tra service có hoạt động hay không (skeleton mẫu)."""
    return health_service.get_health_status()
