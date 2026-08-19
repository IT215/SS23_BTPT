# Báo cáo — So sánh & triển khai RBAC cho hệ thống thi trực tuyến

> Project: `BT1/` · Framework: FastAPI + SQLAlchemy + PyJWT + bcrypt

---

## Phần A. Phân tích Input/Output của hệ thống phân quyền

### A.1. Dữ liệu có trong JWT

JWT do server ký (HS256) khi đăng nhập, chứa các claim:

| Claim | Giá trị | Vai trò trong phân quyền |
|---|---|---|
| `sub` | id của user (VD `"2"`) | Xác định **ai** đang gọi — dùng cho kiểm tra quyền sở hữu |
| `role` | `"user"` hoặc `"admin"` | **Quyền** của user — so sánh với role cho phép của từng API |
| `username` | tên đăng nhập | Hiển thị / log, không dùng để phân quyền |
| `exp` | thời điểm hết hạn | Token hết hạn → 401 |

> ⚠️ Role nằm **trong token đã ký** (server tin vào chữ ký HS256), **không** phải header do client tự đặt (`X-User-Role`) — header đó ai cũng giả mạo được.

### A.2. Dữ liệu cần lấy từ hệ thống (DB)

| Dữ liệu | Nơi lấy | Dùng để |
|---|---|---|
| `role` của user lúc đăng nhập | bảng `roles` (qua FK `users.role_id`) | Đóng dấu vào JWT |
| User có còn tồn tại không | bảng `users` | (tuỳ chọn) loại user đã bị xoá |
| Danh sách ca thi | bảng `exams` | trả về client |
| Kết quả thi theo `user_id` | bảng `results` + join `users`, `exams` | xem kết quả của mình / admin xem hết |

### A.3. Thông tin request dùng để phân quyền

| Thành phần request | Dùng để |
|---|---|
| `method` + `path` | Xác định API nào đang được gọi → tra bảng phân quyền |
| `Authorization: Bearer <token>` | Lấy danh tính (auth) |
| Path parameter (`{exam_id}`, `{user_id}`) | Kiểm tra quyền sở hữu / tìm ca thi |
| Body (tạo ca thi) | Nghiệp vụ, không dùng để phân quyền |

### A.4. Kết quả trả về

| Trường hợp | Mã HTTP | Nội dung |
|---|---|---|
| Được phép truy cập | `200` / `201` | Dữ liệu: ca thi, kết quả, token… |
| Thiếu / sai / hết hạn token | `401` | `{"detail": "Không thể xác thực..."}` |
| Đã đăng nhập nhưng sai role | `403` | `{"detail": "Bạn không có quyền..."}` |
| Ca thi không tồn tại | `404` | `{"detail": "Không tìm thấy ca thi"}` |

---

## Phần B. Đề xuất giải pháp

### Giải pháp 1 — Dependency tại từng endpoint

Mỗi endpoint nhạy cảm khai báo dependency kiểm tra role:

```python
require_admin = RoleChecker("admin")

@router.post("/admin/exams")
def create_exam(payload: ExamCreate, db=Depends(get_db), _admin=Depends(require_admin)):
    ...
```

- **Ưu:** dễ đọc (nhìn thẳng vào khai báo là biết quyền), dễ test từng endpoint, xử lý path param tự nhiên, CORS preflight không dính dáng.
- **Nhược:** chủ yếu là **dựa vào kỷ luật của lập trình viên** — quên `Depends(require_admin)` là endpoint bị hở (Bẫy 3). Role chỉ được chặn đúng endpoint có khai báo, không có "mặc định chặn".

### Giải pháp 2 — Authorization Middleware thuần

Middleware so khớp `(method, path)` với bảng `PROTECTED_ROUTES`:

```python
PROTECTED_ROUTES = {
    ("POST", "/admin/exams"): ["admin"],
    ("GET", "/admin/results"): ["admin"],
}
```

- **Ưu:** tập trung 1 nơi, một chỗ sửa cả hệ thống đổi theo; bẫy 3 được giảm bớt (có bảng route rõ ràng).
- **Nhược:** nếu chỉ so sánh **chuỗi** thì `PATCH /admin/exams/10/lock` không khớp `/admin/exams/{exam_id}/lock` (Bẫy 1); phải tự parse URL; middleware không có ngữ cảnh nghiệp vụ nên kiểm tra quyền sở hữu (Bẫy 4) phải viết tay rất vụng về; dễ sót endpoint công khai khi bảng route không đầy đủ.

### Giải pháp 3 — Kết hợp (Middleware + Dependency) ⭐

- **Middleware (`AuthMiddleware`) xử lý thông tin chung:** bỏ qua OPTIONS (Bẫy 2), tìm route thật bằng `path_regex` của chính FastAPI (Bẫy 1), giải mã JWT → 401, chặn sai role theo `PROTECTED_ROUTES` (Bẫy 3), đặt user vào `request.state`.
- **Dependency xử lý quyền nghiệp vụ cụ thể:** `require_owner_or_admin` kiểm tra quyền sở hữu dữ liệu (Bẫy 4); `RoleChecker("admin")` xác nhận lại vai trò tại endpoint (phòng thủ theo chiều sâu).

