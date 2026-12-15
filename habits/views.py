"""Контроллеры приложения habits."""

from drf_spectacular.utils import extend_schema
from rest_framework import permissions, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from .models import Habit
from .pagination import HabitPagination
from .permissions import IsOwner
from .serializers import HabitSerializer


class HabitViewSet(viewsets.ModelViewSet):
    """CRUD привычек текущего пользователя и список публичных привычек."""

    queryset = Habit.objects.all()
    serializer_class = HabitSerializer
    permission_classes = (permissions.IsAuthenticated, IsOwner)
    pagination_class = HabitPagination

    def get_queryset(self):
        queryset = Habit.objects.select_related("user", "linked_habit")
        # Запросы генератора схемы не имеют пользователя
        if getattr(self, "swagger_fake_view", False):
            return queryset.none()
        if self.action == "public":
            # Чужие публичные привычки — только для чтения
            return queryset.filter(is_public=True)
        return queryset.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    @extend_schema(
        summary="Список публичных привычек",
        description=(
            "Возвращает публичные привычки всех пользователей. "
            "Редактировать и удалять их нельзя."
        ),
        responses=HabitSerializer(many=True),
    )
    @action(
        detail=False,
        methods=("get",),
        permission_classes=(permissions.IsAuthenticated,),
    )
    def public(self, request):
        queryset = self.get_queryset()
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)
