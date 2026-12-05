from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import Airline, Airport, AuditLog, Departure, Flight, Stop, User, write_log


class AuditedAdmin(admin.ModelAdmin):
    """Записывает в журнал все изменения, сделанные через админ-панель."""

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        write_log(request.user, "изменение (админ)" if change else "создание (админ)", obj)

    def delete_model(self, request, obj):
        write_log(request.user, "удаление (админ)", obj)
        super().delete_model(request, obj)


@admin.register(User)
class AirportUserAdmin(UserAdmin):
    list_display = ("username", "role", "is_active")
    list_filter = ("role", "is_active")
    fieldsets = UserAdmin.fieldsets + (("Роль в системе", {"fields": ("role",)}),)
    add_fieldsets = UserAdmin.add_fieldsets + (("Роль в системе", {"fields": ("role",)}),)

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        write_log(request.user, "изменение пользователя" if change else "создание пользователя", obj)

    def delete_model(self, request, obj):
        write_log(request.user, "удаление пользователя", obj)
        super().delete_model(request, obj)


@admin.register(Airport)
class AirportAdmin(AuditedAdmin):
    list_display = ("code", "name", "city", "timezone")
    search_fields = ("code", "name", "city")


@admin.register(Airline)
class AirlineAdmin(AuditedAdmin):
    list_display = ("code", "name")
    search_fields = ("code", "name")


class StopInline(admin.TabularInline):
    model = Stop
    extra = 1


@admin.action(description="Перевести выбранные рейсы в архив")
def archive_flights(modeladmin, request, queryset):
    for flight in queryset:
        flight.active = False
        flight.save()
        write_log(request.user, "архивирование (админ)", flight)


@admin.register(Flight)
class FlightAdmin(AuditedAdmin):
    list_display = ("__str__", "weekdays_display", "local_time", "active")
    list_filter = ("active", "airline", "origin", "destination")
    search_fields = ("number", "airline__code")
    inlines = [StopInline]
    actions = [archive_flights]


@admin.register(Departure)
class DepartureAdmin(AuditedAdmin):
    list_display = ("flight", "scheduled_at", "price_kzt", "status")
    list_filter = ("status", "flight__airline", "flight__origin", "flight__destination")
    search_fields = ("flight__number", "flight__airline__code")
    date_hierarchy = "scheduled_at"


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ("created_at", "user", "action", "object_repr")
    list_filter = ("action", "user")
    search_fields = ("object_repr",)

    # Журнал только для чтения
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
