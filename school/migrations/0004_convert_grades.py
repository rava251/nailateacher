"""Переносит старые «Для кого» и «Возраст» в диапазон классов."""
from django.db import migrations

# Демо-материалы, для которых класс известен точнее, чем «школьникам»
EXACT = {
    "Quiz": {
        "Математика: разминка": (2, 3),
        "Русский язык: проверь себя": (1, 2),
        "Окружающий мир": (1, 2),
    },
    "Assignment": {
        "Сложение в пределах 20": (1, 1),
        "Словарные слова": (2, 2),
        "Задачи на сложение и вычитание": (2, 2),
        "Мой любимый герой": (2, 4),
        "Дневник погоды": (2, 4),
        "My family": (3, 4),
    },
}
RANGES = {"kids": (0, 0), "school": (1, 4), "all": (0, 4), "1-2": (1, 2), "3-4": (3, 4)}


def forwards(apps, schema_editor):
    for name in ["Assignment", "Quiz", "Material", "Book"]:
        for obj in apps.get_model("school", name).objects.all():
            old = obj.age if name == "Book" else obj.audience
            low, high = RANGES[old]
            if old == "school":
                (low, high) = EXACT.get(name, {}).get(obj.title, (low, high))
                if name == "Quiz" and obj.description.startswith(("1–2 класс", "3–4 класс")):
                    low, high = int(obj.description[0]), int(obj.description[2])
            obj.grade_from, obj.grade_to = low, high
            obj.save(update_fields=["grade_from", "grade_to"])


def backwards(apps, schema_editor):
    """Обратный перенос, чтобы миграцию можно было отменить (точный класс при этом теряется)."""
    for name in ["Assignment", "Quiz", "Material", "Book"]:
        for obj in apps.get_model("school", name).objects.all():
            if name == "Book":
                obj.age = "kids" if obj.grade_from == 0 else "1-2" if obj.grade_from <= 2 else "3-4"
                obj.save(update_fields=["age"])
            else:
                obj.audience = "kids" if obj.grade_to == 0 else "all" if obj.grade_from == 0 else "school"
                obj.save(update_fields=["audience"])


class Migration(migrations.Migration):
    dependencies = [("school", "0003_add_grades")]
    operations = [migrations.RunPython(forwards, backwards)]
