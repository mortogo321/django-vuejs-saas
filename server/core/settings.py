"""The settings come from environment variables, or from the .env file in the main folder.

The README lists them.
"""

import os
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR.parent / ".env")


def env(name: str, default: str = "") -> str:
    """An empty variable counts as missing, like ${NAME:-default} in docker-compose.yml."""
    return os.environ.get(name) or default


def env_bool(name: str) -> bool:
    return env(name).lower() in {"1", "true", "yes", "on"}


# Only for work on the code, because its error pages show code and settings to everyone
DEBUG = env_bool("DEBUG")

# A proxy in front of nginx handles HTTPS
USE_HTTPS = env_bool("USE_HTTPS")

PUBLIC_HOSTS = [host.strip() for host in env("ALLOWED_HOSTS").split(",") if host.strip()]
# The health check of the container uses 127.0.0.1
ALLOWED_HOSTS = ["localhost", "127.0.0.1", *PUBLIC_HOSTS]

LOCAL_KEY = "django-insecure-only-for-localhost"
SECRET_KEY = env("DJANGO_SECRET_KEY", LOCAL_KEY)
if PUBLIC_HOSTS and SECRET_KEY == LOCAL_KEY:
    raise ImproperlyConfigured("ALLOWED_HOSTS makes the site public, so set DJANGO_SECRET_KEY too")

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "drf_spectacular",
    "drf_spectacular_sidecar",
    "accounts",
    "teams",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "core.urls"
WSGI_APPLICATION = "core.wsgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "HOST": env("POSTGRES_HOST", "localhost"),
        "PORT": env("POSTGRES_PORT", "5432"),
        "NAME": env("POSTGRES_DB", "saas"),
        "USER": env("POSTGRES_USER", "saas"),
        "PASSWORD": env("POSTGRES_PASSWORD", "saas"),
        "CONN_MAX_AGE": 60,
        "CONN_HEALTH_CHECKS": True,
    }
}

CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.redis.RedisCache",
        "LOCATION": env("REDIS_URL", "redis://localhost:6379/0"),
    }
}

# Reads the sessions from Redis, and keeps them in the database in case Redis loses them
SESSION_ENGINE = "django.contrib.sessions.backends.cached_db"

AUTH_USER_MODEL = "accounts.User"
AUTHENTICATION_BACKENDS = ["accounts.backends.LimitedBackend"]
PASSWORD_HASHERS = ["django.contrib.auth.hashers.Argon2PasswordHasher"]
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

TIME_ZONE = "UTC"

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"},
}

# A new endpoint needs a login, unless it says otherwise
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": ["rest_framework.authentication.SessionAuthentication"],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
    "DEFAULT_PARSER_CLASSES": ["rest_framework.parsers.JSONParser"],
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    # Each proxy adds the address it sees to X-Forwarded-For. Visitors can fake the ones before.
    "NUM_PROXIES": 2 if USE_HTTPS else 1,
}

SPECTACULAR_SETTINGS = {
    "TITLE": "Django Vue SaaS API",
    "VERSION": "0.3.0",
    "SERVE_INCLUDE_SCHEMA": False,
    # The files of the documentation page come from this server instead of a CDN
    "SWAGGER_UI_DIST": "SIDECAR",
    "SWAGGER_UI_FAVICON_HREF": "SIDECAR",
}

# The health check of the container uses HTTP
SECURE_REDIRECT_EXEMPT = [r"^api/health/$"]
if USE_HTTPS:
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SECURE_SSL_REDIRECT = True
    SECURE_HSTS_SECONDS = 31536000
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = True
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "root": {"handlers": ["console"], "level": env("LOG_LEVEL", "INFO")},
    # Without its own handlers, which send errors by email and show nothing in the log
    "loggers": {"django": {"handlers": [], "level": env("LOG_LEVEL", "INFO")}},
}
