from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from apps.projects.models import Project, ProjectMembership, ProjectRole


class ProjectsApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        User = get_user_model()
        self.alice = User.objects.create_user(username="alice", password="pw12345")
        self.bob = User.objects.create_user(username="bob", password="pw12345")

    def test_projects_requires_auth(self):
        resp = self.client.get("/api/v1/projects/")
        self.assertEqual(resp.status_code, 401)

    def test_list_scoped_to_memberships(self):
        p1 = Project.objects.create(key="secure-ai", name="Secure AI")
        p2 = Project.objects.create(key="other", name="Other")
        ProjectMembership.objects.create(project=p1, user=self.alice, role=ProjectRole.OWNER)
        ProjectMembership.objects.create(project=p2, user=self.bob, role=ProjectRole.OWNER)

        self.client.force_authenticate(user=self.alice)
        resp = self.client.get("/api/v1/projects/")
        self.assertEqual(resp.status_code, 200)
        keys = {p["key"] for p in resp.json()}
        self.assertEqual(keys, {"secure-ai"})

    def test_create_project_creates_owner_membership(self):
        self.client.force_authenticate(user=self.alice)
        resp = self.client.post(
            "/api/v1/projects/",
            data={"key": "new-proj", "name": "New Proj", "description": ""},
            format="json",
        )
        self.assertEqual(resp.status_code, 201)
        project = Project.objects.get(key="new-proj")
        membership = ProjectMembership.objects.get(project=project, user=self.alice)
        self.assertEqual(membership.role, ProjectRole.OWNER)

    def test_detail_requires_membership(self):
        project = Project.objects.create(key="secure-ai", name="Secure AI")
        ProjectMembership.objects.create(project=project, user=self.alice, role=ProjectRole.OWNER)

        self.client.force_authenticate(user=self.bob)
        resp = self.client.get("/api/v1/projects/secure-ai/")
        self.assertEqual(resp.status_code, 404)

        self.client.force_authenticate(user=self.alice)
        resp2 = self.client.get("/api/v1/projects/secure-ai/")
        self.assertEqual(resp2.status_code, 200)
        self.assertEqual(resp2.json()["key"], "secure-ai")


