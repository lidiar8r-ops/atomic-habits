"""Права доступа приложения habits."""

from rest_framework import permissions


class IsOwner(permissions.BasePermission):
    """Изменять и удалять привычку может только её создатель."""

    message = "Вы можете работать только со своими привычками."

    def has_object_permission(self, request, view, obj):
        return obj.user == request.user
