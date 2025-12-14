from django.urls import path

from apps.pipelines.api_views import PipelineListCreateView, PipelineVersionListCreateView
from apps.pipelines.run_api_views import (
    PipelineRunListCreateView,
    PipelineRunDetailView,
    PipelineRunStepsView,
)

urlpatterns = [
    path("projects/<slug:project_key>/pipelines/", PipelineListCreateView.as_view(), name="pipelines-list-create"),
    path(
        "projects/<slug:project_key>/pipelines/<uuid:pipeline_id>/versions/",
        PipelineVersionListCreateView.as_view(),
        name="pipeline-versions-list-create",
    ),
    path(
        "projects/<slug:project_key>/pipeline-runs/",
        PipelineRunListCreateView.as_view(),
        name="pipeline-runs-list-create",
    ),
    path(
        "projects/<slug:project_key>/pipeline-runs/<uuid:run_id>/",
        PipelineRunDetailView.as_view(),
        name="pipeline-runs-detail",
    ),
    path(
        "projects/<slug:project_key>/pipeline-runs/<uuid:run_id>/steps/",
        PipelineRunStepsView.as_view(),
        name="pipeline-runs-steps",
    ),
]


