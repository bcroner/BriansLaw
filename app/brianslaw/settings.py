"""One codebase, two separate systems.

BRIANSLAW_SIDE=firm     run by a lawyer-owned local firm. Holds client files.
BRIANSLAW_SIDE=network  run by the network company. Has no client tables at all.

Each side has its own database. Neither can read the other's.
"""

import os
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent
SIDE = os.environ.get("BRIANSLAW_SIDE", "")
if SIDE not in ("firm", "network"):
    raise ImproperlyConfigured("Set BRIANSLAW_SIDE to 'firm' or 'network'.")

# Demo mode turns on test accounts and pretend gold. It is off unless asked for.
DEBUG = os.environ.get("BRIANSLAW_DEMO") == "1"
SECRET_KEY = os.environ.get("BRIANSLAW_SECRET_KEY") or ("demo-only-" + SIDE if DEBUG else "")
if not SECRET_KEY:
    raise ImproperlyConfigured("Set BRIANSLAW_SECRET_KEY to a long random value.")
ALLOWED_HOSTS = ["localhost", "127.0.0.1"] if DEBUG else os.environ.get("BRIANSLAW_HOSTS", "").split(",")

INSTALLED_APPS = [
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "pay",
    SIDE,
]
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.auth.middleware.LoginRequiredMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "brianslaw.middleware.PrivatePages",
]
ROOT_URLCONF = "brianslaw.urls"
WSGI_APPLICATION = "brianslaw.wsgi.application"
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "brianslaw.middleware.side",
            ]
        },
    }
]
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": os.environ.get("BRIANSLAW_DB") or BASE_DIR / f"{SIDE}.sqlite3",
    }
}
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 12}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
]
LOGIN_URL = "login"
LOGIN_REDIRECT_URL = "home"
LOGOUT_REDIRECT_URL = "login"

LANGUAGE_CODE = "en-us"
TIME_ZONE = "America/Los_Angeles"
USE_TZ = True
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Both sides run on localhost in the demo, so their cookies need different names.
SESSION_COOKIE_NAME = f"brianslaw_{SIDE}"
CSRF_COOKIE_NAME = f"brianslaw_{SIDE}_csrf"
SESSION_COOKIE_AGE = 60 * 60 * 8
SESSION_EXPIRE_AT_BROWSER_CLOSE = True
# Not "no-referrer": browsers then send "Origin: null" and every form is refused.
SECURE_REFERRER_POLICY = "same-origin"
if not DEBUG:
    SESSION_COOKIE_SECURE = CSRF_COOKIE_SECURE = True
    SECURE_SSL_REDIRECT = True
    SECURE_HSTS_SECONDS = 60 * 60 * 24 * 30
    if os.environ.get("BRIANSLAW_BEHIND_PROXY") == "1":
        SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

# NOMGR. The sandbox bank is pretend gold, for demo mode only. A real NOMGR bank
# (BriansBank, for example) plugs in as another class with the same three methods.
NOMGR_BRIDGE = os.environ.get("NOMGR_BRIDGE") or str(BASE_DIR.parent / "nomgr_bridge" / "nomgr_bridge")
NOMGR_BANK = os.environ.get("BRIANSLAW_BANK") or ("pay.bank.SandboxBank" if DEBUG else "")

# The network's profit cap, in percent of its costs. See docs/FRANCHISE.md.
PROFIT_CAP_PERCENT = 20
# How old a bar license check may be before it has to be done again.
LICENSE_CHECK_DAYS = 90
