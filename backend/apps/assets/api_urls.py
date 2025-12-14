from django.urls import path

from apps.assets.api_views import (
    DatasetListCreateView,
    DatasetVersionListCreateView,
    DatasetVersionValidateView,
    ModelListCreateView,
    ModelVersionListCreateView,
)

urlpatterns = [
    path("projects/<slug:project_key>/datasets/", DatasetListCreateView.as_view(), name="datasets-list-create"),
    path(
        "projects/<slug:project_key>/datasets/<uuid:dataset_id>/versions/",
        DatasetVersionListCreateView.as_view(),
        name="dataset-versions-list-create",
    ),
    path(
        "projects/<slug:project_key>/dataset-versions/<uuid:version_id>/validate/",
        DatasetVersionValidateView.as_view(),
        name="dataset-version-validate",
    ),
    path("projects/<slug:project_key>/models/", ModelListCreateView.as_view(), name="models-list-create"),
    path(
        "projects/<slug:project_key>/models/<uuid:model_id>/versions/",
        ModelVersionListCreateView.as_view(),
        name="model-versions-list-create",
    ),
]


