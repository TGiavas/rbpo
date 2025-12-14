from typing import Any

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from apps.pipelines.models import Pipeline, PipelineVersion
from apps.projects.models import Project, ProjectMembership, ProjectRole


class PipelineRunsApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        User = get_user_model()
        self.alice = User.objects.create_user(username="alice", password="pw12345")
        self.bob = User.objects.create_user(username="bob", password="pw12345")

        self.project = Project.objects.create(key="secure-ai", name="Secure AI")
        other = Project.objects.create(key="other", name="Other")
        ProjectMembership.objects.create(project=self.project, user=self.alice, role=ProjectRole.OWNER, active=True)
        ProjectMembership.objects.create(project=other, user=self.bob, role=ProjectRole.OWNER, active=True)

        pipeline = Pipeline.objects.create(project=self.project, name="p1", description="", is_active=True)
        self.pipeline_version = PipelineVersion.objects.create(
            pipeline=pipeline,
            version_tag="v1",
            config_json={"steps": [{"type": "INGEST"}, {"type": "REPORT"}]},
        )

    def test_create_run_executes_in_eager_mode_and_creates_steps(self):
        self.client.force_authenticate(user=self.alice)
        # The API schedules execution using transaction.on_commit(...).
        # Django TestCase wraps each test in a transaction that doesn't commit,
        # so we must force execution of on_commit callbacks here.
        with self.captureOnCommitCallbacks(execute=True):
            resp: Any = self.client.post(
                "/api/v1/projects/secure-ai/pipeline-runs/",
                data={"pipeline_version_id": str(self.pipeline_version.id)},
                format="json",
            )
        self.assertEqual(resp.status_code, 201)
        run_id = resp.json()["id"]

        # In eager mode it should already be finished
        detail: Any = self.client.get(f"/api/v1/projects/secure-ai/pipeline-runs/{run_id}/")
        self.assertEqual(detail.status_code, 200)
        self.assertEqual(detail.json()["status"], "SUCCEEDED")

        steps: Any = self.client.get(f"/api/v1/projects/secure-ai/pipeline-runs/{run_id}/steps/")
        self.assertEqual(steps.status_code, 200)
        self.assertEqual(len(steps.json()), 2)

    def test_non_member_cannot_create_run(self):
        self.client.force_authenticate(user=self.bob)
        resp: Any = self.client.post(
            "/api/v1/projects/secure-ai/pipeline-runs/",
            data={"pipeline_version_id": str(self.pipeline_version.id)},
            format="json",
        )
        self.assertEqual(resp.status_code, 404)


