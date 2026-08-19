from datetime import datetime

from pydantic import BaseModel


class ResultResponse(BaseModel):
    """Một dòng kết quả thi (đã join thêm tên user / ca thi để dễ đọc)."""

    id: int
    username: str
    exam_title: str
    score: float
    submitted_at: datetime
