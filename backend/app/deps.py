"""Shared FastAPI dependencies: current-user resolution (JWT or API key),
admin guard and a lightweight in-memory rate limiter."""
import time
from collections import defaultdict, deque

from fastapi import Depends, Header, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from .config import settings
from .database import get_db
from .models import ApiKey, User
from .security import decode_token, hash_api_key

oauth2_scheme = OAuth2PasswordBearer(tokenUrl=f"{settings.api_v1_prefix}/auth/token", auto_error=False)


def get_current_user(
    token: str | None = Depends(oauth2_scheme),
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
    db: Session = Depends(get_db),
) -> User:
    """Accept either a bearer JWT (web app) or an X-API-Key header (developers)."""
    # 1) API key path
    if x_api_key:
        hashed = hash_api_key(x_api_key)
        key = (
            db.query(ApiKey)
            .filter(ApiKey.hashed_key == hashed, ApiKey.is_active.is_(True))
            .first()
        )
        if key:
            key.request_count += 1
            from datetime import datetime
            key.last_used_at = datetime.utcnow()
            db.commit()
            user = db.get(User, key.user_id)
            if user and user.is_active:
                return user
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid API key")

    # 2) JWT path
    if not token:
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            "Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )
    payload = decode_token(token)
    if not payload or "sub" not in payload:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid token")
    user = db.get(User, payload["sub"])
    if not user or not user.is_active:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "User not found or inactive")
    return user


def require_admin(user: User = Depends(get_current_user)) -> User:
    if not user.is_admin:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Admin privileges required")
    return user


# ------------------------- Rate limiting ------------------------
# Simple sliding-window limiter keyed by client identity. For multi-process /
# multi-node deployments swap this for a Redis-backed limiter (slowapi).
_buckets: dict[str, deque] = defaultdict(deque)


def rate_limiter(request: Request) -> None:
    ident = request.headers.get("X-API-Key") or request.client.host if request.client else "anon"
    now = time.time()
    window = 60.0
    bucket = _buckets[ident]
    while bucket and now - bucket[0] > window:
        bucket.popleft()
    if len(bucket) >= settings.rate_limit_per_minute:
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "Rate limit exceeded")
    bucket.append(now)
