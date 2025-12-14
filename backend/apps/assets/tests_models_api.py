from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from apps.projects.models import Project, ProjectMembership, ProjectRole


class ModelsApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        User = get_user_model()
        self.alice = User.objects.create_user(username="alice", password="pw12345")
        self.bob = User.objects.create_user(username="bob", password="pw12345")

        self.project1 = Project.objects.create(key="secure-ai", name="Secure AI")
        self.project2 = Project.objects.create(key="other", name="Other")
        ProjectMembership.objects.create(project=self.project1, user=self.alice, role=ProjectRole.OWNER, active=True)
        ProjectMembership.objects.create(project=self.project2, user=self.bob, role=ProjectRole.OWNER, active=True)

    def test_requires_auth(self):
        resp = self.client.get("/api/v1/projects/secure-ai/models/")
        self.assertEqual(resp.status_code, 401)

    def test_model_list_scoped_to_project_membership(self):
        self.client.force_authenticate(user=self.alice)
        resp = self.client.get("/api/v1/projects/other/models/")
        self.assertEqual(resp.status_code, 404)

    def test_create_model_and_version(self):
        self.client.force_authenticate(user=self.alice)

        create_resp = self.client.post(
            "/api/v1/projects/secure-ai/models/",
            data={"name": "m1", "kind": "INFERENCE_API", "owner": "team-a", "description": ""},
            format="json",
        )
        self.assertEqual(create_resp.status_code, 201)
        model_id = create_resp.json()["id"]

        version_resp = self.client.post(
            f"/api/v1/projects/secure-ai/models/{model_id}/versions/",
            data={
                "version_tag": "1.0.0",
                "artifact_ref": "https://example.com/model",
                "input_schema_json": {"type": "object"},
                "output_schema_json": {"type": "object"},
                "status": "ACTIVE",
            },
            format="json",
        )
        self.assertEqual(version_resp.status_code, 201)

        list_versions = self.client.get(f"/api/v1/projects/secure-ai/models/{model_id}/versions/")
        self.assertEqual(list_versions.status_code, 200)
        self.assertEqual(len(list_versions.json()), 1)
        self.assertEqual(list_versions.json()[0]["version_tag"], "1.0.0")

    def test_model_versions_blocked_for_non_member(self):
        self.client.force_authenticate(user=self.alice)
        create_resp = self.client.post(
            "/api/v1/projects/secure-ai/models/",
            data={"name": "m1", "kind": "OTHER", "owner": "", "description": ""},
            format="json",
        )
        model_id = create_resp.json()["id"]

        self.client.force_authenticate(user=self.bob)
        resp = self.client.get(f"/api/v1/projects/secure-ai/models/{model_id}/versions/")
        self.assertEqual(resp.status_code, 404)


