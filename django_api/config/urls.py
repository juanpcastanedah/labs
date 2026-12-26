from django.urls import path
from config import probes

urlpatterns = [
    path("healthz", probes.healthz),
    path("api/gw/probe", probes.gw_probe),
    path("api/rs/probe", probes.rs_probe),
]