---

## Phần C. So sánh và lựa chọn

| Tiêu chí | Dependency | Middleware | Phương án kết hợp |
|---|---|---|---|
| Dễ đọc code | ✅ Rõ ràng tại từng endpoint | ⚠️ Phải đối chiếu bảng route | ✅ Vừa có bảng route, vừa có khai báo endpoint |
| Khả năng tái sử dụng | ✅ `RoleChecker` dùng lại được | ✅ Một middleware dùng chung | ✅ Cả hai tầng đều tái dùng được |
| Nguy cơ bỏ sót phân quyền | ❌ Quên `Depends` là hở | ⚠️ Sót bảng route | ✅ Mặc định chặn ở middleware + dependency nhắc lại |
| Xử lý path parameter | ✅ FastAPI làm sẵn | ❌ So chuỗi dễ hỏng `{id}` | ✅ Dùng `path_regex` của chính router |
| Xử lý CORS preflight | ✅ Không liên quan | ⚠️ Phải tự bỏ qua OPTIONS | ✅ Bỏ qua OPTIONS + CORS ngoài cùng (LIFO) |
| Kiểm tra quyền sở hữu dữ liệu | ✅ Dependency nhận `user_id` từ path | ❌ Middleware thiếu ngữ cảnh nghiệp vụ | ✅ `require_owner_or_admin` |
| Khả năng kiểm thử | ✅ Test từng endpoint | ⚠️ Test phải đi qua middleware | ✅ Test toàn luồng request |
| Khả năng bảo trì | ⚠️ Thêm quyền phải sửa từng endpoint | ✅ Sửa 1 bảng route | ✅ Bảng route + dependency tách biệt rõ ràng |
| Hiệu năng | ✅ Không thêm bước | ⚠️ Chạy trên mọi request | ⚠️ Chạy trên mọi request nhưng chỉ decode 1 lần |

### Lựa chọn: **Phương án kết hợp (Giải pháp 3)**

**Lý do chọn:**
1. **Phòng thủ theo chiều sâu** — middleware chặn sai role ngay từ cổng (không phụ thuộc việc lập trình viên có nhớ `Depends` hay không), dependency xác nhận lại tại endpoint nên một lớp hở thì lớp kia vẫn chặn.
2. **Xử lý được đủ 4 bẫy** — path param nhờ `path_regex` của FastAPI, OPTIONS bỏ qua ở middleware, quên dependency vẫn bị chặn, quyền sở hữu được dependency xử lý đúng ngữ cảnh nghiệp vụ.
3. **Đúng khuyến nghị của FastAPI** — *middleware cho việc chung toàn hệ thống (auth, CORS), dependency cho việc liên quan nghiệp vụ (phân quyền chi tiết)*.

**Trường hợp không nên dùng giải pháp này:**
- Hệ thống quá nhỏ (1–2 endpoint nhạy cảm) → middleware thêm độ phức tạp không cần thiết; dùng dependency thuần đơn giản hơn.
- Khi cần phân quyền **theo dữ liệu động** (mỗi bản ghi có chủ sở hữu/ACL riêng, quyết định phải query DB phức tạp) → đừng nhồi vào middleware; chỉ nên dùng dependency/service layer.
- Khi có nhiều framework/gateway phía trước (API Gateway đã lo auth) → middleware ở ứng dụng sẽ trùng việc.

---

## Phần D. Thiết kế và triển khai

### D.1. Lưu đồ giải pháp kết hợp

```
Request đến
    │
    ▼
[CORS Middleware]  (khai báo SAU -> chạy TRƯỚC, LIFO)
    │  └─ OPTIONS preflight? ──→ trả 200 kèm header CORS (không cần JWT) — Bẫy 2
    ▼
[AuthMiddleware]  ────────────────────────────────────────────────┐
    │                                                            │
    ├─ method == OPTIONS ────────────────────────────────→ cho đi tiếp
    ├─ tìm Route thật bằng request.app.routes (path_regex)       │
    │    └─ (method, route.path) có trong PROTECTED_ROUTES?       │
    │         ├─ KHÔNG (endpoint công khai /health, /auth/login) → cho đi tiếp
    │         └─ CÓ: giải mã JWT từ Authorization header          │
    │              ├─ token thiếu/sai/hết hạn ──────────→ 401
    │              ├─ role không nằm trong danh sách ───→ 403 (Bẫy 3)
    │              └─ đặt user vào request.state ────────→ cho đi tiếp
    ▼
[Endpoint]  ── Dependency tầng 2:
    │   • RoleChecker("admin")        → 403 nếu sai role (phòng thủ 2)
    │   • require_owner_or_admin      → 403 nếu user_id ≠ token.id (Bẫy 4)
    ▼
[Service → DB] trả dữ liệu 200/201
```

