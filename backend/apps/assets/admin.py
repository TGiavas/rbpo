from django.contrib import admin

from apps.assets.models import Dataset, DatasetVersion, Model, ModelVersion


@admin.register(Dataset)
class DatasetAdmin(admin.ModelAdmin):
    list_display = ("name", "project", "created_by", "created_at")
    list_filter = ("project",)
    search_fields = ("name", "project__key")
    autocomplete_fields = ("project", "created_by")


@admin.register(DatasetVersion)
class DatasetVersionAdmin(admin.ModelAdmin):
    list_display = ("dataset", "version_tag", "validation_status", "created_at")
    list_filter = ("validation_status",)
    search_fields = ("dataset__name", "dataset__project__key", "version_tag", "content_hash")
    autocomplete_fields = ("dataset",)


@admin.register(Model)
class ModelAdmin(admin.ModelAdmin):
    list_display = ("name", "project", "kind", "owner", "created_at")
    list_filter = ("kind", "project")
    search_fields = ("name", "project__key", "owner")
    autocomplete_fields = ("project",)


@admin.register(ModelVersion)
class ModelVersionAdmin(admin.ModelAdmin):
    list_display = ("model", "version_tag", "status", "created_at")
    list_filter = ("status",)
    search_fields = ("model__name", "model__project__key", "version_tag")
    autocomplete_fields = ("model",)


