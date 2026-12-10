"""Password hashing, login tokens, attempt limits and ownership checks."""
import hashlib
import hmac
import os
import threading
import time
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import Depends, HTTPException, Request, Response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from .config import settings
from .database import get_db
from .models import Project, User

COOKIE = "session"
bearer = HTTPBearer(auto_error=False)


def _scrypt(password: str, salt: bytes) -> bytes:
    return hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1)


def hash_password(password: str) -> str:
    salt = os.urandom(16)
    return f"{salt.hex()}:{_scrypt(password, salt).hex()}"


def verify_password(password: str, stored: str) -> bool:
    salt, expected = stored.split(":")
    return hmac.compare_digest(_scrypt(password, bytes.fromhex(salt)).hex(), expected)


# Checked when the email is unknown, so both failures take the same time.
DUMMY_HASH = hash_password("not-a-real-password")


def _fingerprint(password_hash: str) -> str:
    """Changes when the password changes, which ends every older session."""
    return hmac.new(settings.secret_key.encode(), password_hash.encode(), "sha256").hexdigest()[:16]


def create_token(user: User) -> str:
    expires = datetime.now(timezone.utc) + timedelta(hours=settings.token_hours)
    payload = {"sub": str(user.id), "pv": _fingerprint(user.password_hash), "exp": expires}
    return jwt.encode(payload, settings.secret_key, algorithm="HS256")


def start_session(response: Response, user: User) -> str:
    token = create_token(user)
    # httponly: page scripts cannot read it. samesite: other websites cannot send it.
    response.set_cookie(COOKIE, token, max_age=settings.token_hours * 3600, httponly=True,
                        samesite="strict", secure=settings.production, path="/")
    return token


def current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
) -> User:
    error = HTTPException(401, "Please log in")
    token = credentials.credentials if credentials else request.cookies.get(COOKIE)
    if not token:
        raise error
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=["HS256"],
                             options={"require": ["sub", "exp", "pv"]})
    except jwt.PyJWTError:
        raise error
    user = db.get(User, int(payload["sub"]))
    if user is None or not hmac.compare_digest(payload["pv"], _fingerprint(user.password_hash)):
        raise error
    return user


class AttemptLimiter:
    """Counts events per key in a time window. Kept in memory, so it suits one server process."""

    def __init__(self, limit: int, window_seconds: int):
        self.limit, self.window = limit, window_seconds
        self.events: dict[str, list[float]] = {}
        self.lock = threading.Lock()

    def _recent(self, key: str) -> list[float]:
        cutoff = time.monotonic() - self.window
        recent = [t for t in self.events.get(key, []) if t > cutoff]
        if recent:
            self.events[key] = recent
        else:
            self.events.pop(key, None)
        return recent

    def check(self, key: str):
        with self.lock:
            if len(self._recent(key)) >= self.limit:
                raise HTTPException(429, "Too many attempts. Please wait and try again.")

    def record(self, key: str):
        with self.lock:
            self.events[key] = self._recent(key) + [time.monotonic()]

    def reset(self, key: str | None = None):
        with self.lock:
            self.events.clear() if key is None else self.events.pop(key, None)


login_limiter = AttemptLimiter(limit=5, window_seconds=15 * 60)
# Per account, whatever the address, because addresses can be faked behind a proxy.
account_limiter = AttemptLimiter(limit=20, window_seconds=15 * 60)
register_limiter = AttemptLimiter(limit=10, window_seconds=60 * 60)
ai_limiter = AttemptLimiter(limit=30, window_seconds=60 * 60)


def client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


def owned_project(
    project_id: int,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> Project:
    project = db.get(Project, project_id)
    # 404 (not 403) so nobody can discover which ids exist.
    if project is None or project.owner_id != user.id:
        raise HTTPException(404, "Project not found")
    return project
