from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from apps.projects.models import Project, ProjectMembership, ProjectRole


class PipelinesApiTests(TestCase):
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
        resp = self.client.get("/api/v1/projects/secure-ai/pipelines/")
        self.assertEqual(resp.status_code, 401)

    def test_create_pipeline_and_version(self):
        self.client.force_authenticate(user=self.alice)

        create_resp = self.client.post(
            "/api/v1/projects/secure-ai/pipelines/",
            data={"name": "pipe1", "description": "", "is_active": True},
            format="json",
        )
        self.assertEqual(create_resp.status_code, 201)
        pipeline_id = create_resp.json()["id"]

        version_resp = self.client.post(
            f"/api/v1/projects/secure-ai/pipelines/{pipeline_id}/versions/",
            data={
                "version_tag": "2025-12-01",
                "config_json": {
                    "steps": [
                        {"type": "INGEST", "name": "Ingest dataset", "params": {"mode": "copy"}},
                        {"type": "VALIDATE", "name": "Validate schema", "params": {"schema_source": "dataset_version"}},
                    ]
                },
            },
            format="json",
        )
        self.assertEqual(version_resp.status_code, 201)

        list_versions = self.client.get(f"/api/v1/projects/secure-ai/pipelines/{pipeline_id}/versions/")
        self.assertEqual(list_versions.status_code, 200)
        self.assertEqual(len(list_versions.json()), 1)
        self.assertEqual(list_versions.json()[0]["version_tag"], "2025-12-01")

    def test_pipeline_list_scoped(self):
        self.client.force_authenticate(user=self.alice)
        resp = self.client.get("/api/v1/projects/other/pipelines/")
        self.assertEqual(resp.status_code, 404)

    def test_invalid_config_rejected(self):
        self.client.force_authenticate(user=self.alice)
        create_resp = self.client.post(
            "/api/v1/projects/secure-ai/pipelines/",
            data={"name": "pipe1", "description": "", "is_active": True},
            format="json",
        )
        pipeline_id = create_resp.json()["id"]

        bad_resp = self.client.post(
            f"/api/v1/projects/secure-ai/pipelines/{pipeline_id}/versions/",
            data={"version_tag": "v1", "config_json": {"steps": [{"type": "NOPE"}]}},
            format="json",
        )
        self.assertEqual(bad_resp.status_code, 400)


