"""
Role-Based Access Control for the BPMN Dashboard.
Three built-in personas: Priya (VP Operations), Marcus (Process Engineer),
Elena (Business Analyst), plus Admin.

Authentication uses hashed API keys stored in the database.
"""

import hashlib
import secrets
from typing import Optional, Dict, Any

from fastapi import Header, HTTPException, status, Depends
from sqlalchemy.orm import Session

from backend.data.storage import get_db
from backend.bpmn.models import BPMNUser, Tenant, UserRole


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _hash_key(api_key: str) -> str:
    """Return the SHA-256 hex digest of an API key."""
    return hashlib.sha256(api_key.encode()).hexdigest()


def generate_api_key() -> str:
    """Generate a secure random API key."""
    return secrets.token_urlsafe(32)


# ---------------------------------------------------------------------------
# Default seed users (for demo / bootstrap)
# ---------------------------------------------------------------------------

DEMO_USERS: Dict[str, Dict[str, Any]] = {
    "priya-demo-key-2026": {
        "username": "priya",
        "role": UserRole.VP_OPERATIONS,
        "tenant": "demo-corp",
    },
    "marcus-demo-key-2026": {
        "username": "marcus",
        "role": UserRole.PROCESS_ENGINEER,
        "tenant": "demo-corp",
    },
    "elena-demo-key-2026": {
        "username": "elena",
        "role": UserRole.BUSINESS_ANALYST,
        "tenant": "demo-corp",
    },
    "admin-demo-key-2026": {
        "username": "admin",
        "role": UserRole.ADMIN,
        "tenant": "demo-corp",
    },
}


# ---------------------------------------------------------------------------
# FastAPI dependency: resolve caller from X-API-Key header
# ---------------------------------------------------------------------------

class CurrentUser:
    """Resolved, authenticated user context."""

    def __init__(
        self,
        username: str,
        role: str,
        tenant_id: int,
        tenant_name: str,
    ) -> None:
        self.username = username
        self.role = role
        self.tenant_id = tenant_id
        self.tenant_name = tenant_name

    def can_view_developer_detail(self) -> bool:
        return self.role in (UserRole.PROCESS_ENGINEER, UserRole.ADMIN)

    def can_approve_recommendations(self) -> bool:
        return self.role in (
            UserRole.VP_OPERATIONS,
            UserRole.PROCESS_ENGINEER,
            UserRole.ADMIN,
        )

    def can_manage_config(self) -> bool:
        return self.role in (UserRole.PROCESS_ENGINEER, UserRole.ADMIN)

    def is_admin(self) -> bool:
        return self.role == UserRole.ADMIN

    def to_dict(self) -> Dict[str, Any]:
        return {
            "username": self.username,
            "role": self.role,
            "tenant_id": self.tenant_id,
            "tenant_name": self.tenant_name,
        }


def get_current_user(
    x_api_key: Optional[str] = Header(default=None, alias="X-API-Key"),
    db: Session = Depends(get_db),
) -> CurrentUser:
    """FastAPI dependency: authenticate via X-API-Key header."""
    if not x_api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing X-API-Key header",
        )

    # Fast-path: check demo keys without hitting the DB
    if x_api_key in DEMO_USERS:
        info = DEMO_USERS[x_api_key]
        # Ensure tenant exists in DB (lazy bootstrap)
        tenant = db.query(Tenant).filter(Tenant.name == info["tenant"]).first()
        if not tenant:
            tenant = Tenant(
                name=info["tenant"],
                api_key_hash=_hash_key(x_api_key),
            )
            db.add(tenant)
            db.commit()
            db.refresh(tenant)
        return CurrentUser(
            username=info["username"],
            role=info["role"],
            tenant_id=tenant.id,
            tenant_name=tenant.name,
        )

    # DB lookup for registered users
    key_hash = _hash_key(x_api_key)
    user: Optional[BPMNUser] = (
        db.query(BPMNUser)
        .filter(BPMNUser.api_key_hash == key_hash, BPMNUser.is_active == True)  # noqa: E712
        .first()
    )
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or revoked API key",
        )
    return CurrentUser(
        username=user.username,
        role=user.role,
        tenant_id=user.tenant_id,
        tenant_name=user.tenant.name if user.tenant else "unknown",
    )


def require_role(*roles: str):
    """Return a FastAPI dependency that asserts the caller has one of the given roles."""

    def _check(user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
        if user.role not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{user.role}' is not permitted for this action",
            )
        return user

    return _check
