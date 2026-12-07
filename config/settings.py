"""
Django settings for AI School Intelligence – multi-tenant SaaS platform.
"""
from pathlib import Path
import os

BASE_DIR = Path(__file__).resolve().parent.parent


def _env_bool(name, default=False):
    v = os.environ.get(name, "").lower()
    if not v:
        return default
    return v in ("1", "true", "yes", "on")


# --- Core ---
SECRET_KEY = os.environ.get(
    "DJANGO_SECRET_KEY",
    "dev-insecure-key-change-in-production-9f3c2a8b7e1d4f6a",
)
DEBUG = _env_bool("DJANGO_DEBUG", True)

# In production, set DJANGO_ALLOWED_HOSTS=example.com,api.example.com
_allowed = os.environ.get("DJANGO_ALLOWED_HOSTS", "*")
ALLOWED_HOSTS = [h.strip() for h in _allowed.split(",")]

# --- Security hardening (auto-on in production) ---
_env_is_prod = not DEBUG
SESSION_COOKIE_SECURE = _env_is_prod
CSRF_COOKIE_SECURE = _env_is_prod
SESSION_COOKIE_HTTPONLY = True
CSRF_COOKIE_HTTPONLY = True
SECURE_BROWSER_XSS_FILTER = True
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"
SECURE_HSTS_SECONDS = int(os.environ.get("DJANGO_HSTS_SECONDS", "31536000")) if _env_is_prod else 0
SECURE_HSTS_INCLUDE_SUBDOMAINS = _env_is_prod
SECURE_HSTS_PRELOAD = _env_is_prod
SECURE_SSL_REDIRECT = _env_is_prod
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

# Detect optional deps (graceful fallback if not installed)
try:
    import whitenoise.middleware  # noqa: F401
    _HAS_WHITENOISE = True
except ImportError:
    _HAS_WHITENOISE = False

try:
    import dj_database_url  # noqa: F401
    _HAS_DJ_DATABASE_URL = True
except ImportError:
    _HAS_DJ_DATABASE_URL = False

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.humanize",
    "rest_framework",
    "django_filters",
    # Local apps
    "tenants",
    "users",
    "students",
    "academics",
    "attendance",
    "fees",
    "staff",
    "payroll",
    "admissions",
    "transport",
    "safety",
    "dashboard",
    "ai_assistant",
    "saas_admin",
    "notifications",
    "reports",
    "library",
    "documents",
    # Production-grade modules (sections 18-43)
    "lms",
    "lab",
    "canteen",
    "hostel",
    "procurement",
    "accounting",
    "compliance",
    "surveys",
    "website",
    "gps_tracking",
    "biometric",
    "edge_ai",
    "predictive_analytics",
    "api_platform",
    "async_tasks",
    "rag_ai",
    "mobile_api",
    "extras",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware" if _HAS_WHITENOISE else "django.middleware.common.CommonMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "users.middleware.TenantMiddleware",
    "users.middleware.RoleContextMiddleware",
]
# Drop duplicate CommonMiddleware that may have been inserted above when whitenoise is missing
if not _HAS_WHITENOISE:
    MIDDLEWARE = [m for i, m in enumerate(MIDDLEWARE) if not (m == "django.middleware.common.CommonMiddleware" and i > 1)]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "users.context_processors.user_role_context",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

# --- Database: SQLite for dev, PostgreSQL via env for prod ---
_db_url = os.environ.get("DATABASE_URL", "")
# Only honour DATABASE_URL if it looks like a real connection string (postgres, mysql, etc.)
# AND dj_database_url is installed. We skip file:// or empty values and use local SQLite instead.
if _db_url and (_db_url.startswith("postgres") or _db_url.startswith("mysql")) and _HAS_DJ_DATABASE_URL:
    DATABASES = {"default": dj_database_url.parse(_db_url)}
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        }
    }

# --- Cache: Redis in prod, local-memory in dev ---
if os.environ.get("REDIS_URL"):
    CACHES = {
        "default": {
            "BACKEND": "django.core.cache.backends.redis.RedisCache",
            "LOCATION": os.environ["REDIS_URL"],
        }
    }
else:
    CACHES = {
        "default": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
            "LOCATION": "ai-school-intelligence",
        }
    }

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

AUTH_USER_MODEL = "users.User"

LANGUAGE_CODE = "en-us"
TIME_ZONE = "Asia/Kolkata"
USE_I18N = True
USE_TZ = True

STATIC_URL = "/static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"
# Whitenoise for production static file serving (graceful fallback if not installed)
if _env_is_prod and _HAS_WHITENOISE:
    STATICFILES_STORAGE = "whitenoise.storage.CompressedManifestStaticFilesStorage"
else:
    STATICFILES_STORAGE = "django.contrib.staticfiles.storage.StaticFilesStorage"

MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Session security
SESSION_COOKIE_AGE = 8 * 60 * 60  # 8 hours
LOGIN_REDIRECT_URL = "/"
LOGOUT_REDIRECT_URL = "/login/"

# Tailwind via CDN — no build step needed
TAILWIND_CDN = "https://cdn.tailwindcss.com"

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework.authentication.SessionAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],
}

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {
        "console": {"class": "logging.StreamHandler"},
    },
    "loggers": {
        "django": {"handlers": ["console"], "level": "INFO"},
    },
}
