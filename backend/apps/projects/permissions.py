from django.http import Http404
from rest_framework.permissions import BasePermission

from apps.projects.rbac import get_project_for_request


class IsActiveProjectMember(BasePermission):
    """
    Requires the user to be an active member of the project referenced by `project_key`.
    """

    message = "Not found."

    def has_permission(self, request, view):
        project_key = view.kwargs.get("project_key")
        if not project_key:
            return True
        try:
            get_project_for_request(request=request, project_key=project_key)
        except Http404:
            return False
        return True


