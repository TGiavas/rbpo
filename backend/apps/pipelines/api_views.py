from typing import Any, cast

from django.db import transaction
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework.generics import ListCreateAPIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.pipelines.models import Pipeline, PipelineVersion
from apps.pipelines.serializers import (
    PipelineCreateSerializer,
    PipelineSerializer,
    PipelineVersionCreateSerializer,
    PipelineVersionSerializer,
)
from apps.projects.rbac import get_project_for_request


@extend_schema_view(post=extend_schema(request=PipelineCreateSerializer, responses={201: PipelineSerializer}))
class PipelineListCreateView(ListCreateAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = PipelineSerializer

    def get_queryset(self):
        project = get_project_for_request(request=self.request, project_key=self.kwargs["project_key"])
        return Pipeline.objects.filter(project=project).order_by("created_at")  # type: ignore[attr-defined]

    def create(self, request, *args, **kwargs):
        create_serializer = PipelineCreateSerializer(data=request.data)
        create_serializer.is_valid(raise_exception=True)
        self.perform_create(create_serializer)
        output = PipelineSerializer(create_serializer.instance, context=self.get_serializer_context())
        headers = self.get_success_headers(output.data)
        return Response(output.data, status=201, headers=headers)

    def perform_create(self, serializer):
        project = get_project_for_request(request=self.request, project_key=self.kwargs["project_key"])
        serializer.save(project=project)


@extend_schema_view(
    post=extend_schema(request=PipelineVersionCreateSerializer, responses={201: PipelineVersionSerializer})
)
class PipelineVersionListCreateView(ListCreateAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = PipelineVersionSerializer

    def _get_pipeline(self) -> Pipeline:
        project = get_project_for_request(request=self.request, project_key=self.kwargs["project_key"])
        return get_object_or_404(Pipeline, id=self.kwargs["pipeline_id"], project=project)

    def get_queryset(self):
        pipeline = self._get_pipeline()
        return PipelineVersion.objects.filter(pipeline=pipeline).order_by("created_at")  # type: ignore[attr-defined]

    def create(self, request, *args, **kwargs):
        create_serializer = PipelineVersionCreateSerializer(data=request.data)
        create_serializer.is_valid(raise_exception=True)
        self.perform_create(create_serializer)
        output = PipelineVersionSerializer(create_serializer.instance, context=self.get_serializer_context())
        headers = self.get_success_headers(output.data)
        return Response(output.data, status=201, headers=headers)

    def perform_create(self, serializer):
        with cast(Any, transaction.atomic)():
            pipeline = self._get_pipeline()
            serializer.save(pipeline=pipeline)


