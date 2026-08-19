"""Dịch vụ ca thi: xem, tạo, khóa."""
from sqlalchemy.orm import Session

from src.exception import NotFoundException
from src.model.exam import Exam
from src.schema.exam import ExamCreate, ExamLockResponse, ExamResponse


def list_exams(db: Session) -> list[Exam]:
    """Danh sách ca thi (Admin và User đều xem được)."""
    return db.query(Exam).order_by(Exam.scheduled_at).all()


def create_exam(db: Session, payload: ExamCreate) -> Exam:
    """Tạo ca thi mới (chỉ admin — quyền đã được middleware + dependency chặn)."""
    exam = Exam(
        title=payload.title,
        subject=payload.subject,
        scheduled_at=payload.scheduled_at,
        locked=False,
    )
    db.add(exam)
    db.commit()
    db.refresh(exam)
    return exam


def lock_exam(db: Session, exam_id: int) -> ExamLockResponse:
    """Khóa ca thi (chỉ admin)."""
    exam = db.query(Exam).filter(Exam.id == exam_id).first()
    if exam is None:
        raise NotFoundException("Không tìm thấy ca thi")

    exam.locked = True
    db.commit()
    db.refresh(exam)
    return ExamLockResponse(id=exam.id, title=exam.title, locked=exam.locked)
