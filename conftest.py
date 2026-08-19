"""Cấu hình pytest: dùng SQLite tạm để test chạy độc lập không cần MySQL.

File này nằm ở root project nên pytest chèn rootdir vào sys.path
(giúp `import src` chạy được) và được nạp TRƯỚC mọi module src.
"""
import os
import tempfile

os.environ["DATABASE_URL"] = f"sqlite:///{tempfile.mkdtemp()}/bt2_test.db"
