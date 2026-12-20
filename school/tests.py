"""
Автотесты. Запуск: python manage.py test
Проверяют, что страницы открываются, а права работают правильно.
"""
import json
from datetime import timedelta

from django.contrib.auth.models import User
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from .models import Assignment, AssignmentFile, Book, Choice, Material, Question, Quiz, QuizAttempt, StudyGroup, Submission
from .roles import is_teacher, make_teacher


@override_settings(MEDIA_ROOT="/tmp/nailateacher-test-media")
class SiteTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        # один раз на весь набор: каждый тест потом откатывает только свои изменения
        call_command("seed_demo", verbosity=0)
        cls.admin = User.objects.create_superuser("boss", password="pass12345!", first_name="Админ")
        cls.teacher = User.objects.create_user("naila", password="pass12345!", first_name="Наиля")
        make_teacher(cls.teacher)
        cls.student = User.objects.create_user("masha", password="pass12345!", first_name="Маша")
        cls.other = User.objects.create_user("petya", password="pass12345!", first_name="Петя")
        cls.assignment = Assignment.objects.first()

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
                     "teacher_submissions", "teacher_materials", "teacher_users", "teacher_groups"]:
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
            "title": "Новое", "subject": "math", "grade_from": 2, "grade_to": 2,
            "deadline": (timezone.localdate() + timedelta(days=3)).isoformat(),
            "description": "Описание", "is_published": "on",
        })
        self.assertTrue(Assignment.objects.filter(title="Новое").exists())
        upload = SimpleUploadedFile("guide.pdf", b"%PDF-1.4 test", content_type="application/pdf")
        self.client.post(reverse("teacher_materials"), {
            "title": "Методичка", "kind": "method", "subject": "math", "grade_from": 0, "grade_to": 4, "file": upload,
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
        """Повторный запуск seed_demo ничего не дублирует (первый запуск — в setUpTestData)."""
        models = [Assignment, Book, Quiz, Question, Choice]
        before = [m.objects.count() for m in models]
        call_command("seed_demo", verbosity=0)
        self.assertEqual([m.objects.count() for m in models], before)

    def test_seed_questions_have_one_correct_answer(self):
        for question in Question.objects.prefetch_related("choices"):
            choices = list(question.choices.all())
            self.assertEqual(sum(c.is_correct for c in choices), 1, question.text)
            self.assertEqual(len({c.text for c in choices}), len(choices), question.text)

    def test_grade_pages_and_filters(self):
        """В разделе класса видно только то, что ему подходит."""
        for grade in range(5):
            self.assertEqual(self.client.get(reverse("grade", args=[grade])).status_code, 200, grade)
        self.assertEqual(self.client.get(reverse("grade", args=[9])).status_code, 404)

        Book.objects.create(title="Книга второго", author="А", grade_from=2, grade_to=2)
        Book.objects.create(title="Книга для всех", author="А")
        page = self.client.get(reverse("grade", args=[2]))
        self.assertContains(page, "Книга второго")
        self.assertContains(page, "Книга для всех")
        for url in [reverse("grade", args=[3]), reverse("book_list") + "?klass=3"]:
            page = self.client.get(url)
            self.assertNotContains(page, "Книга второго")
            self.assertContains(page, "Книга для всех")
        for name in ["assignment_list", "quiz_list", "material_list", "book_list"]:
            for value in ["0", "4", "9", "абв"]:
                self.assertEqual(self.client.get(reverse(name), {"klass": value}).status_code, 200)

    def test_wrong_grade_range_rejected(self):
        self.client.force_login(self.teacher)
        self.client.post(reverse("teacher_assignment_new"), {
            "title": "Наоборот", "subject": "math", "grade_from": 4, "grade_to": 1,
            "deadline": timezone.localdate().isoformat(), "description": "x", "is_published": "on",
        })
        self.assertFalse(Assignment.objects.filter(title="Наоборот").exists())

    # ---------- группы ----------

    def make_group(self, **kwargs):
        return StudyGroup.objects.create(name="2 Б", grade=2, created_by=self.teacher, **kwargs)

    def make_group_assignment(self, group, title="Секретная домашка"):
        """Учитель выдаёт группе задание с двумя файлами через обычную форму."""
        self.client.force_login(self.teacher)
        response = self.client.post(reverse("teacher_assignment_new"), {
            "title": title, "subject": "math", "group": group.pk, "grade_from": 0, "grade_to": 4,
            "deadline": (timezone.localdate() + timedelta(days=3)).isoformat(),
            "description": "Описание", "is_published": "on",
            "files": [SimpleUploadedFile("a.txt", b"1"), SimpleUploadedFile("b.pdf", b"%PDF-1.4")],
        })
        self.assertRedirects(response, reverse("teacher_group", args=[group.pk]))
        return Assignment.objects.get(title=title)

    def test_join_group_by_code(self):
        self.client.force_login(self.teacher)
        self.client.post(reverse("teacher_groups"), {"name": "1 А", "grade": 1})
        group = StudyGroup.objects.get(name="1 А")
        self.client.force_login(self.student)
        self.client.post(reverse("my_groups"), {"code": "ZZZZZZ"})
        self.assertEqual(group.students.count(), 0)
        # маленькие русские буквы и пробелы тоже подходят
        typed = group.code.translate(str.maketrans("ABEKMHPCTX", "АВЕКМНРСТХ")).lower()
        for _ in range(2):
            response = self.client.post(reverse("my_groups"), {"code": f" {typed[:3]} {typed[3:]} "})
            self.assertRedirects(response, reverse("group_detail", args=[group.pk]))
        self.assertEqual(list(group.students.all()), [self.student])

        # новый код: старый не работает, ученик остаётся
        old = group.code
        self.client.force_login(self.teacher)
        self.client.post(reverse("teacher_group_code", args=[group.pk]))
        self.client.force_login(self.other)
        self.client.post(reverse("my_groups"), {"code": old})
        self.assertEqual(list(group.students.all()), [self.student])

    def test_join_attempts_are_limited(self):
        cache.clear()
        group = self.make_group()
        self.client.force_login(self.student)
        for _ in range(10):
            self.client.post(reverse("my_groups"), {"code": "ZZZZZZ"})
        self.client.post(reverse("my_groups"), {"code": group.code})
        self.assertEqual(group.students.count(), 0)
        cache.clear()

    def test_group_assignment_is_private(self):
        group = self.make_group()
        group.students.add(self.student)
        task = self.make_group_assignment(group)
        self.assertEqual((task.grade_from, task.grade_to, task.files.count()), (2, 2, 2))
        file_url = reverse("assignment_file", args=[task.files.first().pk])
        lists = [reverse("home"), reverse("assignment_list"), reverse("grade", args=[2])]

        self.client.force_login(self.student)
        for url in lists + [reverse("group_detail", args=[group.pk]), task.get_absolute_url()]:
            self.assertContains(self.client.get(url), task.title, msg_prefix=url)
        self.assertEqual(self.client.get(file_url).status_code, 200)

        self.client.force_login(self.other)
        for url in lists:
            self.assertNotContains(self.client.get(url), task.title, msg_prefix=url)
        for url in [task.get_absolute_url(), file_url, reverse("group_detail", args=[group.pk])]:
            self.assertEqual(self.client.get(url).status_code, 404, url)
        self.client.post(task.get_absolute_url(), {"answer": "чужая работа"})
        self.assertFalse(Submission.objects.exists())

        self.client.logout()
        for url in lists:
            self.assertNotContains(self.client.get(url), task.title, msg_prefix=url)
        self.assertEqual(self.client.get(task.get_absolute_url()).status_code, 302)
        self.assertEqual(self.client.get(file_url).status_code, 302)

    def test_group_status_and_removal(self):
        group = self.make_group()
        group.students.add(self.student, self.other)
        task = self.make_group_assignment(group)
        Submission.objects.create(assignment=task, student=self.student, answer="готово")
        page = self.client.get(reverse("teacher_assignment_status", args=[task.pk]))
        self.assertContains(page, "сдали: 1 из 2")
        self.assertContains(page, "Не сдано")

        for student in (self.student, self.other):
            self.client.post(reverse("teacher_group_remove", args=[group.pk, student.pk]))
        self.assertEqual(group.students.count(), 0)
        # сдавший видит свою работу и после выхода, не сдавший задания больше не видит
        self.client.force_login(self.student)
        self.assertEqual(self.client.get(task.get_absolute_url()).status_code, 200)
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(task.get_absolute_url()).status_code, 404)

        # группу с заданиями удалить нельзя, без заданий — можно
        self.client.force_login(self.teacher)
        self.client.post(reverse("teacher_group_delete", args=[group.pk]))
        self.assertTrue(StudyGroup.objects.filter(pk=group.pk).exists())
        self.client.post(reverse("teacher_assignment_delete", args=[task.pk]))
        self.client.post(reverse("teacher_group_delete", args=[group.pk]))
        self.assertFalse(StudyGroup.objects.filter(pk=group.pk).exists())

    def test_assignment_files_add_and_remove(self):
        task = self.make_group_assignment(self.make_group(), title="Файлы")
        first = task.files.first()
        data = {
            "title": "Файлы", "subject": "math", "group": task.group_id, "grade_from": 2, "grade_to": 2,
            "deadline": task.deadline.isoformat(), "description": "x", "is_published": "on",
        }
        url = reverse("teacher_assignment_edit", args=[task.pk])
        self.client.post(url, {**data, "remove_files": [first.pk], "files": [SimpleUploadedFile("c.txt", b"3")]})
        self.assertEqual(task.files.count(), 2)
        self.assertFalse(AssignmentFile.objects.filter(pk=first.pk).exists())
        self.assertFalse(first.file.storage.exists(first.file.name))
        # плохой файл среди хороших — не сохраняется ничего
        self.client.post(url, {**data, "files": [SimpleUploadedFile("d.txt", b"4"), SimpleUploadedFile("v.exe", b"MZ")]})
        self.assertEqual(task.files.count(), 2)

    def test_student_cannot_manage_groups(self):
        group = self.make_group()
        self.client.force_login(self.student)
        self.assertEqual(self.client.get(reverse("teacher_groups")).status_code, 403)
        for name, args in [("teacher_group", [group.pk]), ("teacher_group_code", [group.pk]),
                           ("teacher_group_delete", [group.pk]), ("teacher_group_remove", [group.pk, self.other.pk])]:
            self.assertEqual(self.client.post(reverse(name, args=args)).status_code, 403, name)

    def test_every_grade_has_content(self):
        """Ни один раздел не должен быть полупустым."""
        for grade in range(5):
            self.assertGreaterEqual(Quiz.objects.for_grade(grade).count(), 6, grade)
            self.assertGreaterEqual(Assignment.objects.for_grade(grade).count(), 5, grade)
            self.assertGreaterEqual(Book.objects.for_grade(grade).count(), 8, grade)