### D.2. Pseudocode của `AuthMiddleware`

```
dispatch(request, call_next):
    if request.method == "OPTIONS":            # Bẫy 2
        return call_next(request)
    route = find_route(app.routes, method, path)   # Bẫy 1: dùng path_regex
    rule = PROTECTED_ROUTES.get((method, route.path))
    if rule is None:                           # công khai
        return call_next(request)
    try:
        user = decode_token(Authorization header)  # 401 nếu sai/hết hạn
    except 401: return JSON 401
    if user.role not in rule:                  # Bẫy 3
        return JSON 403
    request.state.current_user = user
    return call_next(request)
```

### D.3. Cấu trúc source code

```
src/
├── main.py                       # create_app() factory: middleware + routers + seed
├── database.py                   # engine (MySQL mặc định, SQLite khi test)
├── security.py                   # create_access_token / decode_token / get_current_user
├── role_checker.py               # RoleChecker, require_admin, require_owner_or_admin
├── seed.py                       # roles + users + exams + results demo
├── middleware/auth_middleware.py # AuthMiddleware + PROTECTED_ROUTES
├── model/                        # role, user, exam, result
├── schema/                       # token, exam, result, health
├── service/                      # auth_service, exam_service, result_service
└── router/                       # auth, exam, result, health
tests/test_rbac.py                # 10 test case
```

### D.4. Cách xử lý 4 bẫy dữ liệu

| Bẫy | Cách xử lý | Vị trí |
|---|---|---|
| **1. Path parameter** | Tra bảng bằng `route.path` (pattern có `{exam_id}`) lấy từ `path_regex` của chính FastAPI — không so chuỗi URL thô | `auth_middleware._match_route()` |
| **2. OPTIONS preflight** | `if method == "OPTIONS": return call_next(...)`; đồng thời `CORSMiddleware` khai báo SAU nên chạy NGOÀI CÙNG (LIFO) tự trả lời preflight | `auth_middleware.dispatch()` + `main.py` |
| **3. Quên gắn dependency** | Middleware mặc định chặn theo `PROTECTED_ROUTES`: endpoint `/admin/*` không khai báo `Depends(require_admin)` vẫn bị 403 nếu user sai role | `auth_middleware` |
| **4. User đổi ID trên URL** | `require_owner_or_admin`: admin xem được mọi người; user chỉ khi `user_id == token.id`, ngược lại 403 | `role_checker.require_owner_or_admin()` |

### D.5. Danh sách API triển khai

| Method | Endpoint | Quyền |
|---|---|---|
| GET | `/health` | Công khai |
| POST | `/auth/login` | Công khai |
| GET | `/exams` | `user`, `admin` |
| GET | `/users/me/results` | `user`, `admin` |
| GET | `/users/{user_id}/results` | `user` (chỉ của mình), `admin` |
| POST | `/admin/exams` | `admin` |
| PATCH | `/admin/exams/{exam_id}/lock` | `admin` |
| GET | `/admin/results` | `admin` |

### D.6. Kết quả test (10/10 PASS)

| # | Test | Kết quả mong đợi | Kết quả |
|---|---|---|---|
| 1 | `test_public_health_no_auth` (endpoint công khai) | 200 | ✅ |
| 2 | `test_cors_preflight_options_no_jwt` (CORS preflight) | 200 + header CORS, không cần JWT | ✅ |
| 3 | `test_invalid_token_returns_401` (token rác) | 401 | ✅ |
| 4 | `test_expired_token_returns_401` (token hết hạn) | 401 | ✅ |
| 5 | `test_user_cannot_create_exam` (role: user gọi admin) | 403 | ✅ |
| 6 | `test_user_cannot_lock_exam` (role: user gọi admin) | 403 | ✅ |
| 7 | `test_user_sees_only_own_results` (ownership) | 200, chỉ kết quả của mình | ✅ |
| 8 | `test_user_cannot_view_other_users_results` (ownership — Bẫy 4) | 403 | ✅ |
| 9 | `test_admin_can_create_exam` (bổ sung) | 201 | ✅ |
| 10 | `test_admin_can_view_all_results` (bổ sung) | 200, nhiều user | ✅ |

### D.7. Cách chạy

```bash
cd BT1
source .venv/bin/activate

# Chạy test (tự dùng SQLite tạm, không cần MySQL)
python -m pytest tests -v

# Chạy server (mặc định MySQL; có thể ghi đè bằng sqlite khi không có MySQL)
DATABASE_URL="sqlite:///./bt2.db" python -m uvicorn src.main:app --reload

# Đăng nhập lấy token (dữ liệu seed: admin/admin123, student01/student123)
curl -s -X POST http://127.0.0.1:8000/auth/login -d "username=admin&password=admin123"

# Gọi API bảo vệ
curl -s -H "Authorization: Bearer <TOKEN>" http://127.0.0.1:8000/exams
```
