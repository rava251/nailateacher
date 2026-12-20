from django.db import migrations, models

GRADES = [(0, "Дошкольникам"), (1, "1 класс"), (2, "2 класс"), (3, "3 класс"), (4, "4 класс")]


class Migration(migrations.Migration):
    dependencies = [("school", "0002_choice_ordering")]
    operations = [
        migrations.AddField(
            model_name="assignment", name="grade_from",
            field=models.PositiveSmallIntegerField(choices=GRADES, default=0, verbose_name="С какого класса"),
        ),
        migrations.AddField(
            model_name="assignment", name="grade_to",
            field=models.PositiveSmallIntegerField(choices=GRADES, default=4, verbose_name="По какой класс"),
        ),
        migrations.AddField(
            model_name="quiz", name="grade_from",
            field=models.PositiveSmallIntegerField(choices=GRADES, default=0, verbose_name="С какого класса"),
        ),
        migrations.AddField(
            model_name="quiz", name="grade_to",
            field=models.PositiveSmallIntegerField(choices=GRADES, default=4, verbose_name="По какой класс"),
        ),
        migrations.AddField(
            model_name="material", name="grade_from",
            field=models.PositiveSmallIntegerField(choices=GRADES, default=0, verbose_name="С какого класса"),
        ),
        migrations.AddField(
            model_name="material", name="grade_to",
            field=models.PositiveSmallIntegerField(choices=GRADES, default=4, verbose_name="По какой класс"),
        ),
        migrations.AddField(
            model_name="book", name="grade_from",
            field=models.PositiveSmallIntegerField(choices=GRADES, default=0, verbose_name="С какого класса"),
        ),
        migrations.AddField(
            model_name="book", name="grade_to",
            field=models.PositiveSmallIntegerField(choices=GRADES, default=4, verbose_name="По какой класс"),
        ),
    ]
