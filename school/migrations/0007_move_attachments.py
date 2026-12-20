"""Переносит единственный файл задания (attachment) в новую таблицу файлов."""
from django.db import migrations


def forwards(apps, schema_editor):
    File = apps.get_model("school", "AssignmentFile")
    for item in apps.get_model("school", "Assignment").objects.exclude(attachment=""):
        File.objects.create(assignment=item, file=item.attachment.name)


def backwards(apps, schema_editor):
    """При отмене сохранится только первый файл каждого задания."""
    for item in apps.get_model("school", "Assignment").objects.all():
        first = item.files.order_by("id").first()
        if first:
            item.attachment = first.file.name
            item.save(update_fields=["attachment"])


class Migration(migrations.Migration):
    dependencies = [("school", "0006_groups_and_files")]
    operations = [migrations.RunPython(forwards, backwards)]
