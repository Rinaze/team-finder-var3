"""Views for registration, login, logout, profile, participants list and password pages."""

from django.contrib import messages
from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth.views import PasswordChangeView
from django.core.paginator import Paginator
from django.shortcuts import redirect, render
from django.urls import reverse_lazy
from django.views import View
from django.views.generic import DetailView

from .forms import LoginForm, ProfileEditForm, RegistrationForm
from .models import User

USERS_PER_PAGE = 12


class ParticipantListView(View):
    """Page displaying all registered users (12 per page, newest first)."""

    def get(self, request):
        users = User.objects.filter(is_active=True).order_by("-date_joined")
        paginator = Paginator(users, USERS_PER_PAGE)
        page_obj = paginator.get_page(request.GET.get("page"))
        return render(
            request,
            "accounts/participants.html",
            {"page_obj": page_obj},
        )


class ProfileDetailView(DetailView):
    """Public profile of a participant."""

    model = User
    slug_field = "pk"
    slug_url_kwarg = "pk"
    template_name = "accounts/profile.html"
    context_object_name = "profile_user"

    def get_queryset(self):
        return User.objects.prefetch_related("projects", "joined_projects")


class UserPasswordChangeView(PasswordChangeView):
    """Password change page for authenticated users."""

    form_class = PasswordChangeForm
    template_name = "accounts/password_change.html"
    success_url = reverse_lazy("projects:project-list")

    def form_valid(self, form):
        update_session_auth_hash(self.request, form.user)
        messages.success(self.request, "Пароль успешно изменён.")
        return super().form_valid(form)


def register_view(request):
    """Account creation page; redirects to login after registration."""
    if request.method == "POST":
        form = RegistrationForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(
                request, "Регистрация прошла успешно. Войдите в свой аккаунт."
            )
            return redirect("accounts:login")
    else:
        form = RegistrationForm()
    return render(request, "accounts/register.html", {"form": form})


def login_view(request):
    """Sign-in page based on email and password."""
    form = LoginForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = User.objects.filter(
            email__iexact=form.cleaned_data["email"], is_active=True
        ).first()
        if user is not None and user.check_password(form.cleaned_data["password"]):
            login(request, user)
            messages.success(request, "Вы вошли в систему.")
            next_url = request.GET.get("next") or reverse_lazy("projects:project-list")
            return redirect(next_url)
        form.add_error(None, "Неверный email или пароль.")
    return render(request, "accounts/login.html", {"form": form})


@login_required
def logout_view(request):
    """Sign out and redirect to the project list."""
    logout(request)
    return redirect("projects:project-list")


@login_required
def profile_edit_view(request):
    """Editing personal data and avatar."""
    if request.method == "POST":
        form = ProfileEditForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Профиль обновлён.")
            return redirect("accounts:profile", pk=request.user.pk)
    else:
        form = ProfileEditForm(instance=request.user)
    return render(request, "accounts/edit_profile.html", {"form": form})


@login_required
def delete_account_view(request):
    """Deletion of one's own account."""
    if request.method == "POST":
        user = request.user
        logout(request)
        user.delete()
        messages.success(request, "Аккаунт удалён.")
        return redirect("projects:project-list")
    return render(request, "accounts/delete_account.html")
