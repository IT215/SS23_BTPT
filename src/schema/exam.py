from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ExamCreate(BaseModel):
    """Payload tạo ca thi (chỉ admin)."""

    title: str = Field(min_length=3, max_length=150)
    subject: str = Field(min_length=1, max_length=100)
    scheduled_at: datetime


class ExamResponse(BaseModel):
    """Thông tin ca thi trả về client."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    subject: str
    scheduled_at: datetime
    locked: bool


class ExamLockResponse(BaseModel):
    """Kết quả khóa ca thi."""

    id: int
    title: str
    locked: bool
