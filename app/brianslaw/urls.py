from django.conf import settings
from django.contrib.auth import views as auth
from django.urls import include, path

import pay.views

urlpatterns = [
    path("login/", auth.LoginView.as_view(template_name="login.html"), name="login"),
    path("logout/", auth.LogoutView.as_view(), name="logout"),
    path("pay/<str:token>/", pay.views.invoice, name="pay"),
    path("", include(f"{settings.SIDE}.urls")),
]
