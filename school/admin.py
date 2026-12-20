"""
Стандартная админка Django (/admin/).
Здесь удобно управлять книгами и тестами (вопросы и ответы редактируются
прямо внутри теста), а также всем остальным, если понадобится.
"""
from django.contrib import admin

from .models import Assignment, AssignmentFile, Book, Choice, Material, Question, Quiz, QuizAttempt, StudyGroup, Submission

admin.site.site_header = "Класс Наили — администрирование"
admin.site.site_title = "Класс Наили"
admin.site.index_title = "Управление сайтом"


class SubmissionInline(admin.TabularInline):
    model = Submission
    extra = 0
    fields = ("student", "status", "grade", "submitted_at")
    readonly_fields = ("student", "submitted_at")
    show_change_link = True


class AssignmentFileInline(admin.TabularInline):
    model = AssignmentFile
    extra = 1


@admin.register(StudyGroup)
class StudyGroupAdmin(admin.ModelAdmin):
    list_display = ("name", "grade", "code", "created_by")
    list_filter = ("grade",)
    readonly_fields = ("code",)
    filter_horizontal = ("students",)


@admin.register(Assignment)
class AssignmentAdmin(admin.ModelAdmin):
    list_display = ("title", "subject", "grades_label", "group", "deadline", "is_published", "submissions_count")
    list_filter = ("subject", "grade_from", "group", "is_published")
    search_fields = ("title", "description")
    date_hierarchy = "deadline"
    inlines = [AssignmentFileInline, SubmissionInline]

    @admin.display(description="Сдано работ")
    def submissions_count(self, obj):
        return obj.submissions.count()

    def save_model(self, request, obj, form, change):
        if not obj.created_by:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)


@admin.register(Submission)
class SubmissionAdmin(admin.ModelAdmin):
    list_display = ("student", "assignment", "status", "grade", "submitted_at")
    list_filter = ("status", "assignment__subject")
    search_fields = ("student__username", "student__first_name", "assignment__title")
    list_editable = ("status", "grade")


@admin.register(Material)
class MaterialAdmin(admin.ModelAdmin):
    list_display = ("title", "kind", "subject", "grades_label", "created_at")
    list_filter = ("kind", "subject", "grade_from")
    search_fields = ("title", "description")


@admin.register(Book)
class BookAdmin(admin.ModelAdmin):
    list_display = ("title", "author", "grades_label", "order")
    list_filter = ("grade_from",)
    list_editable = ("order",)
    search_fields = ("title", "author")


class ChoiceInline(admin.TabularInline):
    model = Choice
    extra = 3


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ("text", "quiz", "order")
    list_filter = ("quiz",)
    inlines = [ChoiceInline]


class QuestionInline(admin.StackedInline):
    model = Question
    extra = 1
    show_change_link = True   # ссылка «изменить», чтобы добавить варианты ответа


@admin.register(Quiz)
class QuizAdmin(admin.ModelAdmin):
    list_display = ("title", "subject", "grades_label", "is_published", "questions_count")
    list_filter = ("subject", "grade_from", "is_published")
    inlines = [QuestionInline]

    @admin.display(description="Вопросов")
    def questions_count(self, obj):
        return obj.questions.count()


@admin.register(QuizAttempt)
class QuizAttemptAdmin(admin.ModelAdmin):
    list_display = ("student", "quiz", "score", "total", "created_at")
    list_filter = ("quiz",)
    readonly_fields = ("student", "quiz", "score", "total", "created_at")
