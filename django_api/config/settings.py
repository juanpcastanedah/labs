import os
from pathlib import Path
from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent


def env_required(name: str) -> str:
    value = os.environ.get(name, '').strip()
    if not value:
        raise ImproperlyConfigured(f'Missing required environment variable: {name}')
    return value


def env_csv_required(name: str) -> list[str]:
    items = [item.strip() for item in env_required(name).split(',') if item.strip()]
    if not items:
        raise ImproperlyConfigured(f'Environment variable {name} must contain at least one host')
    return items


SECRET_KEY = env_required('DJANGO_SECRET_KEY')
ALLOWED_HOSTS = env_csv_required('DJANGO_ALLOWED_HOSTS')


# Validación OIDC / Keycloak para /api/rs/*
KEYCLOAK_ISSUER = env_required('KEYCLOAK_ISSUER')
KEYCLOAK_JWKS_URL = env_required('KEYCLOAK_JWKS_URL')
KEYCLOAK_AUDIENCE = env_required('KEYCLOAK_AUDIENCE')


ROOT_URLCONF = 'config.urls'
WSGI_APPLICATION = 'config.wsgi.application'


LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
        },
    },
    'root': {
        'handlers': ['console'],
        'level': os.environ.get('DJANGO_LOG_LEVEL', 'INFO'),
    },
}
