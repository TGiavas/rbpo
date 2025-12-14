from rest_framework import serializers

from apps.assets.models import (
    Dataset,
    DatasetSourceType,
    DatasetVersion,
    Model,
    ModelKind,
    ModelVersion,
    ModelVersionStatus,
)


class DatasetSerializer(serializers.ModelSerializer):
    class Meta:
        model = Dataset
        fields = ("id", "project", "name", "description", "created_by", "created_at")
        read_only_fields = ("id", "project", "created_by", "created_at")


class DatasetCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Dataset
        fields = ("name", "description")


class DatasetVersionSerializer(serializers.ModelSerializer):
    class Meta:
        model = DatasetVersion
        fields = (
            "id",
            "dataset",
            "version_tag",
            "content_hash",
            "source_type",
            "source_ref",
            "schema_json",
            "validation_status",
            "validation_report",
            "created_at",
        )
        read_only_fields = ("id", "dataset", "validation_status", "validation_report", "created_at")


class DatasetVersionCreateSerializer(serializers.ModelSerializer):
    source_type = serializers.ChoiceField(choices=DatasetSourceType.choices)

    class Meta:
        model = DatasetVersion
        fields = ("version_tag", "content_hash", "source_type", "source_ref", "schema_json")


class ModelSerializer(serializers.ModelSerializer):
    class Meta:
        model = Model
        fields = ("id", "project", "name", "kind", "owner", "description", "created_at")
        read_only_fields = ("id", "project", "created_at")


class ModelCreateSerializer(serializers.ModelSerializer):
    kind = serializers.ChoiceField(choices=ModelKind.choices)

    class Meta:
        model = Model
        fields = ("name", "kind", "owner", "description")


class ModelVersionSerializer(serializers.ModelSerializer):
    class Meta:
        model = ModelVersion
        fields = (
            "id",
            "model",
            "version_tag",
            "artifact_ref",
            "input_schema_json",
            "output_schema_json",
            "status",
            "created_at",
        )
        read_only_fields = ("id", "model", "created_at")


class ModelVersionCreateSerializer(serializers.ModelSerializer):
    status = serializers.ChoiceField(choices=ModelVersionStatus.choices, required=False)

    class Meta:
        model = ModelVersion
        fields = ("version_tag", "artifact_ref", "input_schema_json", "output_schema_json", "status")


