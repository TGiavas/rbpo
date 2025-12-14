from django.contrib import admin
from django.urls import include, path

from apps.core.auth_views import MeView
from apps.core.views import HealthView, ReadyView
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularRedocView,
    SpectacularSwaggerView,
)
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("health/", HealthView.as_view()),
    path("ready/", ReadyView.as_view()),
    path("api/v1/health/", HealthView.as_view()),
    path("api/v1/ready/", ReadyView.as_view()),
    path("api/v1/me/", MeView.as_view()),

    # Auth (JWT)
    path("api/v1/auth/token/", TokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("api/v1/auth/token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("api/v1/", include("apps.assets.api_urls")),
    path("api/v1/", include("apps.pipelines.api_urls")),
    path("api/v1/", include("apps.projects.api_urls")),

    # OpenAPI + Swagger/ReDoc
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    path("api/redoc/", SpectacularRedocView.as_view(url_name="schema"), name="redoc"),
]


