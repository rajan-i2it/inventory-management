"""
Reports permission classes.

IsReportViewer — grants read access to report endpoints based on the
requesting user's role.  Mirrors the pattern of IsAdminUser in the
accounts app: check role_id first (no JOIN), then access role.name
(one extra SELECT, acceptable for a per-request permission check).
"""

from rest_framework.permissions import BasePermission

# Role names that are granted read access to the entire reports module.
# Add new role names here when the business introduces a new reporting role.
# Must match the exact name stored in the accounts_role table.
_REPORT_VIEWER_ROLES: frozenset[str] = frozenset(["Admin", "Manager", "Analyst"])


class IsReportViewer(BasePermission):
    """
    Allow access only to authenticated users whose role is in _REPORT_VIEWER_ROLES.

    Roles currently permitted: Admin, Manager, Analyst.

    Implementation notes:
      - role_id is checked first to avoid a JOIN when the user has no role.
      - role.name then triggers one extra SELECT (simplejwt does not
        select_related role).  This is acceptable — permission checks run
        once per request and the role table is tiny.
      - All report endpoints are read-only, so object-level permission
        simply delegates to the view-level check.
    """

    message = "You do not have permission to view reports."

    def _has_report_access(self, user) -> bool:
        return (
            bool(user)
            and user.is_authenticated
            and user.role_id is not None
            and user.role.name in _REPORT_VIEWER_ROLES
        )

    def has_permission(self, request, view) -> bool:
        return self._has_report_access(request.user)

    def has_object_permission(self, request, view, obj) -> bool:
        return self._has_report_access(request.user)
