from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [("school", "0004_convert_grades")]
    operations = [
        migrations.RemoveField(model_name="assignment", name="audience"),
        migrations.RemoveField(model_name="quiz", name="audience"),
        migrations.RemoveField(model_name="material", name="audience"),
        migrations.RemoveField(model_name="book", name="age"),
        migrations.AlterModelOptions(
            name="quiz",
            options={"ordering": ["grade_from", "subject", "title"], "verbose_name": "Тест", "verbose_name_plural": "Тесты"},
        ),
    ]
