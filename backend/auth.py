import os
import jwt
import secrets

from pathlib import Path
from datetime import datetime, timedelta, timezone

from pwdlib import PasswordHash
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer

BASE = Path(__file__).resolve().parents[1]

AUTH_DIR = BASE / "data" / "auth"
AUTH_DIR.mkdir(parents=True, exist_ok=True)

SECRET_FILE = AUTH_DIR / "jwt_secret.key"

ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60

password_hash = PasswordHash.recommended()

oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="/auth/login"
)


def load_secret_key():

    environment_key = os.getenv(
        "MEDIPULSE_JWT_SECRET"
    )

    if environment_key:
        return environment_key

    if not SECRET_FILE.exists():

        try:

            with SECRET_FILE.open(
                "x", encoding="utf-8"
            ) as file:

                file.write(
                    secrets.token_urlsafe(64)
                )

        except FileExistsError:
            pass

    return SECRET_FILE.read_text(
        encoding="utf-8"
    ).strip()


SECRET_KEY = load_secret_key()


def hash_password(password):

    return password_hash.hash(password)


def verify_password(password, hashed_password):

    return password_hash.verify(
        password,
        hashed_password
    )


def create_access_token(username, role):

    now = datetime.now(timezone.utc)

    payload = {
        "sub": username,
        "role": role,
        "iat": now,
        "exp": now + timedelta(
            minutes=ACCESS_TOKEN_EXPIRE_MINUTES
        ),
        "iss": "medipulse-360"
    }

    return jwt.encode(
        payload,
        SECRET_KEY,
        algorithm=ALGORITHM
    )


def get_current_user(token: str = Depends(oauth2_scheme)):

    try:

        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM],
            issuer="medipulse-360",
            options={
                "require": [
                    "sub", "role", "iat", "exp", "iss"
                ]
            }
        )

    except jwt.InvalidTokenError:

        raise HTTPException(
            status_code=401,
            detail="Invalid or expired access token",
            headers={"WWW-Authenticate": "Bearer"}
        )

    from backend.user_database import get_user_connection

    connection = get_user_connection()

    try:

        user = connection.execute(
            """
            SELECT username, role, is_active
            FROM users
            WHERE username = ?
            """,
            (payload["sub"],)
        ).fetchone()

        if not user or not user["is_active"]:

            raise HTTPException(
                status_code=401,
                detail="User account is inactive or unavailable",
                headers={"WWW-Authenticate": "Bearer"}
            )

        if user["role"] != payload["role"]:

            raise HTTPException(
                status_code=401,
                detail="User permissions changed. Login again.",
                headers={"WWW-Authenticate": "Bearer"}
            )

        return {
            "username": user["username"],
            "role": user["role"]
        }

    finally:

        connection.close()

def require_roles(*allowed_roles):

    def check_role(
        user: dict = Depends(get_current_user)
    ):

        if user["role"] not in allowed_roles:

            raise HTTPException(
                status_code=403,
                detail="Insufficient permissions"
            )

        return user

    return check_role


if __name__ == "__main__":

    test_password = secrets.token_urlsafe(24)

    hashed = hash_password(test_password)

    token = create_access_token(
        "test_admin",
        "Hospital Administrator"
    )

    user = get_current_user(token)

    print("=" * 60)
    print("MEDIPULSE 360 - AUTHENTICATION MODULE")
    print("=" * 60)

    print(
        "Password hashing:",
        verify_password(test_password, hashed)
    )

    print(
        "JWT token generation:",
        bool(token)
    )

    print(
        "JWT token validation:",
        user["username"] == "test_admin"
    )

    print("Role:", user["role"])

    print(
        "Token expiry:",
        ACCESS_TOKEN_EXPIRE_MINUTES,
        "minutes"
    )

    print("Secret key initialized:", bool(SECRET_KEY))

    print("=" * 60)
    print("AUTHENTICATION MODULE READY")
    print("=" * 60)