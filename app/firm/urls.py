from django.urls import path, re_path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("intake/new/", views.intake_new, name="intake_new"),
    path("intake/<int:pk>/", views.intake, name="intake"),
    path("matter/<int:pk>/", views.matter, name="matter"),
    re_path(r"^matter/(?P<pk>\d+)/add/(?P<what>note|deadline|team|bill)/$", views.matter_add, name="matter_add"),
    path("deadline/<int:pk>/done/", views.deadline_done, name="deadline_done"),
    path("quarters/", views.quarters, name="quarters"),
    path("quarters/<str:quarter>.json", views.quarter_file, name="quarter_file"),
]
