import uuid

from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.projects.models import Project


class Pipeline(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="pipelines")
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["project", "name"], name="uniq_pipeline_name_per_project"),
        ]
        indexes = [
            models.Index(fields=["project", "created_at"]),
            models.Index(fields=["project", "is_active"]),
        ]

    def __str__(self) -> str:
        return f"{self.name} ({self.project.key})"


class PipelineVersion(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    pipeline = models.ForeignKey(Pipeline, on_delete=models.CASCADE, related_name="versions")
    version_tag = models.CharField(max_length=64)
    config_json = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["pipeline", "version_tag"], name="uniq_pipeline_version_tag"),
        ]
        indexes = [
            models.Index(fields=["pipeline", "created_at"]),
        ]

    def __str__(self) -> str:
        return f"{self.pipeline_id} {self.version_tag}"


class PipelineRunStatus(models.TextChoices):
    QUEUED = "QUEUED", "Queued"
    RUNNING = "RUNNING", "Running"
    SUCCEEDED = "SUCCEEDED", "Succeeded"
    FAILED = "FAILED", "Failed"
    CANCELLED = "CANCELLED", "Cancelled"


class PipelineRun(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="pipeline_runs")
    pipeline_version = models.ForeignKey(PipelineVersion, on_delete=models.PROTECT, related_name="runs")
    dataset_version = models.ForeignKey(
        "assets.DatasetVersion",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="pipeline_runs",
    )
    model_version = models.ForeignKey(
        "assets.ModelVersion",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="pipeline_runs",
    )
    status = models.CharField(max_length=16, choices=PipelineRunStatus.choices, default=PipelineRunStatus.QUEUED)
    triggered_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="triggered_pipeline_runs",
    )
    started_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)
    parameters_json = models.JSONField(default=dict, blank=True)
    run_hash = models.CharField(max_length=64, db_index=True)
    error_summary = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            models.Index(fields=["project", "status"]),
            models.Index(fields=["pipeline_version", "created_at"]),
        ]

    def mark_running(self):
        if self.status != PipelineRunStatus.RUNNING:
            self.status = PipelineRunStatus.RUNNING
        if not self.started_at:
            self.started_at = timezone.now()

    def mark_finished(self, *, status: str, error_summary: str = ""):
        self.status = status
        self.finished_at = timezone.now()
        self.error_summary = error_summary


class PipelineStepStatus(models.TextChoices):
    QUEUED = "QUEUED", "Queued"
    RUNNING = "RUNNING", "Running"
    SUCCEEDED = "SUCCEEDED", "Succeeded"
    FAILED = "FAILED", "Failed"
    SKIPPED = "SKIPPED", "Skipped"


class PipelineStepType(models.TextChoices):
    INGEST = "INGEST", "Ingest"
    VALIDATE = "VALIDATE", "Validate"
    INFER = "INFER", "Infer"
    POSTPROCESS = "POSTPROCESS", "Postprocess"
    REPORT = "REPORT", "Report"
    CUSTOM = "CUSTOM", "Custom"


class PipelineStepRun(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    pipeline_run = models.ForeignKey(PipelineRun, on_delete=models.CASCADE, related_name="steps")
    step_index = models.PositiveIntegerField()
    step_type = models.CharField(max_length=16, choices=PipelineStepType.choices)
    name = models.CharField(max_length=255, blank=True)
    status = models.CharField(max_length=16, choices=PipelineStepStatus.choices, default=PipelineStepStatus.QUEUED)
    started_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)
    input_ref = models.JSONField(null=True, blank=True)
    output_ref = models.JSONField(null=True, blank=True)
    logs_ref = models.JSONField(null=True, blank=True)
    error_detail = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["pipeline_run", "step_index"], name="uniq_step_index_per_run"),
        ]
        indexes = [
            models.Index(fields=["pipeline_run", "step_index"]),
            models.Index(fields=["status"]),
        ]

    def mark_running(self):
        if self.status != PipelineStepStatus.RUNNING:
            self.status = PipelineStepStatus.RUNNING
        if not self.started_at:
            self.started_at = timezone.now()

    def mark_finished(self, *, status: str, error_detail: str = ""):
        self.status = status
        self.finished_at = timezone.now()
        self.error_detail = error_detail


