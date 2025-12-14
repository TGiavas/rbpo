from rest_framework import serializers

from apps.pipelines.models import Pipeline, PipelineVersion


class PipelineSerializer(serializers.ModelSerializer):
    class Meta:
        model = Pipeline
        fields = ("id", "project", "name", "description", "is_active", "created_at")
        read_only_fields = ("id", "project", "created_at")


class PipelineCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Pipeline
        fields = ("name", "description", "is_active")


ALLOWED_STEP_TYPES = {"INGEST", "VALIDATE", "INFER", "POSTPROCESS", "REPORT", "CUSTOM"}


class PipelineVersionSerializer(serializers.ModelSerializer):
    class Meta:
        model = PipelineVersion
        fields = ("id", "pipeline", "version_tag", "config_json", "created_at")
        read_only_fields = ("id", "pipeline", "created_at")


class PipelineVersionCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = PipelineVersion
        fields = ("version_tag", "config_json")

    def validate_config_json(self, value):
        if not isinstance(value, dict):
            raise serializers.ValidationError("config_json must be an object.")

        steps = value.get("steps")
        if not isinstance(steps, list) or not steps:
            raise serializers.ValidationError("config_json.steps must be a non-empty list.")

        for i, step in enumerate(steps):
            if not isinstance(step, dict):
                raise serializers.ValidationError(f"steps[{i}] must be an object.")
            step_type = step.get("type")
            if step_type not in ALLOWED_STEP_TYPES:
                raise serializers.ValidationError(
                    f"steps[{i}].type must be one of {sorted(ALLOWED_STEP_TYPES)}."
                )
            if "name" in step and step["name"] is not None and not isinstance(step["name"], str):
                raise serializers.ValidationError(f"steps[{i}].name must be a string.")
            if "params" in step and step["params"] is not None and not isinstance(step["params"], dict):
                raise serializers.ValidationError(f"steps[{i}].params must be an object.")

        return value


