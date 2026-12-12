import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
SECRET_KEY = "local-prototype-only"
DEBUG = True
ALLOWED_HOSTS = ["localhost", "127.0.0.1", "testserver"]
ROOT_URLCONF = "core.urls"
INSTALLED_APPS = ["django.contrib.staticfiles", "django_htmx", "core"]
MIDDLEWARE = ["django.middleware.common.CommonMiddleware", "django.middleware.csrf.CsrfViewMiddleware"]
TEMPLATES = [{"BACKEND": "django.template.backends.django.DjangoTemplates", "APP_DIRS": True,
              "OPTIONS": {"context_processors": ["django.template.context_processors.request"]}}]
DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": BASE_DIR / "demo.sqlite3"}}
if os.getenv("PGHOST"):
    DATABASES["default"] = {"ENGINE": "django.db.backends.postgresql", "NAME": "erp", "USER": "erp",
                            "HOST": os.environ["PGHOST"], "PASSWORD": os.environ["PGPASSWORD"]}
STATIC_URL = "/static/"
LANGUAGE_CODE = "tr"
TIME_ZONE = "Europe/Istanbul"
USE_TZ = True
DEFAULT_AUTO_FIELD = "django.db.models.AutoField"

MEDIA_ROOT = BASE_DIR / "media"
