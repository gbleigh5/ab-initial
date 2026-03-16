from rest_framework import permissions


class IsRole(permissions.BasePermission):
    def __init__(self, *roles: str) -> None:
        self.roles = roles

    def has_permission(self, request, view) -> bool:
        user = request.user
        return bool(user and user.is_authenticated and getattr(user, "role", None) in self.roles)


class IsAdminOrAuditor(permissions.BasePermission):
    def has_permission(self, request, view) -> bool:
        user = request.user
        return bool(
            user
            and user.is_authenticated
            and getattr(user, "role", None) in {"SUPER_ADMIN", "BANK_ADMIN", "AUDITOR"}
        )
