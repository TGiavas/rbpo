from django.http import Http404
from django.shortcuts import get_object_or_404

from apps.projects.models import Project, ProjectMembership


def get_project_for_request(*, request, project_key: str) -> Project:
    """
    Load a Project by key and enforce that the request user is an active member.

    We intentionally return 404 for non-members to avoid leaking the existence of projects.
    (Matches current API behavior.)
    """
    project = get_object_or_404(Project, key=project_key)

    # If user is anonymous, treat as non-member.
    user = getattr(request, "user", None)
    if not user or not getattr(user, "is_authenticated", False):
        raise Http404

    get_object_or_404(ProjectMembership, project=project, user=user, active=True)
    return project


