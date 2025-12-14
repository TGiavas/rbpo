from rest_framework import serializers

from apps.pipelines.models import PipelineRun, PipelineStepRun


class PipelineRunSerializer(serializers.ModelSerializer):
    class Meta:
        model = PipelineRun
        fields = (
            "id",
            "project",
            "pipeline_version",
            "dataset_version",
            "model_version",
            "status",
            "triggered_by",
            "started_at",
            "finished_at",
            "parameters_json",
            "run_hash",
            "error_summary",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "project",
            "status",
            "triggered_by",
            "started_at",
            "finished_at",
            "run_hash",
            "error_summary",
            "created_at",
            "updated_at",
        )


class PipelineRunCreateSerializer(serializers.Serializer):
    pipeline_version_id = serializers.UUIDField()
    dataset_version_id = serializers.UUIDField(required=False, allow_null=True)
    model_version_id = serializers.UUIDField(required=False, allow_null=True)
    # Render as an object in OpenAPI (and accept arbitrary JSON-like values).
    parameters_json = serializers.DictField(required=False, child=serializers.JSONField())


class PipelineStepRunSerializer(serializers.ModelSerializer):
    class Meta:
        model = PipelineStepRun
        fields = (
            "id",
            "pipeline_run",
            "step_index",
            "step_type",
            "name",
            "status",
            "started_at",
            "finished_at",
            "input_ref",
            "output_ref",
            "logs_ref",
            "error_detail",
            "created_at",
            "updated_at",
        )


