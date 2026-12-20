from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

from .models import Assignment, Material, Submission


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


class AssignmentForm(forms.ModelForm):
    class Meta:
        model = Assignment
        fields = ("title", "subject", "audience", "deadline", "description", "attachment", "is_published")
        widgets = {
            "deadline": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "description": forms.Textarea(attrs={"rows": 5}),
        }


class MaterialForm(forms.ModelForm):
    class Meta:
        model = Material
        fields = ("title", "kind", "subject", "audience", "description", "file")
        widgets = {"description": forms.Textarea(attrs={"rows": 3})}


class ReviewForm(forms.ModelForm):
    GRADES = [("", "—"), ("5", "5"), ("4", "4"), ("3", "3"), ("2", "2"), ("⭐ Молодец!", "⭐ Молодец!")]
    grade = forms.ChoiceField(label="Оценка", choices=GRADES, required=False)

    class Meta:
        model = Submission
        fields = ("status", "grade", "teacher_comment")
        widgets = {"teacher_comment": forms.Textarea(attrs={"rows": 3, "placeholder": "Что получилось, что поправить"})}
