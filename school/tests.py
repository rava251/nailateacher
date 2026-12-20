"""
Автотесты. Запуск: python manage.py test
Проверяют, что страницы открываются, а права работают правильно.
"""
import json
from datetime import timedelta

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from .models import Assignment, Book, Choice, Material, Question, Quiz, QuizAttempt, Submission
from .roles import is_teacher, make_teacher


@override_settings(MEDIA_ROOT="/tmp/nailateacher-test-media")
class SiteTests(TestCase):
    def setUp(self):
        call_command("seed_demo", verbosity=0)
        self.admin = User.objects.create_superuser("boss", password="pass12345!", first_name="Админ")
        self.teacher = User.objects.create_user("naila", password="pass12345!", first_name="Наиля")
        make_teacher(self.teacher)
        self.student = User.objects.create_user("masha", password="pass12345!", first_name="Маша")
        self.other = User.objects.create_user("petya", password="pass12345!", first_name="Петя")
        self.assignment = Assignment.objects.first()

    def test_public_pages_open(self):
        for name in ["home", "assignment_list", "material_list", "book_list", "quiz_list", "games", "login", "register"]:
            self.assertEqual(self.client.get(reverse(name)).status_code, 200, name)
        self.assertEqual(self.client.get(self.assignment.get_absolute_url()).status_code, 200)
        self.assertEqual(self.client.get(Quiz.objects.first().get_absolute_url()).status_code, 200)

    def test_register_creates_student(self):
        response = self.client.post(reverse("register"), {
            "username": "newkid", "first_name": "Ваня", "last_name": "",
            "password1": "Sunny-Day-2026", "password2": "Sunny-Day-2026",
        })
        self.assertRedirects(response, reverse("home"))
        self.assertFalse(is_teacher(User.objects.get(username="newkid")))

    def test_student_cannot_open_cabinet(self):
        self.client.force_login(self.student)
        self.assertEqual(self.client.get(reverse("teacher_dashboard")).status_code, 403)

    def test_teacher_pages_open(self):
        self.client.force_login(self.teacher)
        for name in ["teacher_dashboard", "teacher_assignments", "teacher_assignment_new",
                     "teacher_submissions", "teacher_materials", "teacher_users"]:
            self.assertEqual(self.client.get(reverse(name)).status_code, 200, name)

    def test_submit_and_review_flow(self):
        self.client.force_login(self.student)
        upload = SimpleUploadedFile("work.txt", b"2 + 2 = 4", content_type="text/plain")
        self.client.post(self.assignment.get_absolute_url(), {"answer": "Мой ответ", "file": upload})
        sub = Submission.objects.get(student=self.student)
        self.assertEqual(sub.status, Submission.Status.NEW)

        # чужой ученик не может скачать файл Маши
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(reverse("submission_file", args=[sub.pk])).status_code, 403)

        # учитель может скачать и проверить
        self.client.force_login(self.teacher)
        self.assertEqual(self.client.get(reverse("submission_file", args=[sub.pk])).status_code, 200)
        self.client.post(reverse("teacher_review", args=[sub.pk]),
                         {"status": "checked", "grade": "5", "teacher_comment": "Молодец"})
        sub.refresh_from_db()
        self.assertEqual((sub.status, sub.grade), ("checked", "5"))

    def test_quiz_score_is_counted_on_server(self):
        quiz = Quiz.objects.first()
        answers = {}
        for q in quiz.questions.all():
            answers[str(q.pk)] = q.choices.get(is_correct=True).pk
        self.client.force_login(self.student)
        self.client.post(reverse("quiz_submit", args=[quiz.pk]),
                         data=json.dumps({"answers": answers}), content_type="application/json")
        attempt = QuizAttempt.objects.get(student=self.student)
        self.assertEqual(attempt.score, attempt.total)

    def test_only_superuser_assigns_teachers(self):
        url = reverse("teacher_user_role", args=[self.student.pk])
        self.client.force_login(self.teacher)
        self.assertEqual(self.client.post(url).status_code, 403)
        self.client.force_login(self.admin)
        self.client.post(url)
        self.assertTrue(is_teacher(User.objects.get(pk=self.student.pk)))

    def test_teacher_creates_assignment_and_material(self):
        self.client.force_login(self.teacher)
        self.client.post(reverse("teacher_assignment_new"), {
            "title": "Новое", "subject": "math", "audience": "school",
            "deadline": (timezone.localdate() + timedelta(days=3)).isoformat(),
            "description": "Описание", "is_published": "on",
        })
        self.assertTrue(Assignment.objects.filter(title="Новое").exists())
        upload = SimpleUploadedFile("guide.pdf", b"%PDF-1.4 test", content_type="application/pdf")
        self.client.post(reverse("teacher_materials"), {
            "title": "Методичка", "kind": "method", "subject": "math", "audience": "all", "file": upload,
        })
        material = Material.objects.get(title="Методичка")
        # гость не скачает, вошедший ученик — скачает
        self.client.logout()
        self.assertEqual(self.client.get(reverse("material_file", args=[material.pk])).status_code, 302)
        self.client.force_login(self.student)
        self.assertEqual(self.client.get(reverse("material_file", args=[material.pk])).status_code, 200)

    def test_bad_file_extension_rejected(self):
        self.client.force_login(self.student)
        upload = SimpleUploadedFile("virus.exe", b"MZ", content_type="application/octet-stream")
        self.client.post(self.assignment.get_absolute_url(), {"answer": "", "file": upload})
        self.assertFalse(Submission.objects.exists())

    def test_seed_demo_is_idempotent(self):
        """Повторный запуск seed_demo ничего не дублирует (первый запуск — в setUp)."""
        models = [Assignment, Book, Quiz, Question, Choice]
        before = [m.objects.count() for m in models]
        call_command("seed_demo", verbosity=0)
        self.assertEqual([m.objects.count() for m in models], before)

    def test_seed_questions_have_one_correct_answer(self):
        for question in Question.objects.prefetch_related("choices"):
            choices = list(question.choices.all())
            self.assertEqual(sum(c.is_correct for c in choices), 1, question.text)
            self.assertEqual(len({c.text for c in choices}), len(choices), question.text)
