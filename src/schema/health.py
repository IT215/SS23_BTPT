from datetime import datetime

from pydantic import BaseModel


class HealthResponse(BaseModel):
    """Schema Response cho endpoint /health (skeleton mẫu)."""

    status: str
    service: str
    server_time: datetime
