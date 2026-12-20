import secrets

from django.conf import settings
from django.contrib import admin
from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator
from django.db import models
from django.urls import reverse
from django.utils import timezone

# ---------- Общие справочники ----------

class Grade(models.IntegerChoices):
    """Разделы сайта. Чтобы добавить 5 класс, допиши строку и выполни makemigrations + migrate."""
    PRESCHOOL = 0, "Дошкольникам"
    FIRST = 1, "1 класс"
    SECOND = 2, "2 класс"
    THIRD = 3, "3 класс"
    FOURTH = 4, "4 класс"


class GradeQuerySet(models.QuerySet):
    def for_grade(self, grade):
        """Всё, что подходит классу: номер попадает в диапазон «с … по …»."""
        return self.filter(grade_from__lte=grade, grade_to__gte=grade)


class GradeRange(models.Model):
    """
    Общая часть для заданий, тестов, книг и методичек: для каких классов материал.
    Модель абстрактная: своей таблицы нет, поля просто добавляются в каждую из них.
    """
    grade_from = models.PositiveSmallIntegerField("С какого класса", choices=Grade.choices, default=min(Grade.values))
    grade_to = models.PositiveSmallIntegerField("По какой класс", choices=Grade.choices, default=max(Grade.values))

    objects = GradeQuerySet.as_manager()

    class Meta:
        abstract = True

    def clean(self):
        super().clean()
        if self.grade_from is not None and self.grade_to is not None and self.grade_from > self.grade_to:
            raise ValidationError({"grade_to": "Этот класс не может быть младше, чем «с какого класса»."})

    @property
    @admin.display(description="Для кого")
    def grades_label(self):
        """Подпись на карточке: «Всем», «2 класс», «1–2 класс»."""
        low, high = self.grade_from, self.grade_to
        if low == min(Grade.values) and high == max(Grade.values):
            return "Всем"
        if low == high:
            return Grade(low).label
        if low == Grade.PRESCHOOL:
            return f"Дошкольникам – {high} класс"
        return f"{low}–{high} класс"


class Subject(models.TextChoices):
    MATH = "math", "Математика"
    RUSSIAN = "russian", "Русский язык"
    WORLD = "world", "Окружающий мир"
    READING = "reading", "Чтение"
    ENGLISH = "english", "Английский язык"
    KIDS = "kids", "Развитие (малыши)"
    OTHER = "other", "Другое"


ALLOWED_EXTENSIONS = ["pdf", "doc", "docx", "ppt", "pptx", "xls", "xlsx", "txt", "jpg", "jpeg", "png", "zip"]


def validate_file_size(file):
    limit = settings.MAX_UPLOAD_MB * 1024 * 1024
    if file.size > limit:
        raise ValidationError(f"Файл слишком большой. Максимум — {settings.MAX_UPLOAD_MB} МБ.")


file_validators = [FileExtensionValidator(ALLOWED_EXTENSIONS), validate_file_size]


# ---------- Группы учеников ----------

# В коде только буквы, которые одинаково выглядят по-русски и по-английски, и цифры без 0 и 1.
# Поэтому ребёнок может набрать код в любой раскладке.
CODE_ALPHABET = "ABEKMHPCTX23456789"
CODE_LENGTH = 6
CYRILLIC_TO_LATIN = str.maketrans("АВЕКМНРСТХ", "ABEKMHPCTX")


def make_group_code():
    return "".join(secrets.choice(CODE_ALPHABET) for _ in range(CODE_LENGTH))


def normalize_code(text):
    """«авек 23» → «ABEK23»: убираем пробелы и дефисы, русские буквы меняем на латинские."""
    return "".join(text.split()).replace("-", "").upper().translate(CYRILLIC_TO_LATIN)


