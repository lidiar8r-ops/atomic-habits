"""Контроллеры приложения users."""

from drf_spectacular.utils import extend_schema
from rest_framework import generics, permissions, status
from rest_framework.response import Response

from .serializers import UserRegistrationSerializer, UserSerializer


class RegisterView(generics.CreateAPIView):
    """Регистрация нового пользователя.

    Доступна без авторизации.
    """

    queryset = None
    serializer_class = UserRegistrationSerializer
    permission_classes = (permissions.AllowAny,)

    @extend_schema(
        summary="Регистрация пользователя",
        description=(
            "Создаёт пользователя по email и паролю. Telegram ID "
            "необязателен: без него напоминания в Telegram не приходят."
        ),
        request=UserRegistrationSerializer,
        responses={201: UserSerializer},
    )
    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(
            UserSerializer(user).data, status=status.HTTP_201_CREATED
        )
