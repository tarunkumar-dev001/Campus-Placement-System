from pathlib import Path
import os
from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent

DEBUG = os.environ.get("DJANGO_DEBUG", "true").lower() == "true"
PUBLIC_DEMO_MODE = os.environ.get("PUBLIC_DEMO_MODE", "false").lower() == "true"
SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY")
if not SECRET_KEY:
    if not DEBUG:
        raise ImproperlyConfigured("DJANGO_SECRET_KEY must be configured when DJANGO_DEBUG is false.")
    SECRET_KEY = "django-insecure-local-development-only-change-before-deploying"

allowed_hosts_setting = os.environ.get("DJANGO_ALLOWED_HOSTS")
ALLOWED_HOSTS = [
    host.strip()
    for host in (allowed_hosts_setting or "").split(",")
    if host.strip()
]
if DEBUG and not allowed_hosts_setting:
    ALLOWED_HOSTS = ["localhost", "127.0.0.1"]

cors_origins_setting = os.environ.get("CORS_ALLOWED_ORIGINS")
CORS_ALLOWED_ORIGINS = [
    origin.strip()
    for origin in (cors_origins_setting or "").split(",")
    if origin.strip()
]
if DEBUG and not cors_origins_setting:
    CORS_ALLOWED_ORIGINS = ["http://localhost:5173", "http://127.0.0.1:5173"]

csrf_origins_setting = os.environ.get("CSRF_TRUSTED_ORIGINS")
CSRF_TRUSTED_ORIGINS = [
    origin.strip()
    for origin in (csrf_origins_setting or "").split(",")
    if origin.strip()
]

DATABASE_URL = os.environ.get("DATABASE_URL")
SUPABASE_STORAGE_BUCKET = os.environ.get("SUPABASE_S3_BUCKET")
SUPABASE_STORAGE_ENDPOINT = os.environ.get("SUPABASE_S3_ENDPOINT_URL")
SUPABASE_STORAGE_REGION = os.environ.get("SUPABASE_S3_REGION")
SUPABASE_STORAGE_ACCESS_KEY = os.environ.get("SUPABASE_S3_ACCESS_KEY_ID")
SUPABASE_STORAGE_SECRET_KEY = os.environ.get("SUPABASE_S3_SECRET_ACCESS_KEY")
USE_S3_STORAGE = not DEBUG and not PUBLIC_DEMO_MODE

if not DEBUG:
    required_production_settings = {
        "DJANGO_SECRET_KEY": SECRET_KEY,
        "DJANGO_ALLOWED_HOSTS": allowed_hosts_setting,
        "CORS_ALLOWED_ORIGINS": cors_origins_setting,
        "CSRF_TRUSTED_ORIGINS": csrf_origins_setting,
        "DATABASE_URL": DATABASE_URL,
    }
    if USE_S3_STORAGE:
        required_production_settings.update(
            {
                "SUPABASE_S3_BUCKET": SUPABASE_STORAGE_BUCKET,
                "SUPABASE_S3_ENDPOINT_URL": SUPABASE_STORAGE_ENDPOINT,
                "SUPABASE_S3_REGION": SUPABASE_STORAGE_REGION,
                "SUPABASE_S3_ACCESS_KEY_ID": SUPABASE_STORAGE_ACCESS_KEY,
                "SUPABASE_S3_SECRET_ACCESS_KEY": SUPABASE_STORAGE_SECRET_KEY,
            }
        )
    missing_settings = [
        name for name, value in required_production_settings.items() if not value
    ]
    if missing_settings:
        raise ImproperlyConfigured(
            "Production configuration is incomplete: "
            + ", ".join(missing_settings)
        )
    if not ALLOWED_HOSTS or not CORS_ALLOWED_ORIGINS or not CSRF_TRUSTED_ORIGINS:
        raise ImproperlyConfigured(
            "Production host, CORS, and CSRF origin lists must not be empty."
        )
if PUBLIC_DEMO_MODE and DEBUG:
    raise ImproperlyConfigured("PUBLIC_DEMO_MODE cannot run with DEBUG enabled.")


# Application definition

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "rest_framework_simplejwt",
    "corsheaders",
    "core",
    "ml_engine",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]
if not DEBUG:
    MIDDLEWARE.insert(1, "whitenoise.middleware.WhiteNoiseMiddleware")

ROOT_URLCONF = "smart_placement.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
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

WSGI_APPLICATION = "smart_placement.wsgi.application"


if DATABASE_URL:
    import dj_database_url

    DATABASES = {
        "default": dj_database_url.config(
            default=DATABASE_URL,
            conn_max_age=60,
            ssl_require=not DEBUG,
        )
    }
elif DEBUG:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        }
    }
else:
    raise ImproperlyConfigured("DATABASE_URL is required when DJANGO_DEBUG is false.")


# Password validation
# https://docs.djangoproject.com/en/6.0/ref/settings/#auth-password-validators

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.CommonPasswordValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.NumericPasswordValidator",
    },
]


# Internationalization
# https://docs.djangoproject.com/en/6.0/topics/i18n/

LANGUAGE_CODE = "en-us"

TIME_ZONE = "UTC"

USE_I18N = True

USE_TZ = True


STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"

STORAGES = {
    "default": {
        "BACKEND": (
            "storages.backends.s3.S3Storage"
            if USE_S3_STORAGE
            else "django.core.files.storage.FileSystemStorage"
        ),
    },
    "staticfiles": {
        "BACKEND": (
            "whitenoise.storage.CompressedManifestStaticFilesStorage"
            if not DEBUG
            else "django.contrib.staticfiles.storage.StaticFilesStorage"
        ),
    },
}

if USE_S3_STORAGE:
    AWS_ACCESS_KEY_ID = SUPABASE_STORAGE_ACCESS_KEY
    AWS_SECRET_ACCESS_KEY = SUPABASE_STORAGE_SECRET_KEY
    AWS_STORAGE_BUCKET_NAME = SUPABASE_STORAGE_BUCKET
    AWS_S3_ENDPOINT_URL = SUPABASE_STORAGE_ENDPOINT
    AWS_S3_REGION_NAME = SUPABASE_STORAGE_REGION
    AWS_S3_ADDRESSING_STYLE = "path"
    AWS_S3_SIGNATURE_VERSION = "s3v4"
    AWS_DEFAULT_ACL = None
    AWS_QUERYSTRING_AUTH = True
    AWS_S3_FILE_OVERWRITE = False

SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_SSL_REDIRECT = not DEBUG
SESSION_COOKIE_SECURE = not DEBUG
CSRF_COOKIE_SECURE = not DEBUG
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "same-origin"
SECURE_HSTS_SECONDS = 31_536_000 if not DEBUG else 0
SECURE_HSTS_INCLUDE_SUBDOMAINS = not DEBUG

AUTH_USER_MODEL = 'core.User'
DEFAULT_AUTO_FIELD = "django.db.models.AutoField"

REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': (
        'rest_framework_simplejwt.authentication.JWTAuthentication',
    ),
    'DEFAULT_PAGINATION_CLASS': 'core.pagination.DefaultPagination',
    'PAGE_SIZE': 20,
    'DEFAULT_THROTTLE_RATES': {
        'login': '10/minute',
        'registration': '5/hour',
    },
}

if PUBLIC_DEMO_MODE and not DATABASE_URL:
    raise ImproperlyConfigured("The public demo must use its dedicated PostgreSQL database.")
if PUBLIC_DEMO_MODE and not DATABASE_URL.lower().startswith(("postgres://", "postgresql://")):
    raise ImproperlyConfigured("PUBLIC_DEMO_MODE requires a PostgreSQL DATABASE_URL.")
