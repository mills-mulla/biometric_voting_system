import os
import urllib.parse
from pathlib import Path
from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent


def env(key, default=None, required=False):
    value = os.environ.get(key, default)
    if required and value is None:
        raise ImproperlyConfigured(f"Environment variable '{key}' is required but not set.")
    return value


def env_bool(key, default=False):
    return env(key, str(default)).lower() in ('true', '1', 'yes')


def env_list(key, default=''):
    return [h.strip() for h in env(key, default).split(',') if h.strip()]


SECRET_KEY = env('SECRET_KEY', required=True)
DEBUG = env_bool('DEBUG', default=False)
ALLOWED_HOSTS = env_list('ALLOWED_HOSTS', default='localhost,127.0.0.1')

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'rest_framework',
    # Internal apps
    'core',
    'accounts',
    'elections',
    'voters',
    'biometrics',
    'voting',
    'audit',
    'api',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',  # serve static files via Gunicorn
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'bvs.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'bvs.wsgi.application'

# Database — accepts either DATABASE_URL (Render) or individual DB_* vars (local/Docker)
_database_url = env('DATABASE_URL')
if _database_url:
    _u = urllib.parse.urlparse(_database_url)
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.postgresql',
            'NAME': _u.path.lstrip('/'),
            'USER': _u.username,
            'PASSWORD': _u.password,
            'HOST': _u.hostname,
            'PORT': str(_u.port or 5432),
            'OPTIONS': {'connect_timeout': 10, 'sslmode': 'require'},
        }
    }
else:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.postgresql',
            'NAME': env('DB_NAME', 'bvs'),
            'USER': env('DB_USER', 'bvs_user'),
            'PASSWORD': env('DB_PASSWORD', required=True),
            'HOST': env('DB_HOST', 'db'),
            'PORT': env('DB_PORT', '5432'),
            'OPTIONS': {'connect_timeout': 10},
        }
    }

AUTH_USER_MODEL = 'accounts.User'

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'UTC'
USE_I18N = True
USE_TZ = True

STATIC_URL = '/static/'
STATICFILES_DIRS = [BASE_DIR / 'static']
STATIC_ROOT = BASE_DIR / 'staticfiles'
STATICFILES_STORAGE = 'whitenoise.storage.CompressedManifestStaticFilesStorage'

MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# Sessions — short TTL, invalidated after vote
SESSION_COOKIE_AGE = 900          # 15 minutes
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = 'Lax'
SESSION_COOKIE_SECURE = not DEBUG  # HTTPS only in production

# Security headers (active in production)
SECURE_BROWSER_XSS_FILTER = True
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = 'DENY'
if not DEBUG:
    # Render terminates TLS at the edge and handles HTTPS redirect itself.
    # Setting SECURE_SSL_REDIRECT=True here causes redirect loops.
    SECURE_SSL_REDIRECT = False
    SECURE_HSTS_SECONDS = 31536000
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = True
    CSRF_COOKIE_SECURE = True
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
    CSRF_TRUSTED_ORIGINS = [
        'https://' + h if not h.startswith('.') else 'https://*' + h
        for h in ALLOWED_HOSTS
    ]

# Celery — REDIS_URL is provided by Render's Redis service
CELERY_BROKER_URL = env('REDIS_URL', 'redis://redis:6379/0')
CELERY_RESULT_BACKEND = env('REDIS_URL', 'redis://redis:6379/0')
CELERY_BROKER_USE_SSL = {'ssl_cert_reqs': 'required'} if env('REDIS_URL', '').startswith('rediss://') else {}
CELERY_TASK_SERIALIZER = 'json'

# Biometric
BIOMETRIC_ENCRYPTION_KEY = env('BIOMETRIC_ENCRYPTION_KEY')
FACE_SIMILARITY_THRESHOLD = 0.6   # cosine similarity — tune after testing
FACE_DEDUP_THRESHOLD = 0.5        # stricter threshold for deduplication at registration
LIVENESS_CHALLENGE_TTL = 60       # seconds a liveness challenge stays valid

# DRF
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework.authentication.SessionAuthentication',
    ],
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticated',
    ],
    'DEFAULT_THROTTLE_CLASSES': [
        'rest_framework.throttling.AnonRateThrottle',
        'rest_framework.throttling.UserRateThrottle',
    ],
    'DEFAULT_THROTTLE_RATES': {
        'anon': '20/minute',
        'user': '60/minute',
    },
}

# Organization
ORG_NAME = env('ORG_NAME', 'My Organization')
