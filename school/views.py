"""Публичные страницы сайта и страницы ученика."""
import json
import mimetypes

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Count, Q
from django.http import FileResponse, Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import RegisterForm, SubmissionForm
from .models import Assignment, Audience, Book, Material, Quiz, QuizAttempt, Submission, Subject
from .roles import is_teacher


def home(request):
    today = timezone.localdate()
    context = {
        "upcoming": Assignment.objects.filter(is_published=True, deadline__gte=today)[:3],
        "books": Book.objects.all()[:4],
        "quizzes": Quiz.objects.filter(is_published=True).annotate(n=Count("questions"))[:3],
        "stats": {
            "assignments": Assignment.objects.filter(is_published=True).count(),
            "quizzes": Quiz.objects.filter(is_published=True).count(),
            "books": Book.objects.count(),
            "materials": Material.objects.count(),
        },
        "subjects": [label for _, label in Subject.choices if label != "Другое"],
    }
    return render(request, "school/home.html", context)


def assignment_list(request):
    audience = request.GET.get("for", "")
    subject = request.GET.get("subject", "")
    items = Assignment.objects.filter(is_published=True)
    if audience in (Audience.KIDS, Audience.SCHOOL):
        items = items.filter(Q(audience=audience) | Q(audience=Audience.ALL))
    if subject in Subject.values:
        items = items.filter(subject=subject)

    my_status = {}
    if request.user.is_authenticated:
        my_status = dict(
            Submission.objects.filter(student=request.user).values_list("assignment_id", "status")
        )
    for item in items:
        item.my_status = my_status.get(item.pk)

    return render(request, "school/assignment_list.html", {
        "assignments": items,
        "audience": audience,
        "subject": subject,
        "subjects": Subject.choices,
        "status_labels": dict(Submission.Status.choices),
    })


def assignment_detail(request, pk):
    assignment = get_object_or_404(Assignment, pk=pk, is_published=True)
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
    items = Material.objects.all()
    if kind in Material.Kind.values:
        items = items.filter(kind=kind)
    return render(request, "school/material_list.html", {
        "materials": items,
        "kind": kind,
        "kinds": Material.Kind.choices,
    })


def book_list(request):
    return render(request, "school/book_list.html", {
        "books": Book.objects.all(),
        "ages": Book.Age.choices,
    })


def quiz_list(request):
    quizzes = Quiz.objects.filter(is_published=True).annotate(n=Count("questions"))
    best = {}
    if request.user.is_authenticated:
        for attempt in QuizAttempt.objects.filter(student=request.user):
            if attempt.quiz_id not in best or attempt.percent > best[attempt.quiz_id]:
                best[attempt.quiz_id] = attempt.percent
    for quiz in quizzes:
        quiz.best = best.get(quiz.pk)
    return render(request, "school/quiz_list.html", {"quizzes": quizzes})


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
    assignment = get_object_or_404(Assignment, pk=pk)
    if not assignment.is_published and not is_teacher(request.user):
        raise Http404
    return _send_file(assignment.attachment)


@login_required
def submission_file(request, pk):
    submission = get_object_or_404(Submission, pk=pk)
    if submission.student != request.user and not is_teacher(request.user):
        raise PermissionDenied
    return _send_file(submission.file)
