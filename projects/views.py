"""Views for the projects application (variant 3: skills and filtering)."""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.paginator import Paginator
from django.db.models import Count
from django.http import HttpResponseForbidden, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.views import View
from django.views.decorators.http import require_http_methods, require_POST

from .forms import ProjectForm
from .models import Project, Skill

PROJECTS_PER_PAGE = 12


class ProjectListView(View):
    """Project feed with skill filtering and pagination."""

    def get(self, request):
        projects = (
            Project.objects.select_related("author")
            .prefetch_related("skills", "members")
            .annotate(members_count=Count("members", distinct=True))
            .order_by("-created_at")
        )
        active_skill = request.GET.get("skill", "").strip()
        if active_skill:
            projects = projects.filter(skills__name__iexact=active_skill).distinct()

        paginator = Paginator(projects, PROJECTS_PER_PAGE)
        page_obj = paginator.get_page(request.GET.get("page"))

        all_skills = (
            Skill.objects.annotate(usage=Count("projects"))
            .filter(usage__gt=0)
            .order_by("name")
        )
        favorite_ids = set()
        if request.user.is_authenticated:
            favorite_ids = set(
                request.user.favorites.values_list("id", flat=True)
            )
        return render(
            request,
            "projects/project_list.html",
            {
                "page_obj": page_obj,
                "all_skills": all_skills,
                "active_skill": active_skill,
                "favorite_ids": favorite_ids,
            },
        )




class FavoriteProjectsView(LoginRequiredMixin, View):
    """Page displaying projects added to favorites by the current user."""

    login_url = reverse_lazy("accounts:login")

    def get(self, request):
        projects = (
            request.user.favorites.select_related("author")
            .prefetch_related("skills", "members")
            .annotate(members_count=Count("members", distinct=True))
            .order_by("-created_at")
        )
        paginator = Paginator(projects, PROJECTS_PER_PAGE)
        page_obj = paginator.get_page(request.GET.get("page"))
        favorite_ids = set(projects.values_list("id", flat=True))
        return render(
            request,
            "projects/favorites.html",
            {
                "page_obj": page_obj,
                "favorite_ids": favorite_ids,
            },
        )


class ProjectDetailView(View):
    """Detailed project page."""

    def get(self, request, pk):
        project = get_object_or_404(
            Project.objects.select_related("author").prefetch_related(
                "skills", "members"
            ),
            pk=pk,
        )
        is_owner = request.user.is_authenticated and (
            project.author_id == request.user.id or request.user.is_staff
        )
        is_favorite = (
            request.user.is_authenticated
            and request.user.favorites.filter(pk=project.pk).exists()
        )
        return render(
            request,
            "projects/project_detail.html",
            {
                "project": project,
                "is_owner": is_owner,
                "is_favorite": is_favorite,
            },
        )


class ProjectCreateView(LoginRequiredMixin, View):
    """Publishing a new project."""

    login_url = reverse_lazy("accounts:login")

    def get(self, request):
        form = ProjectForm()
        return render(request, "projects/project_form.html", {"form": form})

    def post(self, request):
        form = ProjectForm(request.POST)
        raw_skills = [
            s.strip()
            for s in request.POST.getlist("skills_list")
            if s.strip()
        ]
        if form.is_valid():
            project = form.save(commit=False)
            project.author = request.user
            project.save()
            project.members.add(request.user)
            for s_name in raw_skills:
                skill_obj = Skill.objects.filter(name__iexact=s_name).first()
                if skill_obj is None:
                    skill_obj = Skill.objects.create(name=s_name)
                project.skills.add(skill_obj)
            messages.success(request, "Проект опубликован.")
            return redirect("projects:detail", pk=project.pk)
        return render(
            request,
            "projects/project_form.html",
            {"form": form, "draft_skills": raw_skills},
        )


class ProjectUpdateView(LoginRequiredMixin, View):
    """Editing an existing project (owner or staff only)."""

    login_url = reverse_lazy("accounts:login")

    def get_object(self, pk):
        return get_object_or_404(
            Project.objects.prefetch_related("skills"), pk=pk
        )

    def _can_edit(self, user, project):
        return project.author_id == user.id or user.is_staff

    def get(self, request, pk, *args, **kwargs):
        project = self.get_object(pk)
        if not self._can_edit(request.user, project):
            return HttpResponseForbidden("Редактировать может только автор проекта.")
        form = ProjectForm(instance=project)
        return render(
            request,
            "projects/project_form.html",
            {"form": form, "project": project},
        )

    def post(self, request, pk, *args, **kwargs):
        project = self.get_object(pk)
        if not self._can_edit(request.user, project):
            return HttpResponseForbidden("Редактировать может только автор проекта.")
        form = ProjectForm(request.POST, instance=project)
        if form.is_valid():
            form.save()
            messages.success(request, "Изменения сохранены.")
            return redirect("projects:detail", pk=project.pk)
        return render(
            request,
            "projects/project_form.html",
            {"form": form, "project": project},
        )


