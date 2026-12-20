"""Публичные страницы сайта и страницы ученика."""
import json
import mimetypes

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import redirect_to_login
from django.core.cache import cache
from django.core.exceptions import PermissionDenied
from django.db.models import Count, Q
from django.http import FileResponse, Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import JoinGroupForm, RegisterForm, SubmissionForm
from .models import Assignment, AssignmentFile, Book, Grade, Material, Quiz, QuizAttempt, Submission, Subject
from .roles import is_teacher


def selected_grade(request):
    """Класс из адреса (?klass=2). Если его нет или он неправильный — None, то есть «все»."""
    value = request.GET.get("klass", "")
    return int(value) if value in {str(g) for g in Grade.values} else None


def home(request):
    today = timezone.localdate()
    context = {
        "upcoming": add_my_status(request, Assignment.objects.visible_to(request.user).filter(deadline__gte=today)[:3]),
        "books": Book.objects.all()[:4],
        "quizzes": Quiz.objects.filter(is_published=True).annotate(n=Count("questions"))[:3],
        "stats": {
            "assignments": Assignment.objects.visible_to(request.user).count(),
            "quizzes": Quiz.objects.filter(is_published=True).count(),
            "books": Book.objects.count(),
            "materials": Material.objects.count(),
        },
        "subjects": [label for _, label in Subject.choices if label != "Другое"],
        "grades": Grade.choices,
    }
    return render(request, "school/home.html", context)


def add_my_status(request, assignments):
    """Отмечает на карточках заданий, что уже сдано учеником."""
    my_status = {}
    if request.user.is_authenticated:
        my_status = dict(
            Submission.objects.filter(student=request.user).values_list("assignment_id", "status")
        )
    for item in assignments:
        item.my_status = my_status.get(item.pk)
    return assignments


def add_best_result(request, quizzes):
    """Отмечает на карточках тестов лучший результат ученика."""
    best = {}
    if request.user.is_authenticated:
        for attempt in QuizAttempt.objects.filter(student=request.user):
            best[attempt.quiz_id] = max(attempt.percent, best.get(attempt.quiz_id, 0))
    for quiz in quizzes:
        quiz.best = best.get(quiz.pk)
    return quizzes


def grade_page(request, grade):
    """Страница одного раздела: всё для дошкольников или для выбранного класса."""
    if grade not in Grade.values:
        raise Http404
    assignments = Assignment.objects.visible_to(request.user).for_grade(grade).filter(deadline__gte=timezone.localdate())
    quizzes = Quiz.objects.for_grade(grade).filter(is_published=True).annotate(n=Count("questions"))
    return render(request, "school/grade.html", {
        "grade": grade,
        "grade_label": Grade(grade).label,
        "grades": Grade.choices,
        "assignments": add_my_status(request, assignments),
        "quizzes": add_best_result(request, quizzes),
        "books": Book.objects.for_grade(grade),
        "materials": Material.objects.for_grade(grade),
    })


def assignment_list(request):
    grade = selected_grade(request)
    subject = request.GET.get("subject", "")
    items = Assignment.objects.visible_to(request.user)
    if grade is not None:
        items = items.for_grade(grade)
    if subject in Subject.values:
        items = items.filter(subject=subject)

    return render(request, "school/assignment_list.html", {
        "assignments": add_my_status(request, items),
        "grade": grade,
        "grades": Grade.choices,
        "subject": subject,
        "subjects": Subject.choices,
    })


def assignment_detail(request, pk):
    assignment = Assignment.objects.visible_to(request.user).filter(pk=pk).first()
    if assignment is None:
        # гостю предлагаем войти: возможно, это задание его группы
        if not request.user.is_authenticated and Assignment.objects.filter(pk=pk, is_published=True).exists():
            return redirect_to_login(request.path)
        raise Http404
    submission = None
    form = None

    if request.user.is_authenticated:
        submission = Submission.objects.filter(assignment=assignment, student=request.user).first()
        can_edit = submission is None or submission.status == Submission.Status.RETURNED

        if request.method == "POST":
            if not can_edit:
                messages.info(request, "Работа уже на проверке или проверена.")
                return redirect(assignment)
            form = SubmissionForm(request.POST, request.FILES, instance=submission)
            if form.is_valid():
                sub = form.save(commit=False)
                sub.assignment = assignment
                sub.student = request.user
                sub.status = Submission.Status.NEW
                sub.save()
                messages.success(request, "Работа отправлена учителю! 🎉")
                return redirect(assignment)
        elif can_edit:
            form = SubmissionForm(instance=submission)

    return render(request, "school/assignment_detail.html", {
        "assignment": assignment,
        "submission": submission,
        "form": form,
    })


def material_list(request):
    kind = request.GET.get("kind", "")
    grade = selected_grade(request)
    items = Material.objects.all()
    if grade is not None:
        items = items.for_grade(grade)
    if kind in Material.Kind.values:
        items = items.filter(kind=kind)
    return render(request, "school/material_list.html", {
        "materials": items,
        "kind": kind,
        "kinds": Material.Kind.choices,
        "grade": grade,
        "grades": Grade.choices,
    })


def book_list(request):
    grade = selected_grade(request)
    books = Book.objects.all() if grade is None else Book.objects.for_grade(grade)
    return render(request, "school/book_list.html", {"books": books, "grade": grade, "grades": Grade.choices})


