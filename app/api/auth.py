
import hmac
import os

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.auth_schemas import LoginRequest, LoginResponse
from app.db.database import get_db
from app.models.rbac import User
from app.security.authentication import create_access_token


router = APIRouter(
    prefix="/api/v1/auth",
    tags=["Authentication"],
)


DEMO_ACCOUNTS = {
    "anjali": "DEMO_HR_MANAGER_PASSWORD",
    "shreyansh": "DEMO_ENGINEER_PASSWORD",
    "raj": "DEMO_EMPLOYEE_PASSWORD",
}

# Admin password is configured separately on the backend.
AUTH_ACCOUNTS = {
    **DEMO_ACCOUNTS,
    "admin": "ADMIN_PASSWORD",
}


@router.post("/login", response_model=LoginResponse)
def login(
    request: LoginRequest,
    db: Session = Depends(get_db),
):
    username = request.username.strip().lower()

    password_variable = AUTH_ACCOUNTS.get(username)

    if not password_variable:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password.",
        )

    configured_password = os.getenv(password_variable)

    if not configured_password or not hmac.compare_digest(
        request.password,
        configured_password,
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password.",
        )

    user = (
        db.query(User)
        .filter(
            User.username == username,
            User.is_active.is_(True),
        )
        .first()
    )

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password.",
        )

    expiration_minutes = int(
        os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30")
    )

    return LoginResponse(
        access_token=create_access_token(username),
        expires_in=expiration_minutes * 60,
    )
