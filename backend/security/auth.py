"""
KAREEM AI — Security & Authentication
JWT auth, RBAC, MFA, rate limiting, PII detection.
"""

import hashlib
import logging
import time
from datetime import datetime, timedelta, timezone
from enum import Enum
from typing import Annotated, List, Optional
from uuid import uuid4

from fastapi import Depends, HTTPException, Security, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
import jwt
from passlib.context import CryptContext
from pydantic import BaseModel, EmailStr

from core.config import settings

logger = logging.getLogger(__name__)

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
security_scheme = HTTPBearer()


class UserRole(str, Enum):
    ADMIN      = "admin"
    POWER_USER = "power_user"
    USER       = "user"
    READONLY   = "readonly"
    GUEST      = "guest"


class User(BaseModel):
    id: str
    email: str
    username: str
    role: UserRole = UserRole.USER
    is_active: bool = True
    is_verified: bool = False
    created_at: Optional[str] = None
    preferences: dict = {}


class TokenPayload(BaseModel):
    sub: str           # user_id
    email: str
    role: str
    exp: int
    iat: int
    jti: str           # JWT ID for revocation


class LoginRequest(BaseModel):
    email: EmailStr
    password: str
    totp_code: Optional[str] = None


class LoginResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    user: User


class RegisterRequest(BaseModel):
    email: EmailStr
    username: str
    password: str


# ─── Password ──────────────────────────────────────

def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


def validate_password_strength(password: str) -> List[str]:
    """Return list of password issues (empty = valid)."""
    issues = []
    if len(password) < 8:
        issues.append("At least 8 characters required")
    if not any(c.isupper() for c in password):
        issues.append("At least one uppercase letter required")
    if not any(c.isdigit() for c in password):
        issues.append("At least one digit required")
    if not any(c in "!@#$%^&*()_+-=[]{}|;':\",./<>?" for c in password):
        issues.append("At least one special character required")
    return issues


# ─── JWT ──────────────────────────────────────────

def create_access_token(user: User) -> str:
    now = datetime.now(timezone.utc)
    expire = now + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    payload = {
        "sub": user.id,
        "email": user.email,
        "role": user.role,
        "exp": int(expire.timestamp()),
        "iat": int(now.timestamp()),
        "jti": str(uuid4()),
        "type": "access",
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def create_refresh_token(user_id: str) -> str:
    now = datetime.now(timezone.utc)
    expire = now + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    payload = {
        "sub": user_id,
        "exp": int(expire.timestamp()),
        "iat": int(now.timestamp()),
        "jti": str(uuid4()),
        "type": "refresh",
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def decode_token(token: str) -> dict:
    try:
        return jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],
        )
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has expired",
        )
    except jwt.InvalidTokenError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid token: {str(e)}",
        )


# ─── Auth Dependency ────────────────────────────────

async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Security(security_scheme),
) -> User:
    """FastAPI dependency: validate JWT and return current user."""
    token = credentials.credentials
    payload = decode_token(token)

    if payload.get("type") != "access":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token type",
        )

    # TODO: Check token revocation list (Redis)
    # revoked = await redis.sismember("revoked_tokens", payload["jti"])
    # if revoked: raise HTTPException(401, "Token revoked")

    return User(
        id=payload["sub"],
        email=payload["email"],
        role=payload.get("role", UserRole.USER),
        username=payload.get("email", "").split("@")[0],
    )


def require_role(*roles: UserRole):
    """Role-based access control decorator factory."""
    async def role_checker(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Insufficient permissions. Required: {[r.value for r in roles]}",
            )
        return current_user
    return role_checker


# Admin-only dependency
require_admin = require_role(UserRole.ADMIN)
require_power_user = require_role(UserRole.ADMIN, UserRole.POWER_USER)


# ─── PII Detection ───────────────────────────────────

class PIIDetector:
    """
    Detect and optionally redact PII from text.
    Uses pattern matching (fast) — presidio for production.
    """

    import re as _re

    PATTERNS = {
        "email":        r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b",
        "phone":        r"\b(?:\+?1[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}\b",
        "ssn":          r"\b\d{3}-\d{2}-\d{4}\b",
        "credit_card":  r"\b(?:\d{4}[-\s]?){3}\d{4}\b",
        "ip_address":   r"\b(?:\d{1,3}\.){3}\d{1,3}\b",
    }

    def scan(self, text: str) -> dict:
        """Scan text for PII entities."""
        import re
        found = {}
        for entity_type, pattern in self.PATTERNS.items():
            matches = re.findall(pattern, text, re.IGNORECASE)
            if matches:
                found[entity_type] = len(matches)
        return found

    def redact(self, text: str) -> str:
        """Replace PII with placeholders."""
        import re
        redacted = text
        replacements = {
            "email":        "[EMAIL]",
            "phone":        "[PHONE]",
            "ssn":          "[SSN]",
            "credit_card":  "[CARD]",
            "ip_address":   "[IP]",
        }
        for entity_type, replacement in replacements.items():
            pattern = self.PATTERNS[entity_type]
            redacted = re.sub(pattern, replacement, redacted, flags=re.IGNORECASE)
        return redacted


# ─── Rate Limiter ─────────────────────────────────────

class RateLimiter:
    """Simple in-memory rate limiter (use Redis in production)."""

    def __init__(self, max_requests: int = 100, window_seconds: int = 60):
        self._requests = {}  # user_id → (count, window_start)
        self.max_requests = max_requests
        self.window_seconds = window_seconds

    def is_allowed(self, identifier: str) -> bool:
        now = time.time()
        if identifier not in self._requests:
            self._requests[identifier] = (1, now)
            return True

        count, window_start = self._requests[identifier]
        if now - window_start > self.window_seconds:
            self._requests[identifier] = (1, now)
            return True

        if count >= self.max_requests:
            return False

        self._requests[identifier] = (count + 1, window_start)
        return True


# Global instances
pii_detector = PIIDetector()
rate_limiter = RateLimiter(
    max_requests=settings.API_RATE_LIMIT,
    window_seconds=60,
)
