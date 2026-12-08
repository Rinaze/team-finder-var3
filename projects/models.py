"""Models for the projects application (variant 3: project skills)."""

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _


class Skill(models.Model):
    """A technology or competency tag attached to a project."""

    name = models.CharField(_("Название навыка"), max_length=64, unique=True)

    class Meta:
        verbose_name = _("навык")
        verbose_name_plural = _("навыки")
        ordering = ["name"]

    def __str__(self):
        return self.name


class Project(models.Model):
    """A pet project published on the TeamFinder platform."""

    STATUS_OPEN = "open"
    STATUS_CLOSED = "closed"
    STATUS_CHOICES = [
        (STATUS_OPEN, _("Открыт набор")),
        (STATUS_CLOSED, _("Проект завершён")),
    ]

    title = models.CharField(_("Название проекта"), max_length=200)
    description = models.TextField(_("Описание проекта"), blank=True)
    github_url = models.URLField(_("Ссылка на GitHub репозиторий"), blank=True)
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="projects",
        verbose_name=_("Автор"),
    )
    status = models.CharField(
        _("Статус"),
        max_length=10,
        choices=STATUS_CHOICES,
        default=STATUS_OPEN,
    )
    skills = models.ManyToManyField(
        Skill,
        related_name="projects",
        blank=True,
        verbose_name=_("Необходимые навыки"),
    )
    members = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        related_name="joined_projects",
        blank=True,
        verbose_name=_("Участники"),
    )
    created_at = models.DateTimeField(_("Дата публикации"), auto_now_add=True)
    updated_at = models.DateTimeField(_("Дата обновления"), auto_now=True)

    class Meta:
        verbose_name = _("проект")
        verbose_name_plural = _("проекты")
        ordering = ["-created_at"]

    def __str__(self):
        return self.title