@login_required
@require_POST
def complete_project_view(request, pk):
    """Marking an open project as closed (owner or staff only)."""
    project = get_object_or_404(Project, pk=pk)
    if project.author_id != request.user.id and not request.user.is_staff:
        return HttpResponseForbidden("Завершить проект может только его автор.")
    project.status = Project.STATUS_CLOSED
    project.save(update_fields=["status", "updated_at"])
    messages.success(request, "Проект помечен как завершённый.")
    return redirect("projects:detail", pk=pk)




@login_required
@require_POST
def reopen_project_view(request, pk):
    """Reopening a closed project (owner or staff only)."""
    project = get_object_or_404(Project, pk=pk)
    if project.author_id != request.user.id and not request.user.is_staff:
        return HttpResponseForbidden("Открыть проект может только его автор.")
    project.status = Project.STATUS_OPEN
    project.save(update_fields=["status", "updated_at"])
    messages.success(request, "Проект снова открыт для набора команды.")
    return redirect("projects:detail", pk=pk)


@login_required
@require_POST
def join_project_view(request, pk):
    """Joining a project (adds the user to members)."""
    project = get_object_or_404(Project, pk=pk)
    if project.author_id == request.user.id:
        return HttpResponseForbidden("Автор не может присоединиться к своему проекту.")
    if project.status != Project.STATUS_OPEN:
        return HttpResponseForbidden("Набор в проект уже закрыт.")
    if project.members.filter(pk=request.user.id).exists():
        messages.info(request, "Вы уже участвуете в этом проекте.")
    else:
        project.members.add(request.user)
        messages.success(request, "Вы присоединились к проекту.")
    return redirect("projects:detail", pk=pk)


@login_required
@require_POST
def leave_project_view(request, pk):
    """Leaving a project the user has joined."""
    project = get_object_or_404(Project, pk=pk)
    if project.author_id == request.user.id:
        return HttpResponseForbidden("Автор не может покинуть собственный проект.")
    project.members.remove(request.user)
    messages.success(request, "Вы покинули проект.")
    return redirect("projects:detail", pk=pk)


@require_POST
def toggle_favorite_view(request, pk):
    """Add or remove a project from the user's favorites."""
    is_ajax = request.headers.get("X-Requested-With") == "XMLHttpRequest"
    if not request.user.is_authenticated:
        if is_ajax:
            return JsonResponse(
                {
                    "error": "Войдите или зарегистрируйтесь, чтобы добавить проект в избранное.",
                    "login_url": reverse("accounts:login"),
                },
                status=401,
            )
        messages.info(
            request, "Войдите или зарегистрируйтесь, чтобы добавить проект в избранное."
        )
        return redirect("accounts:login")

    project = get_object_or_404(Project, pk=pk)
    if request.user.favorites.filter(pk=project.pk).exists():
        request.user.favorites.remove(project)
        is_favorite = False
    else:
        request.user.favorites.add(project)
        is_favorite = True

    if is_ajax:
        return JsonResponse({"status": "ok", "is_favorite": is_favorite})

    next_url = request.POST.get("next") or request.META.get("HTTP_REFERER")
    if next_url:
        return redirect(next_url)
    return redirect("projects:detail", pk=pk)


# --- JSON API for the skills block (variant 3) ------------------------------


@login_required
@require_http_methods(["GET", "POST"])
def skills_autocomplete_view(request):
    """Search existing skills for the autocomplete field."""
    query = (request.GET.get("term") or request.POST.get("term") or "").strip()
    skills = Skill.objects.filter(name__icontains=query).order_by("name")[:10]
    return JsonResponse({"skills": [{"id": s.pk, "name": s.name} for s in skills]})


@login_required
@require_POST
def skill_add_view(request):
    """Attach a skill to a project (owner or staff only)."""
    project = get_object_or_404(Project, pk=request.POST.get("project_id"))
    if project.author_id != request.user.id and not request.user.is_staff:
        return JsonResponse(
            {"error": "Только автор может управлять навыками проекта."}, status=403
        )

    name = request.POST.get("name", "").strip()
    skill_id = request.POST.get("skill_id")
    if skill_id:
        skill = get_object_or_404(Skill, pk=skill_id)
    elif name:
        skill = Skill.objects.filter(name__iexact=name).first()
        if skill is None:
            skill = Skill.objects.create(name=name)
    else:
        return JsonResponse({"error": "Укажите навык."}, status=400)

    project.skills.add(skill)
    return JsonResponse({"id": skill.pk, "name": skill.name, "status": "ok"})


@login_required
@require_POST
def skill_remove_view(request):
    """Detach a skill from a project (owner or staff only)."""
    project = get_object_or_404(Project, pk=request.POST.get("project_id"))
    if project.author_id != request.user.id and not request.user.is_staff:
        return JsonResponse(
            {"error": "Только автор может управлять навыками проекта."}, status=403
        )
    skill = get_object_or_404(Skill, pk=request.POST.get("skill_id"))
    project.skills.remove(skill)
    return JsonResponse({"status": "ok"})
