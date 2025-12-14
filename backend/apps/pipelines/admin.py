from django.contrib import admin

from apps.pipelines.models import Pipeline, PipelineVersion


@admin.register(Pipeline)
class PipelineAdmin(admin.ModelAdmin):
    list_display = ("name", "project", "is_active", "created_at")
    list_filter = ("is_active", "project")
    search_fields = ("name", "project__key")
    autocomplete_fields = ("project",)


@admin.register(PipelineVersion)
class PipelineVersionAdmin(admin.ModelAdmin):
    list_display = ("pipeline", "version_tag", "created_at")
    search_fields = ("pipeline__name", "pipeline__project__key", "version_tag")
    autocomplete_fields = ("pipeline",)


