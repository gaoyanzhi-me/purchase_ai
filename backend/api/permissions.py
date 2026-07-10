# backend/api/permissions.py
"""接口鉴权依赖 — 基于角色和权限码的访问控制"""

from typing import List, Callable

from fastapi import Depends

from backend.api.deps import get_current_user
from backend.core.exceptions import AuthException
from backend.core.error_codes import ErrorCodes


def require_role(role_code: str) -> Callable:
    """要求用户具有指定角色

    Usage:
        @router.get("/admin-only")
        async def admin_api(user=Depends(require_role("ROLE_ADMIN"))):
            ...
    """

    async def role_checker(current_user: dict = Depends(get_current_user)):
        roles: List[str] = current_user.get("roles", [])
        if role_code not in roles:
            raise AuthException(
                ErrorCodes.PERMISSION_DENIED,
                f"需要角色: {role_code}",
            )
        return current_user

    return role_checker


def require_permission(perm_code: str) -> Callable:
    """要求用户具有指定权限码

    Usage:
        @router.post("/order/create")
        async def create_order(user=Depends(require_permission("purchase:order:create"))):
            ...
    """

    async def perm_checker(current_user: dict = Depends(get_current_user)):
        permissions: List[str] = current_user.get("permissions", [])
        # 管理员通配：拥有 admin:* 权限的用户放行所有
        if "admin:*" in permissions:
            return current_user
        if perm_code not in permissions:
            raise AuthException(
                ErrorCodes.PERMISSION_DENIED,
                f"缺少权限: {perm_code}",
            )
        return current_user

    return perm_checker


def require_any_permission(*perm_codes: str) -> Callable:
    """要求用户具有任一权限码

    Usage:
        @router.post("/order/manage")
        async def manage(user=Depends(require_any_permission("purchase:order:create", "purchase:order:edit"))):
            ...
    """

    async def perm_checker(current_user: dict = Depends(get_current_user)):
        permissions: List[str] = current_user.get("permissions", [])
        if "admin:*" in permissions:
            return current_user
        if not any(p in permissions for p in perm_codes):
            raise AuthException(
                ErrorCodes.PERMISSION_DENIED,
                f"缺少权限，需要以下任一: {', '.join(perm_codes)}",
            )
        return current_user

    return perm_checker


def require_all_permissions(*perm_codes: str) -> Callable:
    """要求用户具有全部指定的权限码

    Usage:
        @router.delete("/system/reset")
        async def reset(user=Depends(require_all_permissions("system:manage", "system:reset"))):
            ...
    """

    async def perm_checker(current_user: dict = Depends(get_current_user)):
        permissions: List[str] = current_user.get("permissions", [])
        if "admin:*" in permissions:
            return current_user
        missing = [p for p in perm_codes if p not in permissions]
        if missing:
            raise AuthException(
                ErrorCodes.PERMISSION_DENIED,
                f"缺少权限: {', '.join(missing)}",
            )
        return current_user

    return perm_checker
