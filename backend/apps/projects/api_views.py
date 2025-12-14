from django.db import transaction
from rest_framework.generics import ListCreateAPIView, RetrieveAPIView
from rest_framework.permissions import IsAuthenticated

from apps.projects.models import Project, ProjectMembership, ProjectRole
from apps.projects.rbac import get_project_for_request
from apps.projects.serializers import ProjectCreateSerializer, ProjectSerializer


class ProjectListCreateView(ListCreateAPIView):
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return (
            Project.objects.filter(memberships__user=self.request.user, memberships__active=True)
            .distinct()
            .order_by("key")
        )

    def get_serializer_class(self):
        if self.request.method == "POST":
            return ProjectCreateSerializer
        return ProjectSerializer

    @transaction.atomic
    def perform_create(self, serializer):
        project = serializer.save()
        ProjectMembership.objects.create(
            project=project,
            user=self.request.user,
            role=ProjectRole.OWNER,
            active=True,
        )


class ProjectDetailView(RetrieveAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = ProjectSerializer

    def get_object(self):
        return get_project_for_request(request=self.request, project_key=self.kwargs["project_key"])


