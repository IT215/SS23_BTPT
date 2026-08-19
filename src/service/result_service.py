"""Dịch vụ kết quả thi: xem kết quả của 1 user / toàn bộ (admin)."""
from sqlalchemy.orm import Session

from src.model.exam import Exam
from src.model.result import Result
from src.model.user import User
from src.schema.result import ResultResponse


def _to_response(row) -> ResultResponse:
    return ResultResponse(
        id=row.Result.id,
        username=row.User.username,
        exam_title=row.Exam.title,
        score=row.Result.score,
        submitted_at=row.Result.submitted_at,
    )


def get_results_for_user(db: Session, user_id: int) -> list[ResultResponse]:
    """Kết quả của đúng 1 user — user chỉ xem được của mình (Bẫy 4)."""
    rows = (
        db.query(Result, User, Exam)
        .join(User, User.id == Result.user_id)
        .join(Exam, Exam.id == Result.exam_id)
        .filter(Result.user_id == user_id)
        .order_by(Result.submitted_at)
        .all()
    )
    return [_to_response(row) for row in rows]


def get_all_results(db: Session) -> list[ResultResponse]:
    """Toàn bộ kết quả của mọi user (chỉ admin)."""
    rows = (
        db.query(Result, User, Exam)
        .join(User, User.id == Result.user_id)
        .join(Exam, Exam.id == Result.exam_id)
        .order_by(Result.submitted_at)
        .all()
    )
    return [_to_response(row) for row in rows]
