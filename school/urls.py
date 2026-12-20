from django.urls import path

from . import teacher_views as teacher
from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("klass/<int:grade>/", views.grade_page, name="grade"),
    path("zadaniya/", views.assignment_list, name="assignment_list"),
    path("zadaniya/<int:pk>/", views.assignment_detail, name="assignment_detail"),
    path("zadaniya/fail/<int:pk>/", views.assignment_file, name="assignment_file"),
    path("materialy/", views.material_list, name="material_list"),
    path("materialy/<int:pk>/skachat/", views.material_file, name="material_file"),
    path("knigi/", views.book_list, name="book_list"),
    path("testy/", views.quiz_list, name="quiz_list"),
    path("testy/<int:pk>/", views.quiz_detail, name="quiz_detail"),
    path("testy/<int:pk>/rezultat/", views.quiz_submit, name="quiz_submit"),
    path("igry/", views.games, name="games"),
    path("dnevnik/", views.diary, name="diary"),
    path("gruppy/", views.my_groups, name="my_groups"),
    path("gruppy/<int:pk>/", views.group_detail, name="group_detail"),
    path("raboty/<int:pk>/fail/", views.submission_file, name="submission_file"),
    path("registraciya/", views.register, name="register"),

    # кабинет учителя
    path("kabinet/", teacher.dashboard, name="teacher_dashboard"),
    path("kabinet/zadaniya/", teacher.assignments, name="teacher_assignments"),
    path("kabinet/zadaniya/novoe/", teacher.assignment_edit, name="teacher_assignment_new"),
    path("kabinet/zadaniya/<int:pk>/", teacher.assignment_edit, name="teacher_assignment_edit"),
    path("kabinet/zadaniya/<int:pk>/udalit/", teacher.assignment_delete, name="teacher_assignment_delete"),
    path("kabinet/zadaniya/<int:pk>/sdali/", teacher.assignment_status, name="teacher_assignment_status"),
    path("kabinet/gruppy/", teacher.groups, name="teacher_groups"),
    path("kabinet/gruppy/<int:pk>/", teacher.group_detail, name="teacher_group"),
    path("kabinet/gruppy/<int:pk>/kod/", teacher.group_code, name="teacher_group_code"),
    path("kabinet/gruppy/<int:pk>/udalit/", teacher.group_delete, name="teacher_group_delete"),
    path("kabinet/gruppy/<int:pk>/ubrat/<int:student_pk>/", teacher.group_remove_student, name="teacher_group_remove"),
    path("kabinet/raboty/", teacher.submissions, name="teacher_submissions"),
    path("kabinet/raboty/<int:pk>/", teacher.submission_review, name="teacher_review"),
    path("kabinet/materialy/", teacher.materials, name="teacher_materials"),
    path("kabinet/materialy/<int:pk>/udalit/", teacher.material_delete, name="teacher_material_delete"),
    path("kabinet/polzovateli/", teacher.users, name="teacher_users"),
    path("kabinet/polzovateli/<int:pk>/rol/", teacher.user_role, name="teacher_user_role"),
]
