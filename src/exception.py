class AppException(Exception):
    """Exception nghiệp vụ cơ bản: mang theo status_code + message.

    Service chỉ cần raise, main.py sẽ bắt và trả về JSON chuẩn
    (không để lộ stack trace ra phía client).
    """

    def __init__(self, status_code: int, message: str):
        self.status_code = status_code
        self.message = message
        super().__init__(message)


class NotFoundException(AppException):
    """Dữ liệu/tài nguyên không tồn tại (HTTP 404)."""

    def __init__(self, message: str = "Không tìm thấy tài nguyên"):
        super().__init__(status_code=404, message=message)


class BadRequestException(AppException):
    """Dữ liệu gửi lên không hợp lệ về mặt nghiệp vụ (HTTP 400)."""

    def __init__(self, message: str = "Yêu cầu không hợp lệ"):
        super().__init__(status_code=400, message=message)


class ConflictException(AppException):
    """Dữ liệu đã tồn tại / xung đột (HTTP 409)."""

    def __init__(self, message: str = "Dữ liệu đã tồn tại trên hệ thống"):
        super().__init__(status_code=409, message=message)
