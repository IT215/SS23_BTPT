# Import các model (bảng) tại đây để SQLAlchemy "biết" chúng
# khi main.py gọi Base.metadata.create_all().
from src.model import role  # noqa: F401
from src.model import user  # noqa: F401
from src.model import exam  # noqa: F401
from src.model import result  # noqa: F401