class StudyGroup(models.Model):
    name = models.CharField("Название группы", max_length=60, help_text="Например: 2 «Б» или «Подготовка к школе»")
    grade = models.PositiveSmallIntegerField("Класс", choices=Grade.choices, default=Grade.FIRST)
    code = models.CharField("Код для входа", max_length=CODE_LENGTH, unique=True, default=make_group_code, editable=False)
    students = models.ManyToManyField(
        settings.AUTH_USER_MODEL, blank=True, related_name="study_groups", verbose_name="Ученики",
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="groups_created", verbose_name="Учитель",
    )
    created_at = models.DateTimeField("Создана", auto_now_add=True)

    class Meta:
        verbose_name = "Группа учеников"
        verbose_name_plural = "Группы учеников"
        ordering = ["grade", "name"]

    def __str__(self):
        return f"{self.name} ({self.get_grade_display()})"

    def change_code(self):
        """Новый код. Старый сразу перестаёт работать, ученики остаются в группе."""
        self.code = make_group_code()
        self.save(update_fields=["code"])


# ---------- Задания и сданные работы ----------

class AssignmentQuerySet(GradeQuerySet):
    def visible_to(self, user):
        """
        Какие задания видит человек:
        - учитель — все опубликованные;
        - ученик — общие, задания своих групп и те, по которым он уже сдал работу;
        - гость — только общие (без группы).
        """
        from .roles import is_teacher
        items = self.filter(is_published=True).select_related("group").prefetch_related("files")
        if is_teacher(user):
            return items
        allowed = models.Q(group__isnull=True)
        if user.is_authenticated:
            allowed |= models.Q(group__in=user.study_groups.all())
            allowed |= models.Q(pk__in=user.submissions.values("assignment"))
        return items.filter(allowed)


class Assignment(GradeRange):
    title = models.CharField("Название", max_length=120)
    subject = models.CharField("Предмет", max_length=20, choices=Subject.choices, default=Subject.MATH)
    description = models.TextField("Что нужно сделать")
    group = models.ForeignKey(
        StudyGroup, on_delete=models.PROTECT, null=True, blank=True,   # PROTECT: группу с заданиями не удалить случайно
        related_name="assignments", verbose_name="Группа",
        help_text="Если выбрать группу, задание увидят только её ученики. Класс возьмётся из группы.",
    )
    deadline = models.DateField("Сдать до")
    is_published = models.BooleanField("Опубликовано", default=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="assignments_created", verbose_name="Автор",
    )
    created_at = models.DateTimeField("Создано", auto_now_add=True)

    objects = AssignmentQuerySet.as_manager()

    class Meta:
        verbose_name = "Задание"
        verbose_name_plural = "Задания"
        ordering = ["deadline", "-created_at"]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("assignment_detail", args=[self.pk])

    @property
    def is_overdue(self):
        return self.deadline < timezone.localdate()


class AssignmentFile(models.Model):
    """Файл к заданию. Их может быть несколько."""
    assignment = models.ForeignKey(Assignment, on_delete=models.CASCADE, related_name="files", verbose_name="Задание")
    file = models.FileField("Файл", upload_to="assignments/", validators=file_validators)

    class Meta:
        verbose_name = "Файл к заданию"
        verbose_name_plural = "Файлы к заданию"
        ordering = ["id"]

    def __str__(self):
        return self.file.name.rsplit("/", 1)[-1]


class Submission(models.Model):
    class Status(models.TextChoices):
        NEW = "new", "На проверке"
        CHECKED = "checked", "Проверено"
        RETURNED = "returned", "На доработку"

    assignment = models.ForeignKey(Assignment, on_delete=models.CASCADE, related_name="submissions", verbose_name="Задание")
    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="submissions", verbose_name="Ученик")
    answer = models.TextField("Ответ", blank=True)
    file = models.FileField("Файл с работой", upload_to="submissions/%Y/%m/", blank=True, validators=file_validators)
    status = models.CharField("Статус", max_length=10, choices=Status.choices, default=Status.NEW)
    grade = models.CharField("Оценка", max_length=20, blank=True)
    teacher_comment = models.TextField("Комментарий учителя", blank=True)
    submitted_at = models.DateTimeField("Сдано", auto_now_add=True)
    updated_at = models.DateTimeField("Обновлено", auto_now=True)
    checked_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="checked_submissions", verbose_name="Проверил",
    )

    class Meta:
        verbose_name = "Сданная работа"
        verbose_name_plural = "Сданные работы"
        ordering = ["-submitted_at"]
        constraints = [
            models.UniqueConstraint(fields=["assignment", "student"], name="one_submission_per_student"),
        ]

    def __str__(self):
        return f"{self.student} — {self.assignment}"


