"""Кабинет учителя: задания, проверка работ, методички, пользователи."""
from datetime import timedelta

from django.contrib import messages
from django.contrib.auth.models import User
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import AssignmentForm, MaterialForm, ReviewForm
from .models import Assignment, Material, QuizAttempt, Submission
from .roles import TEACHERS_GROUP, is_teacher, make_teacher, remove_teacher, superuser_required, teacher_required


@teacher_required
def dashboard(request):
    return render(request, "teacher/dashboard.html", {
        "new_count": Submission.objects.filter(status=Submission.Status.NEW).count(),
        "assignments_count": Assignment.objects.count(),
        "students_count": User.objects.filter(is_superuser=False).exclude(groups__name=TEACHERS_GROUP).count(),
        "materials_count": Material.objects.count(),
        "latest": Submission.objects.select_related("student", "assignment")[:6],
        "attempts": QuizAttempt.objects.select_related("student", "quiz")[:6],
        "section": "dashboard",
    })


# ---------- Задания ----------

@teacher_required
def assignments(request):
    items = Assignment.objects.annotate(
        total=Count("submissions"),
        unchecked=Count("submissions", filter=Q(submissions__status=Submission.Status.NEW)),
    ).order_by("-created_at")
    return render(request, "teacher/assignments.html", {"assignments": items, "section": "assignments"})


@teacher_required
def assignment_edit(request, pk=None):
    assignment = get_object_or_404(Assignment, pk=pk) if pk else None
    form = AssignmentForm(request.POST or None, request.FILES or None, instance=assignment)
    if not assignment and request.method == "GET":
        form.initial["deadline"] = timezone.localdate() + timedelta(days=7)
    if request.method == "POST" and form.is_valid():
        obj = form.save(commit=False)
        if not obj.created_by:
            obj.created_by = request.user
        obj.save()
        messages.success(request, "Задание сохранено")
        return redirect("teacher_assignments")
    return render(request, "teacher/form.html", {
        "form": form,
        "title": "Редактировать задание" if assignment else "Новое задание",
        "back_url": "teacher_assignments",
        "section": "assignments",
    })


@teacher_required
@require_POST
def assignment_delete(request, pk):
    get_object_or_404(Assignment, pk=pk).delete()
    messages.success(request, "Задание удалено")
    return redirect("teacher_assignments")


# ---------- Сданные работы ----------

@teacher_required
def submissions(request):
    status = request.GET.get("status", Submission.Status.NEW)
    items = Submission.objects.select_related("student", "assignment")
    if status in Submission.Status.values:
        items = items.filter(status=status)
    return render(request, "teacher/submissions.html", {
        "submissions": items,
        "status": status,
        "statuses": Submission.Status.choices,
        "section": "submissions",
    })


@teacher_required
def submission_review(request, pk):
    submission = get_object_or_404(Submission.objects.select_related("student", "assignment"), pk=pk)
    form = ReviewForm(request.POST or None, instance=submission)
    if request.method == "GET" and submission.status == Submission.Status.NEW:
        form.initial["status"] = Submission.Status.CHECKED
    if request.method == "POST" and form.is_valid():
        obj = form.save(commit=False)
        obj.checked_by = request.user
        obj.save()
        messages.success(request, f"Работа ученика {submission.student.first_name or submission.student.username} сохранена")
        return redirect("teacher_submissions")
    return render(request, "teacher/review.html", {"submission": submission, "form": form, "section": "submissions"})


# ---------- Методички ----------

@teacher_required
def materials(request):
    form = MaterialForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        material = form.save(commit=False)
        material.uploaded_by = request.user
        material.save()
        messages.success(request, "Материал загружен")
        return redirect("teacher_materials")
    return render(request, "teacher/materials.html", {
        "form": form,
        "materials": Material.objects.all(),
        "section": "materials",
    })


@teacher_required
@require_POST
def material_delete(request, pk):
    material = get_object_or_404(Material, pk=pk)
    material.file.delete(save=False)
    material.delete()
    messages.success(request, "Материал удалён")
    return redirect("teacher_materials")


# ---------- Пользователи и роли ----------

@teacher_required
def users(request):
    query = request.GET.get("q", "").strip()
    items = User.objects.prefetch_related("groups").order_by("-is_superuser", "first_name", "username")
    if query:
        items = items.filter(Q(username__icontains=query) | Q(first_name__icontains=query) | Q(last_name__icontains=query))
    for user in items:
        user.teacher = is_teacher(user)
    return render(request, "teacher/users.html", {"users": items, "q": query, "section": "users"})


@superuser_required
@require_POST
def user_role(request, pk):
    """Назначить или снять учителя. Может только главный админ."""
    user = get_object_or_404(User, pk=pk)
    if user.is_superuser:
        messages.error(request, "Главного админа изменить нельзя")
    elif is_teacher(user):
        remove_teacher(user)
        messages.success(request, f"{user.get_full_name() or user.username} больше не учитель")
    else:
        make_teacher(user)
        messages.success(request, f"{user.get_full_name() or user.username} теперь учитель")
    return redirect("teacher_users")
