"""
إعدادات خدمة الدفع بالكريبتو - كل القيم المهمة بتتقري من متغيرات البيئة (.env)
"""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

# تحميل .env لو موجود (من غير مكتبات إضافية)
_env_file = BASE_DIR / ".env"
if _env_file.exists():
    for _line in _env_file.read_text(encoding="utf-8").splitlines():
        _line = _line.strip()
        if _line and not _line.startswith("#") and "=" in _line:
            _k, _v = _line.split("=", 1)
            os.environ.setdefault(_k.strip(), _v.strip())

SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "change-me-in-production")
CSRF_TRUSTED_ORIGINS = [o for o in os.environ.get("CSRF_TRUSTED_ORIGINS", "").split(",") if o]
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
DEBUG = os.environ.get("DEBUG", "false").lower() == "true"
ALLOWED_HOSTS = [h.strip() for h in os.environ.get("ALLOWED_HOSTS", "*").split(",") if h.strip()]

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "payments",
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

ROOT_URLCONF = "config.urls"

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

WSGI_APPLICATION = "config.wsgi.application"

# قاعدة البيانات: SQLite افتراضياً (كافية للخدمة دى)، ولو عندك PostgreSQL حط DATABASE_URL
# بصيغة postgres://user:pass@host:5432/dbname
DATABASE_URL = os.environ.get("DATABASE_URL", "")
if DATABASE_URL.startswith("postgres"):
    from urllib.parse import urlparse, unquote, parse_qs
    _u = urlparse(DATABASE_URL)
    _opts = {}
    _q = parse_qs(_u.query)
    if _q.get("sslmode"):
        _opts["sslmode"] = _q["sslmode"][0]
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "USER": unquote(_u.username or ""),
            "PASSWORD": unquote(_u.password or ""),
            "HOST": _u.hostname,
            "PORT": str(_u.port or 5432),
            "NAME": _u.path.lstrip("/"),
            "CONN_MAX_AGE": 0,
            "OPTIONS": _opts,
        }
    }
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        }
    }

LANGUAGE_CODE = "ar"
TIME_ZONE = "Africa/Cairo"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# ======== إعدادات البوابة (من .env) ========
CRYPTO_PAY = {
    "RECEIVING_ADDRESS": os.environ.get("RECEIVING_ADDRESS", "TFLt1hPiinTETF6oaB7DjfHxruBrJrdeeN"),
    "USDT_CONTRACT": os.environ.get("USDT_CONTRACT", "TR7NHqjeKQxGTCi8q8ZY54pL8otSzgjLj6t"),
    "TOKEN": os.environ.get("TOKEN", "USDT"),
    "NETWORK": os.environ.get("NETWORK", "TRC20"),
    "STORE_NAME": os.environ.get("STORE_NAME", "متجرنا"),
    "PAYMENT_WINDOW_MINUTES": int(os.environ.get("PAYMENT_WINDOW_MINUTES", "60")),
    "API_KEY": os.environ.get("PAY_API_KEY", "change-me"),
    "CRON_SECRET": os.environ.get("CRON_SECRET", "change-me-too"),
    "BASE_URL": os.environ.get("BASE_URL") or (("https://" + os.environ["RENDER_EXTERNAL_HOSTNAME"]) if os.environ.get("RENDER_EXTERNAL_HOSTNAME") else "http://127.0.0.1:8000"),
    "TRONGRID_API_KEY": os.environ.get("TRONGRID_API_KEY", ""),
    "MIN_CHECK_INTERVAL_SECONDS": int(os.environ.get("MIN_CHECK_INTERVAL_SECONDS", "20")),
}