# ---------- Методички и учебники ----------

class Material(GradeRange):
    class Kind(models.TextChoices):
        TEXTBOOK = "textbook", "Учебник"
        METHOD = "method", "Методичка"
        WORKSHEET = "worksheet", "Рабочий лист"
        OTHER = "other", "Другое"

    title = models.CharField("Название", max_length=150)
    kind = models.CharField("Тип", max_length=12, choices=Kind.choices, default=Kind.METHOD)
    subject = models.CharField("Предмет", max_length=20, choices=Subject.choices, default=Subject.MATH)
    description = models.TextField("Описание", blank=True)
    file = models.FileField("Файл", upload_to="materials/", validators=file_validators)
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Загрузил")
    created_at = models.DateTimeField("Загружено", auto_now_add=True)

    class Meta:
        verbose_name = "Материал"
        verbose_name_plural = "Учебники и методички"
        ordering = ["-created_at"]

    def __str__(self):
        return self.title

    @property
    def extension(self):
        return self.file.name.rsplit(".", 1)[-1].upper() if "." in self.file.name else ""


# ---------- Книжная полка ----------

class Book(GradeRange):
    title = models.CharField("Название", max_length=150)
    author = models.CharField("Автор", max_length=100)
    note = models.CharField("Почему стоит прочитать", max_length=200, blank=True)
    emoji = models.CharField("Эмодзи для обложки", max_length=8, default="📘")
    color = models.CharField("Цвет обложки", max_length=7, default="#D8F0E6", help_text="Например #FFD9C7")
    order = models.PositiveIntegerField("Порядок", default=0)

    class Meta:
        verbose_name = "Книга"
        verbose_name_plural = "Книжная полка"
        ordering = ["order", "title"]

    def __str__(self):
        return f"{self.title} — {self.author}"


# ---------- Тесты ----------

class Quiz(GradeRange):
    title = models.CharField("Название", max_length=120)
    subject = models.CharField("Предмет", max_length=20, choices=Subject.choices, default=Subject.MATH)
    description = models.CharField("Короткое описание", max_length=200, blank=True)
    emoji = models.CharField("Эмодзи", max_length=8, default="🧩")
    is_published = models.BooleanField("Опубликован", default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Тест"
        verbose_name_plural = "Тесты"
        ordering = ["grade_from", "subject", "title"]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("quiz_detail", args=[self.pk])


class Question(models.Model):
    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE, related_name="questions", verbose_name="Тест")
    text = models.CharField("Вопрос", max_length=300)
    order = models.PositiveIntegerField("Порядок", default=0)

    class Meta:
        verbose_name = "Вопрос"
        verbose_name_plural = "Вопросы"
        ordering = ["order", "id"]

    def __str__(self):
        return self.text


class Choice(models.Model):
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name="choices", verbose_name="Вопрос")
    text = models.CharField("Вариант ответа", max_length=200)
    is_correct = models.BooleanField("Правильный", default=False)

    class Meta:
        verbose_name = "Вариант ответа"
        verbose_name_plural = "Варианты ответа"
        ordering = ["id"]   # PostgreSQL без явного порядка может вернуть варианты вперемешку

    def __str__(self):
        return self.text


class QuizAttempt(models.Model):
    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE, related_name="attempts", verbose_name="Тест")
    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="quiz_attempts", verbose_name="Ученик")
    score = models.PositiveIntegerField("Правильных")
    total = models.PositiveIntegerField("Всего вопросов")
    created_at = models.DateTimeField("Когда", auto_now_add=True)

    class Meta:
        verbose_name = "Результат теста"
        verbose_name_plural = "Результаты тестов"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.student}: {self.quiz} — {self.score}/{self.total}"

    @property
    def percent(self):
        return round(self.score * 100 / self.total) if self.total else 0
