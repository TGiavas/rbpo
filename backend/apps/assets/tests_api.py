from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from apps.assets.models import Dataset
from apps.projects.models import Project, ProjectMembership, ProjectRole


class DatasetsApiTests(TestCase):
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
        resp = self.client.get("/api/v1/projects/secure-ai/datasets/")
        self.assertEqual(resp.status_code, 401)

    def test_list_scoped_to_project_membership(self):
        Dataset.objects.create(project=self.project1, name="ds1", description="", created_by=self.alice)
        Dataset.objects.create(project=self.project2, name="ds2", description="", created_by=self.bob)

        self.client.force_authenticate(user=self.alice)
        resp = self.client.get("/api/v1/projects/secure-ai/datasets/")
        self.assertEqual(resp.status_code, 200)
        names = {d["name"] for d in resp.json()}
        self.assertEqual(names, {"ds1"})

        # Non-member: treat as not found (project scoping helper)
        resp2 = self.client.get("/api/v1/projects/other/datasets/")
        self.assertEqual(resp2.status_code, 404)

    def test_create_dataset_and_version(self):
        self.client.force_authenticate(user=self.alice)

        create_resp = self.client.post(
            "/api/v1/projects/secure-ai/datasets/",
            data={"name": "my-ds", "description": "test"},
            format="json",
        )
        self.assertEqual(create_resp.status_code, 201)
        dataset_id = create_resp.json()["id"]

        version_resp = self.client.post(
            f"/api/v1/projects/secure-ai/datasets/{dataset_id}/versions/",
            data={
                "version_tag": "v1",
                "content_hash": "abc123",
                "source_type": "URL",
                "source_ref": "https://example.com/data.json",
                "schema_json": {"type": "object"},
            },
            format="json",
        )
        self.assertEqual(version_resp.status_code, 201)

        list_versions = self.client.get(f"/api/v1/projects/secure-ai/datasets/{dataset_id}/versions/")
        self.assertEqual(list_versions.status_code, 200)
        self.assertEqual(len(list_versions.json()), 1)
        self.assertEqual(list_versions.json()[0]["version_tag"], "v1")

    def test_dataset_versions_blocked_for_non_member(self):
        self.client.force_authenticate(user=self.alice)
        ds = Dataset.objects.create(project=self.project1, name="ds1", description="", created_by=self.alice)
        self.client.force_authenticate(user=self.bob)

        resp = self.client.get(f"/api/v1/projects/secure-ai/datasets/{ds.id}/versions/")
        self.assertEqual(resp.status_code, 404)


