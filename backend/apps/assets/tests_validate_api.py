import json
import tempfile

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from apps.assets.models import Dataset, DatasetSourceType, DatasetValidationStatus, DatasetVersion
from apps.projects.models import Project, ProjectMembership, ProjectRole


class DatasetVersionValidateApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        User = get_user_model()
        self.alice = User.objects.create_user(username="alice", password="pw12345")
        self.bob = User.objects.create_user(username="bob", password="pw12345")

        self.project = Project.objects.create(key="secure-ai", name="Secure AI")
        other = Project.objects.create(key="other", name="Other")
        ProjectMembership.objects.create(project=self.project, user=self.alice, role=ProjectRole.OWNER, active=True)
        ProjectMembership.objects.create(project=other, user=self.bob, role=ProjectRole.OWNER, active=True)

        self.dataset = Dataset.objects.create(project=self.project, name="ds1", description="", created_by=self.alice)

    def test_validate_marks_valid(self):
        schema = {"type": "object", "properties": {"x": {"type": "string"}}, "required": ["x"]}
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump({"x": "ok"}, f)
            path = f.name

        dv = DatasetVersion.objects.create(
            dataset=self.dataset,
            version_tag="v1",
            content_hash="abc123",
            source_type=DatasetSourceType.PARTNER_PUSH,
            source_ref=path,
            schema_json=schema,
        )

        self.client.force_authenticate(user=self.alice)
        with self.captureOnCommitCallbacks(execute=True):
            resp = self.client.post(
                f"/api/v1/projects/secure-ai/dataset-versions/{dv.id}/validate/",
                data={},
                format="json",
            )
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["validation_status"], DatasetValidationStatus.PENDING)

        dv.refresh_from_db()
        self.assertEqual(dv.validation_status, DatasetValidationStatus.VALID)

    def test_validate_marks_invalid(self):
        schema = {"type": "object", "properties": {"x": {"type": "string"}}, "required": ["x"]}
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump({"x": 123}, f)
            path = f.name

        dv = DatasetVersion.objects.create(
            dataset=self.dataset,
            version_tag="v1",
            content_hash="abc123",
            source_type=DatasetSourceType.PARTNER_PUSH,
            source_ref=path,
            schema_json=schema,
        )

        self.client.force_authenticate(user=self.alice)
        with self.captureOnCommitCallbacks(execute=True):
            resp = self.client.post(
                f"/api/v1/projects/secure-ai/dataset-versions/{dv.id}/validate/",
                data={},
                format="json",
            )
        self.assertEqual(resp.status_code, 200)

        dv.refresh_from_db()
        self.assertEqual(dv.validation_status, DatasetValidationStatus.INVALID)
        self.assertIsInstance(dv.validation_report, dict)

    def test_non_member_gets_404(self):
        dv = DatasetVersion.objects.create(
            dataset=self.dataset,
            version_tag="v1",
            content_hash="abc123",
            source_type=DatasetSourceType.PARTNER_PUSH,
            source_ref="/tmp/does-not-matter.json",
            schema_json={"type": "object"},
        )

        self.client.force_authenticate(user=self.bob)
        resp = self.client.post(f"/api/v1/projects/secure-ai/dataset-versions/{dv.id}/validate/", data={}, format="json")
        self.assertEqual(resp.status_code, 404)


