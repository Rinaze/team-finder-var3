"""Admin registration for the projects application."""

from django.contrib import admin

from .models import Project, Skill


class SkillInline(admin.TabularInline):
    model = Project.skills.through
    extra = 0


@admin.register(Skill)
class SkillAdmin(admin.ModelAdmin):
    list_display = ("id", "name")
    search_fields = ("name",)


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ("id", "title", "author", "status", "created_at")
    list_filter = ("status", "skills")
    search_fields = ("title", "description", "author__email")
    filter_horizontal = ("skills", "members")
