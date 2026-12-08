"""Custom user model and manager for the accounts application."""

from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.contrib.auth.models import PermissionsMixin
from django.core.validators import RegexValidator
from django.db import models
from django.utils.translation import gettext_lazy as _

phone_validator = RegexValidator(
    r"^\+?\d[\d\s\-()]{9,19}$",
    _("Введите корректный номер телефона."),
)


class UserManager(BaseUserManager):
    """Manager implementing email-based authentication."""

    use_in_migrations = True

    def _create_user(self, email, password, **extra_fields):
        if not email:
            raise ValueError(_("Поле email обязательно для заполнения."))
        email = self.normalize_email(email).lower()
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", False)
        extra_fields.setdefault("is_superuser", False)
        return self._create_user(email, password, **extra_fields)

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        if extra_fields.get("is_staff") is not True:
            raise ValueError(_("Суперпользователь должен иметь is_staff=True."))
        if extra_fields.get("is_superuser") is not True:
            raise ValueError(_("Суперпользователь должен иметь is_superuser=True."))
        return self._create_user(email, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    """Registered participant of the TeamFinder platform."""

    email = models.EmailField(
        _("email"),
        unique=True,
        db_index=True,
    )
    first_name = models.CharField(_("Имя"), max_length=100)
    last_name = models.CharField(_("Фамилия"), max_length=100)
    middle_name = models.CharField(
        _("Отчество"),
        max_length=100,
        blank=True,
    )
    phone = models.CharField(
        _("Телефон"),
        max_length=20,
        blank=True,
        validators=[phone_validator],
    )
    github_username = models.CharField(
        _("GitHub"),
        max_length=64,
        blank=True,
    )
    avatar = models.ImageField(
        _("Аватар"),
        upload_to="avatars/",
        blank=True,
        null=True,
    )
    bio = models.TextField(_("О себе"), blank=True)
    favorites = models.ManyToManyField(
        "projects.Project",
        related_name="favorited_by",
        blank=True,
        verbose_name=_("Избранные проекты"),
    )
    is_active = models.BooleanField(
        _("активен"),
        default=True,
        help_text=_("Определяет, может ли пользователь входить в систему."),
    )
    is_staff = models.BooleanField(
        _("персонал"),
        default=False,
        help_text=_("Определяет доступ к панели администратора."),
    )
    date_joined = models.DateTimeField(_("дата регистрации"), auto_now_add=True)

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["first_name", "last_name"]

    class Meta:
        verbose_name = _("пользователь")
        verbose_name_plural = _("пользователи")
        ordering = ["-date_joined"]

    def __str__(self):
        return f"{self.last_name} {self.first_name} ({self.email})"

    def get_full_name(self):
        return " ".join(
            part for part in (self.last_name, self.first_name, self.middle_name) if part
        )
