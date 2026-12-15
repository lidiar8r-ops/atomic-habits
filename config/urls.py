"""Корневая конфигурация маршрутов проекта."""

from django.contrib import admin
from django.urls import include, path
from django.views.generic import RedirectView
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularRedocView,
    SpectacularSwaggerView,
)
from rest_framework.permissions import AllowAny

# Документация API открыта без авторизации — она нужна фронтенду
urlpatterns = [
    # Корень ведёт на документацию API
    path("", RedirectView.as_view(url="/api/docs/", permanent=False)),
    path("admin/", admin.site.urls),
    path("api/", include("users.urls")),
    path("api/", include("habits.urls")),
    # Схема OpenAPI 3, Swagger UI и ReDoc (drf-spectacular)
    path(
        "api/schema/",
        SpectacularAPIView.as_view(permission_classes=(AllowAny,)),
        name="schema",
    ),
    path(
        "api/docs/",
        SpectacularSwaggerView.as_view(
            url_name="schema", permission_classes=(AllowAny,)
        ),
        name="swagger-ui",
    ),
    path(
        "api/redoc/",
        SpectacularRedocView.as_view(
            url_name="schema", permission_classes=(AllowAny,)
        ),
        name="redoc",
    ),
]
