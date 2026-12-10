import hashlib
import hmac
import re
import secrets
import sqlite3
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, ConfigDict, Field, field_validator

from backend.storage import connect, timestamp

router = APIRouter(prefix="/api/auth", tags=["Accounts"])
bearer = HTTPBearer(auto_error=False)


class Credentials(BaseModel):
    model_config = ConfigDict(extra="forbid")
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=1, max_length=256)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value):
        value = value.strip().casefold()
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", value):
            raise ValueError("Enter a valid email address")
        return value


class Registration(Credentials):
    password: str = Field(min_length=10, max_length=256)


def password_digest(password, salt):
    return hashlib.scrypt(
        password.encode(), salt=salt, n=2**15, r=8, p=3, maxmem=64 << 20
    ).hex()


def create_user(path, credentials, role="user"):
    salt = secrets.token_bytes(16)
    encoded = salt.hex() + "." + password_digest(credentials.password, salt)
    try:
        with connect(path) as db:
            cursor = db.execute(
                "INSERT INTO users(email,password_hash,role) VALUES(?,?,?)",
                (credentials.email, encoded, role),
            )
            return {"id": cursor.lastrowid, "email": credentials.email, "role": role}
    except sqlite3.IntegrityError as exc:
        raise HTTPException(409, "An account with this email already exists") from exc


def token_hash(raw):
    return hashlib.sha256(raw.encode()).hexdigest()


def current_user(
    request: Request, credentials: HTTPAuthorizationCredentials | None = Depends(bearer)
):
    if credentials:
        with connect(request.app.state.database) as db:
            row = db.execute(
                """SELECT users.id,email,role FROM sessions JOIN users ON users.id=sessions.user_id
                   WHERE token_hash=? AND expires_at>?""",
                (
                    token_hash(credentials.credentials),
                    timestamp(request.app.state.clock()),
                ),
            ).fetchone()
            if row:
                return dict(row)
    raise HTTPException(
        401, "Sign in to continue", headers={"WWW-Authenticate": "Bearer"}
    )


def require_admin(user=Depends(current_user)):
    if user["role"] != "admin":
        raise HTTPException(403, "Administrator access required")
    return user


@router.post("/register", status_code=201)
def register(body: Registration, request: Request):
    return create_user(request.app.state.database, body)


@router.post("/login")
def login(body: Credentials, request: Request):
    with connect(request.app.state.database) as db:
        user = db.execute("SELECT * FROM users WHERE email=?", (body.email,)).fetchone()
        # Do comparable password work even when there is no matching account.
        salt, expected = (
            user["password_hash"].split(".") if user else ("00" * 16, "00" * 64)
        )
        actual = password_digest(body.password, bytes.fromhex(salt))
        if not hmac.compare_digest(actual, expected) or user is None:
            raise HTTPException(401, "Email or password is incorrect")
        raw = secrets.token_urlsafe(32)
        expiry = request.app.state.clock() + timedelta(hours=12)
        db.execute(
            "INSERT INTO sessions VALUES(?,?,?)",
            (token_hash(raw), user["id"], timestamp(expiry)),
        )
    return {
        "access_token": raw,
        "token_type": "bearer",
        "role": user["role"],
        "email": user["email"],
    }


@router.get("/me")
def profile(user=Depends(current_user)):
    return user
