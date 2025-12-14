from typing import Any, cast

from django.db import transaction
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework.generics import ListCreateAPIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.assets.models import Dataset, DatasetValidationStatus, DatasetVersion, Model, ModelVersion
from apps.assets.serializers import (
    DatasetCreateSerializer,
    DatasetSerializer,
    DatasetVersionCreateSerializer,
    DatasetVersionSerializer,
    ModelCreateSerializer,
    ModelSerializer,
    ModelVersionCreateSerializer,
    ModelVersionSerializer,
)
from apps.assets.tasks import validate_dataset_version
from apps.projects.rbac import get_project_for_request


@extend_schema_view(post=extend_schema(request=DatasetCreateSerializer, responses={201: DatasetSerializer}))
class DatasetListCreateView(ListCreateAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = DatasetSerializer

    def get_queryset(self):
        project = get_project_for_request(request=self.request, project_key=self.kwargs["project_key"])
        return Dataset.objects.filter(project=project).order_by("created_at")  # type: ignore[attr-defined]

    def create(self, request, *args, **kwargs):
        """
        Accept a minimal create payload, but return the full Dataset representation (incl. id).
        """
        create_serializer = DatasetCreateSerializer(data=request.data)
        create_serializer.is_valid(raise_exception=True)
        self.perform_create(create_serializer)
        output = DatasetSerializer(create_serializer.instance, context=self.get_serializer_context())
        headers = self.get_success_headers(output.data)
        return Response(output.data, status=201, headers=headers)

    def perform_create(self, serializer):
        project = get_project_for_request(request=self.request, project_key=self.kwargs["project_key"])
        serializer.save(project=project, created_by=self.request.user)


@extend_schema_view(
    post=extend_schema(request=DatasetVersionCreateSerializer, responses={201: DatasetVersionSerializer})
)
class DatasetVersionListCreateView(ListCreateAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = DatasetVersionSerializer

    def _get_dataset(self) -> Dataset:
        project = get_project_for_request(request=self.request, project_key=self.kwargs["project_key"])
        return get_object_or_404(Dataset, id=self.kwargs["dataset_id"], project=project)

    def get_queryset(self):
        dataset = self._get_dataset()
        return DatasetVersion.objects.filter(dataset=dataset).order_by("created_at")  # type: ignore[attr-defined]

    def create(self, request, *args, **kwargs):
        create_serializer = DatasetVersionCreateSerializer(data=request.data)
        create_serializer.is_valid(raise_exception=True)
        self.perform_create(create_serializer)
        output = DatasetVersionSerializer(create_serializer.instance, context=self.get_serializer_context())
        headers = self.get_success_headers(output.data)
        return Response(output.data, status=201, headers=headers)

    def perform_create(self, serializer):
        with cast(Any, transaction.atomic)():
            dataset = self._get_dataset()
            serializer.save(dataset=dataset)


@extend_schema_view(post=extend_schema(request=ModelCreateSerializer, responses={201: ModelSerializer}))
class ModelListCreateView(ListCreateAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = ModelSerializer

    def get_queryset(self):
        project = get_project_for_request(request=self.request, project_key=self.kwargs["project_key"])
        return Model.objects.filter(project=project).order_by("created_at")  # type: ignore[attr-defined]

    def create(self, request, *args, **kwargs):
        create_serializer = ModelCreateSerializer(data=request.data)
        create_serializer.is_valid(raise_exception=True)
        self.perform_create(create_serializer)
        output = ModelSerializer(create_serializer.instance, context=self.get_serializer_context())
        headers = self.get_success_headers(output.data)
        return Response(output.data, status=201, headers=headers)

    def perform_create(self, serializer):
        project = get_project_for_request(request=self.request, project_key=self.kwargs["project_key"])
        serializer.save(project=project)


@extend_schema_view(
    post=extend_schema(request=ModelVersionCreateSerializer, responses={201: ModelVersionSerializer})
)
class ModelVersionListCreateView(ListCreateAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = ModelVersionSerializer

    def _get_model(self) -> Model:
        project = get_project_for_request(request=self.request, project_key=self.kwargs["project_key"])
        return get_object_or_404(Model, id=self.kwargs["model_id"], project=project)

    def get_queryset(self):
        model = self._get_model()
        return ModelVersion.objects.filter(model=model).order_by("created_at")  # type: ignore[attr-defined]

    def create(self, request, *args, **kwargs):
        create_serializer = ModelVersionCreateSerializer(data=request.data)
        create_serializer.is_valid(raise_exception=True)
        self.perform_create(create_serializer)
        output = ModelVersionSerializer(create_serializer.instance, context=self.get_serializer_context())
        headers = self.get_success_headers(output.data)
        return Response(output.data, status=201, headers=headers)

    def perform_create(self, serializer):
        with cast(Any, transaction.atomic)():
            model = self._get_model()
            serializer.save(model=model)


@extend_schema_view(post=extend_schema(responses={200: DatasetVersionSerializer}))
class DatasetVersionValidateView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, project_key: str, version_id: str):
        project = get_project_for_request(request=request, project_key=project_key)
        dv = get_object_or_404(DatasetVersion, id=version_id, dataset__project=project)

        with cast(Any, transaction.atomic)():
            dv.validation_status = DatasetValidationStatus.PENDING
            dv.validation_report = None
            dv.save()
            transaction.on_commit(lambda: validate_dataset_version.delay(str(dv.id)))  # type: ignore[attr-defined]

        # Return the queued state consistently (in eager-mode the task may have already run).
        return Response(DatasetVersionSerializer(dv, context={"request": request}).data, status=200)


