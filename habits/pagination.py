"""Пагинация списка привычек: по 5 на страницу (limit/offset)."""

from rest_framework.pagination import LimitOffsetPagination


class HabitPagination(LimitOffsetPagination):
    """Пагинация DRF в формате count / next / previous / results."""

    default_limit = 5
    max_limit = 100