def quiz_list(request):
    grade = selected_grade(request)
    quizzes = Quiz.objects.filter(is_published=True).annotate(n=Count("questions"))
    if grade is not None:
        quizzes = quizzes.for_grade(grade)
    return render(request, "school/quiz_list.html", {
        "quizzes": add_best_result(request, quizzes),
        "grade": grade,
        "grades": Grade.choices,
    })


def quiz_detail(request, pk):
    quiz = get_object_or_404(Quiz, pk=pk, is_published=True)
    questions = [
        {
            "id": q.pk,
            "text": q.text,
            "choices": [{"id": c.pk, "text": c.text, "correct": c.is_correct} for c in q.choices.all()],
        }
        for q in quiz.questions.prefetch_related("choices")
    ]
    return render(request, "school/quiz_detail.html", {"quiz": quiz, "questions": questions})


@require_POST
def quiz_submit(request, pk):
    """Сохраняет результат. Баллы пересчитываются на сервере — подделать их из браузера нельзя."""
    quiz = get_object_or_404(Quiz, pk=pk, is_published=True)
    if not request.user.is_authenticated:
        return JsonResponse({"saved": False, "reason": "login"})
    try:
        answers = json.loads(request.body).get("answers", {})
    except (ValueError, AttributeError):
        return JsonResponse({"saved": False}, status=400)

    questions = quiz.questions.prefetch_related("choices")
    score = 0
    for question in questions:
        chosen = str(answers.get(str(question.pk), ""))
        if any(str(c.pk) == chosen and c.is_correct for c in question.choices.all()):
            score += 1
    QuizAttempt.objects.create(quiz=quiz, student=request.user, score=score, total=len(questions))
    return JsonResponse({"saved": True, "score": score, "total": len(questions)})


def games(request):
    return render(request, "school/games.html")


def register(request):
    if request.user.is_authenticated:
        return redirect("home")
    form = RegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, f"Добро пожаловать, {user.first_name}!")
        return redirect("home")
    return render(request, "registration/register.html", {"form": form})


@login_required
def diary(request):
    """«Дневник» ученика: сданные работы и результаты тестов."""
    return render(request, "school/diary.html", {
        "submissions": Submission.objects.filter(student=request.user).select_related("assignment"),
        "attempts": QuizAttempt.objects.filter(student=request.user).select_related("quiz")[:20],
    })


# ---------- Группы ----------

JOIN_LIMIT = 10          # столько неверных кодов можно ввести…
JOIN_PERIOD = 10 * 60    # …за 10 минут: защита от подбора


@login_required
def my_groups(request):
    """«Мои группы»: список групп ученика и вход в новую по коду."""
    key = f"join-fails-{request.user.pk}"
    form = JoinGroupForm(request.POST or None)
    if request.method == "POST":
        if is_teacher(request.user):
            messages.error(request, "По коду входят ученики. Группы учителя — в кабинете.")
            return redirect("teacher_groups")
        if cache.get(key, 0) >= JOIN_LIMIT:
            messages.error(request, "Слишком много попыток. Подожди 10 минут и попробуй снова.")
            return redirect("my_groups")
        if form.is_valid():
            form.group.students.add(request.user)      # повторный вход ничего не дублирует
            messages.success(request, f"Ты в группе «{form.group.name}»! 🎉")
            return redirect("group_detail", pk=form.group.pk)
        cache.add(key, 0, JOIN_PERIOD)
        cache.incr(key)
    groups = request.user.study_groups.select_related("created_by").annotate(
        active=Count("assignments", filter=Q(assignments__is_published=True, assignments__deadline__gte=timezone.localdate())),
    )
    return render(request, "school/my_groups.html", {"form": form, "groups": groups})


@login_required
def group_detail(request, pk):
    """Страница группы для ученика: её домашние задания."""
    group = get_object_or_404(request.user.study_groups, pk=pk)
    items = add_my_status(request, Assignment.objects.visible_to(request.user).filter(group=group))
    return render(request, "school/group_detail.html", {
        "group": group,
        "current": [a for a in items if not a.is_overdue],
        "past": [a for a in reversed(items) if a.is_overdue],
    })


# ---------- Скачивание файлов с проверкой прав ----------

def _send_file(field, as_attachment=True):
    if not field:
        raise Http404
    try:
        handle = field.open("rb")
    except FileNotFoundError:
        raise Http404
    filename = field.name.rsplit("/", 1)[-1]
    content_type = mimetypes.guess_type(filename)[0] or "application/octet-stream"
    return FileResponse(handle, as_attachment=as_attachment, filename=filename, content_type=content_type)


@login_required
def material_file(request, pk):
    return _send_file(get_object_or_404(Material, pk=pk).file)


@login_required
def assignment_file(request, pk):
    """Файл к заданию. Файлы группы скачают только её ученики и учителя."""
    item = get_object_or_404(AssignmentFile, pk=pk)
    if not is_teacher(request.user) and not Assignment.objects.visible_to(request.user).filter(pk=item.assignment_id).exists():
        raise Http404
    return _send_file(item.file)


@login_required
def submission_file(request, pk):
    submission = get_object_or_404(Submission, pk=pk)
    if submission.student != request.user and not is_teacher(request.user):
        raise PermissionDenied
    return _send_file(submission.file)
