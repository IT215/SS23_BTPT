from datetime import datetime

from src.schema.health import HealthResponse


def get_health_status() -> HealthResponse:
    """Trả về trạng thái hoạt động của service (skeleton mẫu).

    Đây là file ví dụ cho quy ước: router chỉ gọi service,
    service chịu toàn bộ logic nghiệp vụ.
    """
    return HealthResponse(
        status="ok",
        service="BT1",
        server_time=datetime.now(),
    )
