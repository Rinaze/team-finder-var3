"""Forms for creating and editing projects."""

from django import forms
from django.utils.translation import gettext_lazy as _

from .models import Project


class ProjectForm(forms.ModelForm):
    """Creation and editing form for a project."""

    class Meta:
        model = Project
        fields = ("title", "description", "github_url", "status")
        widgets = {
            "description": forms.Textarea(
                attrs={"rows": 5, "placeholder": "Опишите ваш проект..."}
            ),
            "github_url": forms.URLInput(
                attrs={"placeholder": "https://github.com/username/repository"}
            ),
            "status": forms.Select(
                choices=[
                    (Project.STATUS_OPEN, _("Открытый")),
                    (Project.STATUS_CLOSED, _("Закрытый")),
                ]
            ),
        }
        labels = {
            "title": _("Название проекта"),
            "description": _("Описание проекта"),
            "github_url": _("Ссылка на GitHub репозиторий"),
            "status": _("Статус"),
        }
