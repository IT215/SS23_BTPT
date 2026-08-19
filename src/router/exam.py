from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from src.database import get_db
from src.role_checker import require_admin
from src.schema.exam import ExamCreate, ExamLockResponse, ExamResponse
from src.service import exam_service

router = APIRouter(tags=["exams"])


@router.get("/exams", response_model=list[ExamResponse])
def list_exams(db: Session = Depends(get_db)):
    """Xem lịch thi — Admin và User đều được (quyền nằm trong PROTECTED_ROUTES)."""
    return exam_service.list_exams(db)


@router.post("/admin/exams", response_model=ExamResponse, status_code=status.HTTP_201_CREATED)
def create_exam(
    payload: ExamCreate,
    db: Session = Depends(get_db),
    _admin=Depends(require_admin),  # phòng thủ theo chiều sâu: middleware đã chặn, đây là lớp 2
):
    """Tạo ca thi — chỉ admin."""
    return exam_service.create_exam(db, payload)


@router.patch("/admin/exams/{exam_id}/lock", response_model=ExamLockResponse)
def lock_exam(
    exam_id: int,
    db: Session = Depends(get_db),
    _admin=Depends(require_admin),
):
    """Khóa ca thi — chỉ admin."""
    return exam_service.lock_exam(db, exam_id)
