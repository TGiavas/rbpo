from typing import Any, cast

from django.db import transaction
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework.generics import ListCreateAPIView, ListAPIView, RetrieveAPIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.assets.models import DatasetVersion, ModelVersion
from apps.pipelines.models import PipelineRun, PipelineStepRun, PipelineVersion
from apps.pipelines.run_serializers import (
    PipelineRunCreateSerializer,
    PipelineRunSerializer,
    PipelineStepRunSerializer,
)
from apps.pipelines.services import compute_run_hash
from apps.pipelines.tasks import execute_pipeline_run
from apps.projects.rbac import get_project_for_request


@extend_schema_view(
    post=extend_schema(request=PipelineRunCreateSerializer, responses={201: PipelineRunSerializer}),
)
class PipelineRunListCreateView(ListCreateAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = PipelineRunSerializer

    def get_queryset(self):
        project = get_project_for_request(request=self.request, project_key=self.kwargs["project_key"])
        return PipelineRun.objects.filter(project=project).order_by("-created_at")  # type: ignore[attr-defined]

    def create(self, request, *args, **kwargs):
        with cast(Any, transaction.atomic)():
            project = get_project_for_request(request=request, project_key=self.kwargs["project_key"])
            create_ser = PipelineRunCreateSerializer(data=request.data)
            create_ser.is_valid(raise_exception=True)
            data = cast(dict[str, Any], create_ser.validated_data)

            pipeline_version = get_object_or_404(
                PipelineVersion,
                id=data["pipeline_version_id"],
                pipeline__project=project,
            )

            dataset_version = None
            if data.get("dataset_version_id"):
                dataset_version = get_object_or_404(
                    DatasetVersion,
                    id=data["dataset_version_id"],
                    dataset__project=project,
                )

            model_version = None
            if data.get("model_version_id"):
                model_version = get_object_or_404(
                    ModelVersion,
                    id=data["model_version_id"],
                    model__project=project,
                )

            params = data.get("parameters_json") or {}
            run_hash = compute_run_hash(
                pipeline_version_id=str(pipeline_version.id),
                dataset_version_id=str(dataset_version.id) if dataset_version else None,
                model_version_id=str(model_version.id) if model_version else None,
                parameters_json=params,
            )

            run = PipelineRun.objects.create(  # type: ignore[attr-defined]
                project=project,
                pipeline_version=pipeline_version,
                dataset_version=dataset_version,
                model_version=model_version,
                status="QUEUED",
                triggered_by=request.user,
                parameters_json=params,
                run_hash=run_hash,
            )

            # Schedule execution after commit. In eager mode this runs immediately after commit.
            transaction.on_commit(lambda: execute_pipeline_run.delay(str(run.id)))  # type: ignore[attr-defined]

        run.refresh_from_db()
        return Response(PipelineRunSerializer(run).data, status=201)


class PipelineRunDetailView(RetrieveAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = PipelineRunSerializer
    lookup_url_kwarg = "run_id"

    def get_object(self):
        project = get_project_for_request(request=self.request, project_key=self.kwargs["project_key"])
        return get_object_or_404(PipelineRun, id=self.kwargs["run_id"], project=project)


class PipelineRunStepsView(ListAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = PipelineStepRunSerializer

    def get_queryset(self):
        project = get_project_for_request(request=self.request, project_key=self.kwargs["project_key"])
        run = get_object_or_404(PipelineRun, id=self.kwargs["run_id"], project=project)
        return PipelineStepRun.objects.filter(pipeline_run=run).order_by("step_index")  # type: ignore[attr-defined]


