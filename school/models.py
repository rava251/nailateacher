from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator
from django.db import models
from django.urls import reverse
from django.utils import timezone

# ---------- Общие справочники ----------

class Audience(models.TextChoices):
    KIDS = "kids", "Малышам"
    SCHOOL = "school", "Школьникам"
    ALL = "all", "Всем"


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


# ---------- Задания и сданные работы ----------

class Assignment(models.Model):
    title = models.CharField("Название", max_length=120)
    subject = models.CharField("Предмет", max_length=20, choices=Subject.choices, default=Subject.MATH)
    audience = models.CharField("Для кого", max_length=10, choices=Audience.choices, default=Audience.SCHOOL)
    description = models.TextField("Что нужно сделать")
    attachment = models.FileField(
        "Файл к заданию", upload_to="assignments/", blank=True, validators=file_validators,
        help_text="Необязательно: картинка, PDF или документ",
    )
    deadline = models.DateField("Сдать до")
    is_published = models.BooleanField("Опубликовано", default=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="assignments_created", verbose_name="Автор",
    )
    created_at = models.DateTimeField("Создано", auto_now_add=True)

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

class Material(models.Model):
    class Kind(models.TextChoices):
        TEXTBOOK = "textbook", "Учебник"
        METHOD = "method", "Методичка"
        WORKSHEET = "worksheet", "Рабочий лист"
        OTHER = "other", "Другое"

    title = models.CharField("Название", max_length=150)
    kind = models.CharField("Тип", max_length=12, choices=Kind.choices, default=Kind.METHOD)
    subject = models.CharField("Предмет", max_length=20, choices=Subject.choices, default=Subject.MATH)
    audience = models.CharField("Для кого", max_length=10, choices=Audience.choices, default=Audience.ALL)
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

class Book(models.Model):
    class Age(models.TextChoices):
        KIDS = "kids", "Малышам"
        GRADE_1_2 = "1-2", "1–2 класс"
        GRADE_3_4 = "3-4", "3–4 класс"

    title = models.CharField("Название", max_length=150)
    author = models.CharField("Автор", max_length=100)
    age = models.CharField("Возраст", max_length=5, choices=Age.choices, default=Age.KIDS)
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

class Quiz(models.Model):
    title = models.CharField("Название", max_length=120)
    subject = models.CharField("Предмет", max_length=20, choices=Subject.choices, default=Subject.MATH)
    audience = models.CharField("Для кого", max_length=10, choices=Audience.choices, default=Audience.SCHOOL)
    description = models.CharField("Короткое описание", max_length=200, blank=True)
    emoji = models.CharField("Эмодзи", max_length=8, default="🧩")
    is_published = models.BooleanField("Опубликован", default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Тест"
        verbose_name_plural = "Тесты"
        ordering = ["subject", "title"]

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
