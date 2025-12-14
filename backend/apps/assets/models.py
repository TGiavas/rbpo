import uuid

from django.conf import settings
from django.db import models

from apps.projects.models import Project


class Dataset(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="datasets")
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_datasets",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["project", "name"], name="uniq_dataset_name_per_project"),
        ]
        indexes = [
            models.Index(fields=["project", "created_at"]),
        ]

    def __str__(self) -> str:
        return f"{self.name} ({self.project.key})"


class DatasetSourceType(models.TextChoices):
    UPLOAD = "UPLOAD", "Upload"
    URL = "URL", "URL"
    PARTNER_PUSH = "PARTNER_PUSH", "Partner Push"


class DatasetValidationStatus(models.TextChoices):
    PENDING = "PENDING", "Pending"
    VALID = "VALID", "Valid"
    INVALID = "INVALID", "Invalid"


class DatasetVersion(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    dataset = models.ForeignKey(Dataset, on_delete=models.CASCADE, related_name="versions")
    version_tag = models.CharField(max_length=64)
    content_hash = models.CharField(max_length=64)
    source_type = models.CharField(max_length=16, choices=DatasetSourceType.choices)
    source_ref = models.TextField(blank=True)
    schema_json = models.JSONField(default=dict, blank=True)
    validation_status = models.CharField(
        max_length=16,
        choices=DatasetValidationStatus.choices,
        default=DatasetValidationStatus.PENDING,
    )
    validation_report = models.JSONField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["dataset", "version_tag"], name="uniq_dataset_version_tag"),
        ]
        indexes = [
            models.Index(fields=["dataset", "created_at"]),
            models.Index(fields=["validation_status"]),
        ]

    def __str__(self) -> str:
        return f"{self.dataset_id} {self.version_tag}"


class ModelKind(models.TextChoices):
    INFERENCE_API = "INFERENCE_API", "Inference API"
    PYTHON_PACKAGE = "PYTHON_PACKAGE", "Python Package"
    CONTAINER = "CONTAINER", "Container"
    OTHER = "OTHER", "Other"


class Model(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="models")
    name = models.CharField(max_length=255)
    kind = models.CharField(max_length=32, choices=ModelKind.choices)
    owner = models.CharField(max_length=255, blank=True)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["project", "name"], name="uniq_model_name_per_project"),
        ]
        indexes = [
            models.Index(fields=["project", "created_at"]),
        ]

    def __str__(self) -> str:
        return f"{self.name} ({self.project.key})"


class ModelVersionStatus(models.TextChoices):
    ACTIVE = "ACTIVE", "Active"
    DEPRECATED = "DEPRECATED", "Deprecated"


class ModelVersion(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    model = models.ForeignKey(Model, on_delete=models.CASCADE, related_name="versions")
    version_tag = models.CharField(max_length=64)
    artifact_ref = models.TextField(blank=True)
    input_schema_json = models.JSONField(default=dict, blank=True)
    output_schema_json = models.JSONField(default=dict, blank=True)
    status = models.CharField(max_length=16, choices=ModelVersionStatus.choices, default=ModelVersionStatus.ACTIVE)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["model", "version_tag"], name="uniq_model_version_tag"),
        ]
        indexes = [
            models.Index(fields=["model", "created_at"]),
            models.Index(fields=["status"]),
        ]

    def __str__(self) -> str:
        return f"{self.model_id} {self.version_tag}"


