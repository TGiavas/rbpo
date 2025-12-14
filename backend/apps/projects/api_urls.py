from django.urls import path

from apps.projects.api_views import ProjectDetailView, ProjectListCreateView

urlpatterns = [
    path("projects/", ProjectListCreateView.as_view(), name="projects-list-create"),
    path("projects/<slug:project_key>/", ProjectDetailView.as_view(), name="projects-detail"),
]


