from django.contrib.auth import get_user_model
from django.db import IntegrityError
from django.test import TestCase

from apps.projects.models import Project, ProjectMembership, ProjectRole


class ProjectModelsTests(TestCase):
    def test_project_key_unique(self):
        Project.objects.create(key="secure-ai", name="Secure AI")
        with self.assertRaises(IntegrityError):
            Project.objects.create(key="secure-ai", name="Duplicate Key")

    def test_membership_unique_per_project_user(self):
        user = get_user_model().objects.create_user(username="alice", password="pw")
        project = Project.objects.create(key="secure-ai", name="Secure AI")

        ProjectMembership.objects.create(project=project, user=user, role=ProjectRole.OWNER)
        with self.assertRaises(IntegrityError):
            ProjectMembership.objects.create(project=project, user=user, role=ProjectRole.ANALYST)


