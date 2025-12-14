from django.contrib import admin

from apps.projects.models import Project, ProjectMembership


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ("key", "name", "created_at", "updated_at")
    search_fields = ("key", "name")
    ordering = ("key",)


@admin.register(ProjectMembership)
class ProjectMembershipAdmin(admin.ModelAdmin):
    list_display = ("project", "user", "role", "active", "created_at")
    list_filter = ("role", "active")
    search_fields = ("project__key", "user__username", "user__email")
    autocomplete_fields = ("project", "user")


