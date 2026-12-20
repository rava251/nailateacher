from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

from .models import Assignment, AssignmentFile, Material, StudyGroup, Submission, file_validators, normalize_code


class RegisterForm(UserCreationForm):
    first_name = forms.CharField(label="Имя", max_length=40)
    last_name = forms.CharField(label="Фамилия (по желанию)", max_length=40, required=False)

    class Meta:
        model = User
        fields = ("username", "first_name", "last_name")
        labels = {"username": "Логин"}
        help_texts = {"username": "Латинские буквы и цифры, например masha2017"}


class SubmissionForm(forms.ModelForm):
    class Meta:
        model = Submission
        fields = ("answer", "file")
        widgets = {"answer": forms.Textarea(attrs={"rows": 5, "placeholder": "Напиши ответ здесь"})}

    def clean(self):
        data = super().clean()
        has_old_file = bool(self.instance and self.instance.file)
        if not data.get("answer") and not data.get("file") and not has_old_file:
            raise forms.ValidationError("Напиши ответ или прикрепи файл.")
        return data


class MultiFileInput(forms.ClearableFileInput):
    allow_multiple_selected = True


class MultiFileField(forms.FileField):
    """Поле для нескольких файлов: каждый проверяется отдельно (расширение и размер)."""
    widget = MultiFileInput

    def clean(self, data, initial=None):
        files = data if isinstance(data, (list, tuple)) else [data]
        return [super(MultiFileField, self).clean(f, initial) for f in files if f]


class AssignmentForm(forms.ModelForm):
    MAX_FILES = 10

    files = MultiFileField(
        label="Файлы к заданию", required=False, validators=file_validators,
        help_text="Можно выбрать сразу несколько: картинки, PDF, документы. До 10 файлов, каждый до 20 МБ.",
    )
    remove_files = forms.ModelMultipleChoiceField(
        label="Удалить файлы", queryset=AssignmentFile.objects.none(), required=False,
        widget=forms.CheckboxSelectMultiple, help_text="Отметь лишние — они удалятся после сохранения.",
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["group"].empty_label = "Без группы — видно всем"
        if self.instance.pk and self.instance.files.exists():
            self.fields["remove_files"].queryset = self.instance.files.all()
        else:
            del self.fields["remove_files"]

    def clean(self):
        data = super().clean()
        if data.get("group"):   # у задания для группы класс всегда совпадает с классом группы
            data["grade_from"] = data["grade_to"] = data["group"].grade
        old = self.instance.files.count() if self.instance.pk else 0
        if old - len(data.get("remove_files") or []) + len(data.get("files") or []) > self.MAX_FILES:
            self.add_error("files", f"К одному заданию можно приложить не больше {self.MAX_FILES} файлов.")
        return data

    def save_files(self, assignment):
        """Вызывается после сохранения задания: удаляет отмеченные файлы и добавляет новые."""
        for item in self.cleaned_data.get("remove_files") or []:
            item.file.delete(save=False)
            item.delete()
        for file in self.cleaned_data["files"]:
            AssignmentFile.objects.create(assignment=assignment, file=file)

    class Meta:
        model = Assignment
        fields = ("title", "subject", "group", "grade_from", "grade_to", "deadline", "description", "is_published")
        widgets = {
            "deadline": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "description": forms.Textarea(attrs={"rows": 5}),
        }


class StudyGroupForm(forms.ModelForm):
    class Meta:
        model = StudyGroup
        fields = ("name", "grade")


class JoinGroupForm(forms.Form):
    code = forms.CharField(
        label="Код группы", max_length=20,
        widget=forms.TextInput(attrs={"placeholder": "Например: KM47AE", "autocomplete": "off", "class": "code-input"}),
    )

    def clean_code(self):
        """Ищет группу по коду и кладёт её в self.group."""
        code = normalize_code(self.cleaned_data["code"])
        self.group = StudyGroup.objects.filter(code=code).first()
        if not self.group:
            raise forms.ValidationError("Такой группы нет. Проверь код или спроси его у учителя.")
        return code


class MaterialForm(forms.ModelForm):
    class Meta:
        model = Material
        fields = ("title", "kind", "subject", "grade_from", "grade_to", "description", "file")
        widgets = {"description": forms.Textarea(attrs={"rows": 3})}


class ReviewForm(forms.ModelForm):
    GRADES = [("", "—"), ("5", "5"), ("4", "4"), ("3", "3"), ("2", "2"), ("⭐ Молодец!", "⭐ Молодец!")]
    grade = forms.ChoiceField(label="Оценка", choices=GRADES, required=False)

    class Meta:
        model = Submission
        fields = ("status", "grade", "teacher_comment")
        widgets = {"teacher_comment": forms.Textarea(attrs={"rows": 3, "placeholder": "Что получилось, что поправить"})}
