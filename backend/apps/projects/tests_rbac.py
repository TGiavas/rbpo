from django.contrib.auth import get_user_model
from django.http import Http404
from django.test import RequestFactory, TestCase

from apps.projects.models import Project, ProjectMembership, ProjectRole
from apps.projects.rbac import get_project_for_request


class ProjectRbacHelperTests(TestCase):
    def setUp(self):
        self.rf = RequestFactory()
        User = get_user_model()
        self.alice = User.objects.create_user(username="alice", password="pw")
        self.bob = User.objects.create_user(username="bob", password="pw")
        self.project = Project.objects.create(key="secure-ai", name="Secure AI")

    def test_get_project_for_request_404_for_non_member(self):
        request = self.rf.get("/fake")
        request.user = self.bob
        with self.assertRaises(Http404):
            get_project_for_request(request=request, project_key="secure-ai")

    def test_get_project_for_request_ok_for_member(self):
        ProjectMembership.objects.create(project=self.project, user=self.alice, role=ProjectRole.OWNER, active=True)
        request = self.rf.get("/fake")
        request.user = self.alice
        project = get_project_for_request(request=request, project_key="secure-ai")
        self.assertEqual(project.key, "secure-ai")


