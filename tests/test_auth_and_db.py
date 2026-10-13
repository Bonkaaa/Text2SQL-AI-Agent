"""Unit & Integration Tests cho Application Database & Authentication (Phase 1).

Kiểm tra:
- Khởi tạo bảng và tự động seed 3 Personas mẫu (Admin, Analyst, Business User).
- Băm mật khẩu (Bcrypt) và xác thực mật khẩu.
- Tạo và giải mã JWT Access Token.
- Endpoint POST /api/v1/auth/register (Thành công và chặn trùng email).
- Endpoint POST /api/v1/auth/login (Đúng/sai mật khẩu).
- Endpoint POST /api/v1/auth/quick-login (1-Click Login cho các personas).
- Endpoint GET /api/v1/auth/me với Authorization Bearer token.
"""

import pytest
from httpx import ASGITransport, AsyncClient

from src.api.main import app
from src.database import (
    User,
    get_async_db,
    hash_password,
    init_db,
    verify_password,
)
from src.services.auth_service import create_access_token, decode_access_token


@pytest.fixture(autouse=True)
async def setup_test_db():
    """Khởi tạo database và seed dữ liệu trước mỗi test."""
    await init_db()


@pytest.mark.asyncio
async def test_password_hashing():
    """Kiểm tra tính đúng đắn của hàm băm mật khẩu bcrypt."""
    plain = "MySecretPass@2026"
    hashed = hash_password(plain)

    assert hashed != plain
    assert verify_password(plain, hashed) is True
    assert verify_password("WrongPassword", hashed) is False


@pytest.mark.asyncio
async def test_jwt_token_creation_and_decoding():
    """Kiểm tra sinh và giải mã JWT Access Token."""
    user_id = "user_test_123"
    email = "test@enterprise.ai"
    role = "Analyst"

    token = create_access_token(user_id=user_id, email=email, role=role)
    assert isinstance(token, str)
    assert len(token) > 20

    payload = decode_access_token(token)
    assert payload is not None
    assert payload["sub"] == user_id
    assert payload["email"] == email
    assert payload["role"] == role


@pytest.mark.asyncio
async def test_seed_personas_exist():
    """Kiểm tra 3 personas mẫu đã được seed tự động."""
    async for db in get_async_db():
        from sqlalchemy import select

        stmt = select(User)
        result = await db.execute(stmt)
        users = result.scalars().all()

        user_ids = {u.id for u in users}
        assert "admin_lead" in user_ids
        assert "analyst_alex" in user_ids
        assert "business_marcus" in user_ids
        break


@pytest.mark.asyncio
async def test_quick_login_endpoint():
    """Kiểm tra API /api/v1/auth/quick-login cho 1-Click Login."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # 1. Quick login với Admin
        res_admin = await client.post(
            "/api/v1/auth/quick-login",
            json={"persona_id": "admin_lead"},
        )
        assert res_admin.status_code == 200
        data_admin = res_admin.json()
        assert "access_token" in data_admin
        assert data_admin["user"]["role"] == "Admin"
        assert data_admin["user"]["email"] == "admin@enterprise.ai"

        # 2. Quick login với Analyst
        res_analyst = await client.post(
            "/api/v1/auth/quick-login",
            json={"persona_id": "analyst_alex"},
        )
        assert res_analyst.status_code == 200
        data_analyst = res_analyst.json()
        assert data_analyst["user"]["role"] == "Analyst"

        # 3. Quick login với Business User
        res_biz = await client.post(
            "/api/v1/auth/quick-login",
            json={"persona_id": "business_marcus"},
        )
        assert res_biz.status_code == 200
        data_biz = res_biz.json()
        assert data_biz["user"]["role"] == "Business_User"


@pytest.mark.asyncio
async def test_register_and_login_flow():
    """Kiểm tra luồng đăng ký tài khoản mới và đăng nhập thông thường."""
    import uuid

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        test_email = f"user_{uuid.uuid4().hex[:8]}@enterprise.ai"
        test_password = "SecurePassword@123"

        # 1. Đăng ký tài khoản
        res_reg = await client.post(
            "/api/v1/auth/register",
            json={
                "email": test_email,
                "password": test_password,
                "full_name": "Test User Analyst",
                "role": "Analyst",
            },
        )
        assert res_reg.status_code == 201
        reg_data = res_reg.json()
        assert reg_data["user"]["email"] == test_email
        token = reg_data["access_token"]

        # 2. Đăng ký lại cùng email -> Phải báo lỗi 400
        res_reg_dup = await client.post(
            "/api/v1/auth/register",
            json={
                "email": test_email,
                "password": test_password,
                "full_name": "Duplicate User",
                "role": "Analyst",
            },
        )
        assert res_reg_dup.status_code == 400

        # 3. Đăng nhập thành công với mật khẩu đúng
        res_login = await client.post(
            "/api/v1/auth/login",
            json={
                "email": test_email,
                "password": test_password,
            },
        )
        assert res_login.status_code == 200
        login_data = res_login.json()
        assert "access_token" in login_data

        # 4. Đăng nhập thất bại với mật khẩu sai -> Phải báo 401
        res_fail = await client.post(
            "/api/v1/auth/login",
            json={
                "email": test_email,
                "password": "WrongPassword",
            },
        )
        assert res_fail.status_code == 401

        # 5. Gọi /api/v1/auth/me với Bearer Token
        res_me = await client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert res_me.status_code == 200
        me_data = res_me.json()
        assert me_data["email"] == test_email
        assert me_data["full_name"] == "Test User Analyst"
