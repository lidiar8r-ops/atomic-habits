from django.contrib import admin

from .models import Habit


@admin.register(Habit)
class HabitAdmin(admin.ModelAdmin):
    """Админка привычек."""

    list_display = (
        "id",
        "user",
        "action",
        "time",
        "periodicity",
        "is_pleasant",
        "is_public",
        "last_sent",
    )
    list_filter = ("is_pleasant", "is_public")
    search_fields = ("user__email", "action", "place")
    list_select_related = ("user", "linked_habit")
