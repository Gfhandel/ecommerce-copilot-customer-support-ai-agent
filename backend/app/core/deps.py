from dataclasses import dataclass
from enum import Enum
from typing import Optional
from fastapi import Depends
from app.core.exceptions import InvalidTokenError, RBACPermissionDenied


class UserRole(str, Enum):
    CUSTOMER = "CUSTOMER"
    MANAGER = "MANAGER"
    SUPPORT_AGENT = "SUPPORT_AGENT"


@dataclass
class ERPDeps:
    """Dependency context injected into all Pydantic AI agent tool runs."""
    user_id: str
    user_role: UserRole

    @property
    def is_manager(self) -> bool:
        return self.user_role == UserRole.MANAGER

    def resolve_customer_scope(self, requested_customer_id: Optional[str]) -> Optional[str]:
        """Allow managers to filter/list any customer in their tenant; restrict non-managers to their own user_id."""
        if self.is_manager:
            return requested_customer_id
        if requested_customer_id and requested_customer_id != self.user_id:
            raise RBACPermissionDenied("Access denied: cannot query another customer's records.")
        return self.user_id


def parse_role(role_str: str) -> UserRole:
    normalized = role_str.upper().strip()
    for role in UserRole:
        if role.value == normalized:
            return role
    raise InvalidTokenError(f"Invalid role '{role_str}' in authentication token.")


def _get_verified_access_token():
    # Imported lazily to avoid circular imports between core.deps and auth.dependencies
    from app.modules.auth.dependencies import AccessTokenBearer
    return AccessTokenBearer()


async def get_erp_deps(
    token_details: dict = Depends(_get_verified_access_token()),
) -> ERPDeps:
    """FastAPI request dependency extracting verified user context from the Bearer JWT."""
    user_claims = token_details.get("user") or {}
    user_id = str(user_claims.get("user_uid") or "").strip()
    role_str = str(user_claims.get("role") or "").strip()

    if not user_id or not role_str:
        raise InvalidTokenError("Access token is missing required user or role claims.")

    return ERPDeps(
        user_id=user_id,
        user_role=parse_role(role_str),
    )
