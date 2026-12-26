import json
import logging
import time
from django.conf import settings
from django.http import JsonResponse
from jwt import InvalidTokenError, PyJWKClient, decode

logger = logging.getLogger('lab.probes')
_jwks_client = None


def _get_jwks_client() -> PyJWKClient:
    global _jwks_client
    if _jwks_client is None:
        # En lab usa JWKS por auth_net; ajusta cache_keys o TTL según tus pruebas
        _jwks_client = PyJWKClient(settings.KEYCLOAK_JWKS_URL, lifespan=300)
    return _jwks_client


def _log_event(request, route: str, status: int, auth_mode: str, detail: str, subject: str | None = None):
    payload = {
        'ts': int(time.time()),
        'request_id': request.headers.get('x-request-id'),
        'route': route,
        'auth_mode': auth_mode,
        'status': status,
        'subject': subject,
        'detail': detail,
    }
    logger.info(json.dumps(payload))


def healthz(request):
    return JsonResponse({'status': 'ok'}, status=200)


def gw_probe(request):
    # Escenario A: Envoy ya validó el JWT en /api/gw/*
    forwarded_payload = request.headers.get('x-jwt-payload')
    spoofed_user = request.headers.get('x-auth-user')
    _log_event(
        request,
        route='/api/gw/probe',
        status=200,
        auth_mode='envoy_jwt_authn',
        detail='gateway_validated',
        subject=None,
    )
    return JsonResponse(
        {
            'mode': 'gateway_validated',
            'has_jwt_payload_header': bool(forwarded_payload),
            'spoofed_user_header_present': bool(spoofed_user),
        },
        status=200,
    )


def rs_probe(request):
    # Escenario B: pass-through, Django verifica firma, iss, aud y exp
    auth_header = request.headers.get('Authorization', '')
    if not auth_header.startswith('Bearer '):
        _log_event(request, '/api/rs/probe', 401, 'django_jwks', 'missing_bearer')
        return JsonResponse({'error': 'missing_bearer_token'}, status=401)

    token = auth_header.split(' ', 1)[1].strip()
    try:
        signing_key = _get_jwks_client().get_signing_key_from_jwt(token)
        claims = decode(
            token,
            signing_key.key,
            algorithms=['RS256'],
            audience=settings.KEYCLOAK_AUDIENCE,
            issuer=settings.KEYCLOAK_ISSUER,
            options={'require': ['exp', 'iss', 'aud']},
        )
    except InvalidTokenError as exc:
        _log_event(request, '/api/rs/probe', 401, 'django_jwks', f'invalid_token:{type(exc).__name__}')
        return JsonResponse({'error': 'invalid_token'}, status=401)
    except Exception as exc:
        _log_event(request, '/api/rs/probe', 503, 'django_jwks', f'jwks_error:{type(exc).__name__}')
        return JsonResponse({'error': 'jwks_unavailable'}, status=503)

    sub = claims.get('sub')
    _log_event(request, '/api/rs/probe', 200, 'django_jwks', 'token_valid', subject=sub)
    return JsonResponse(
        {
            'mode': 'resource_server_validated',
            'sub': sub,
            'azp': claims.get('azp'),
        },
        status=200,
    )
