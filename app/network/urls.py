from django.urls import path, re_path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    re_path(r"^add/(?P<what>clearance|report|own_report|budget)/$", views.home_add, name="home_add"),
    path("firm/new/", views.firm, name="firm_new"),
    path("firm/<int:pk>/", views.firm, name="firm"),
    re_path(r"^firm/(?P<pk>\d+)/(?P<action>join|leave)/$", views.firm_status, name="firm_status"),
    path("budget/<int:year>/", views.budget, name="budget"),
    re_path(r"^budget/(?P<year>\d{4})/(?P<action>line|lock|bill|close)/$", views.budget_do, name="budget_do"),
]
