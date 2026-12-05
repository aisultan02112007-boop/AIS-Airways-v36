from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from django.contrib.auth.models import AbstractUser
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import F, Q

WEEKDAYS = [(1, "Пн"), (2, "Вт"), (3, "Ср"), (4, "Чт"), (5, "Пт"), (6, "Сб"), (7, "Вс")]
ROLES = [
    ("viewer", "Сотрудник справочной службы"),
    ("operator", "Оператор расписания"),
    ("admin", "Администратор"),
]
STATUSES = [
    ("scheduled", "По расписанию"),
    ("delayed", "Задержан"),
    ("cancelled", "Отменён"),
    ("departed", "Вылетел"),
]


class User(AbstractUser):
    """Пользователь: логин, хеш пароля, роль, признак активности (is_active)."""

    role = models.CharField("Роль", max_length=10, choices=ROLES, default="viewer")

    def save(self, *args, **kwargs):
        # Суперпользователь, созданный командой createsuperuser, получает роль администратора
        if self.pk is None and self.is_superuser:
            self.role = "admin"
        # Роль — главный источник прав: администратор имеет доступ к админ-панели
        self.is_staff = self.is_superuser = self.role == "admin"
        super().save(*args, **kwargs)

    def can_edit(self):
        return self.is_active and self.role in ("operator", "admin")

    def is_admin_role(self):
        return self.is_active and self.role == "admin"


class Airport(models.Model):
    code = models.CharField("Код", max_length=4, unique=True)
    name = models.CharField("Название", max_length=150)
    city = models.CharField("Город", max_length=80)
    timezone = models.CharField("Часовой пояс (IANA)", max_length=50, default="Asia/Almaty")

    class Meta:
        verbose_name = "Аэропорт"
        verbose_name_plural = "Аэропорты"
        ordering = ["code"]

    def clean(self):
        try:
            ZoneInfo(self.timezone)
        except (ZoneInfoNotFoundError, ValueError):
            raise ValidationError({"timezone": "Неизвестный часовой пояс, пример: Asia/Almaty"})

    def __str__(self):
        return f"{self.code} · {self.city}"


class Airline(models.Model):
    code = models.CharField("Код", max_length=3, unique=True)
    name = models.CharField("Наименование", max_length=100)

    class Meta:
        verbose_name = "Авиакомпания"
        verbose_name_plural = "Авиакомпании"
        ordering = ["code"]

    def __str__(self):
        return f"{self.code} · {self.name}"


class Flight(models.Model):
    airline = models.ForeignKey(Airline, on_delete=models.PROTECT, verbose_name="Авиакомпания")
    number = models.CharField("Номер", max_length=6)
    origin = models.ForeignKey(
        Airport, on_delete=models.PROTECT, related_name="departing_flights", verbose_name="Отправление"
    )
    destination = models.ForeignKey(
        Airport, on_delete=models.PROTECT, related_name="arriving_flights", verbose_name="Назначение"
    )
    weekdays = models.CharField("Дни недели", max_length=13, help_text="Числа от 1 до 7 через запятую")
    local_time = models.TimeField("Местное время вылета")
    active = models.BooleanField("Активен", default=True)

    class Meta:
        verbose_name = "Рейс"
        verbose_name_plural = "Рейсы"
        ordering = ["airline__code", "number"]
        indexes = [
            models.Index(fields=["active"], name="flight_active_idx"),
            models.Index(fields=["number"], name="flight_number_idx"),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["airline", "number"],
                name="unique_airline_number",
                violation_error_message="Такой рейс уже существует.",
            ),
            models.CheckConstraint(
                condition=~Q(origin=F("destination")),
                name="origin_differs_from_destination",
                violation_error_message="Аэропорты отправления и назначения должны различаться.",
            ),
        ]

    def weekday_list(self):
        return [int(x) for x in self.weekdays.split(",") if x.strip().isdigit()]

    def weekdays_display(self):
        names = dict(WEEKDAYS)
        return " ".join(names[d] for d in self.weekday_list() if d in names)

    def weekday_flags(self):
        """Для шаблона: [(название дня, выполняется ли рейс в этот день)]."""
        days = self.weekday_list()
        return [(name, n in days) for n, name in WEEKDAYS]

    @property
    def full_number(self):
        return f"{self.airline.code} {self.number}"

    def clean(self):
        days = self.weekday_list()
        if not days or any(d < 1 or d > 7 for d in days):
            raise ValidationError({"weekdays": "Нужен непустой набор дней от 1 до 7."})

    def __str__(self):
        return f"{self.full_number} {self.origin.code}→{self.destination.code}"


class Stop(models.Model):
    """Промежуточная посадка рейса."""

    flight = models.ForeignKey(Flight, on_delete=models.CASCADE, related_name="stops")
    airport = models.ForeignKey(Airport, on_delete=models.PROTECT, verbose_name="Аэропорт посадки")
    sequence_no = models.PositiveSmallIntegerField("Порядковый номер", validators=[MinValueValidator(1)])

    class Meta:
        verbose_name = "Промежуточная посадка"
        verbose_name_plural = "Промежуточные посадки"
        ordering = ["sequence_no"]
        constraints = [
            models.UniqueConstraint(
                fields=["flight", "sequence_no"],
                name="unique_stop_sequence",
                violation_error_message="Порядковый номер посадки должен быть уникален в рейсе.",
            ),
            models.UniqueConstraint(
                fields=["flight", "airport"],
                name="unique_stop_airport",
                violation_error_message="Этот аэропорт уже добавлен в промежуточные посадки.",
            ),
            models.CheckConstraint(condition=Q(sequence_no__gte=1), name="stop_sequence_positive"),
        ]

    def clean(self):
        if self.flight_id and self.airport_id:
            if self.airport_id in (self.flight.origin_id, self.flight.destination_id):
                raise ValidationError(
                    {"airport": "Аэропорт промежуточной посадки не должен совпадать с отправлением или назначением."}
                )

    def __str__(self):
        return f"{self.sequence_no}. {self.airport.code}"


class Departure(models.Model):
    """Вылет рейса на конкретную дату: цена и статус относятся к вылету."""

    flight = models.ForeignKey(Flight, on_delete=models.PROTECT, related_name="departures", verbose_name="Рейс")
    scheduled_at = models.DateTimeField("Плановое время вылета")
    price_kzt = models.DecimalField(
        "Цена, ₸", max_digits=10, decimal_places=2, validators=[MinValueValidator(0)]
    )
    status = models.CharField("Статус", max_length=10, choices=STATUSES, default="scheduled")

    class Meta:
        verbose_name = "Вылет"
        verbose_name_plural = "Вылеты"
        ordering = ["scheduled_at"]
        indexes = [
            models.Index(fields=["scheduled_at"], name="departure_scheduled_idx"),
            models.Index(fields=["status"], name="departure_status_idx"),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["flight", "scheduled_at"],
                name="unique_flight_departure",
                violation_error_message="Такой вылет уже существует.",
            ),
            models.CheckConstraint(condition=Q(price_kzt__gte=0), name="price_not_negative"),
        ]

    @property
    def local_dt(self):
        """Время вылета в часовом поясе аэропорта отправления."""
        return self.scheduled_at.astimezone(ZoneInfo(self.flight.origin.timezone))

    def clean(self):
        if self.scheduled_at and self.flight_id:
            check_weekday = True
            if self.pk:
                prev = Departure.objects.filter(pk=self.pk).values("flight_id", "scheduled_at").first()
                if prev and prev["flight_id"] == self.flight_id and prev["scheduled_at"] == self.scheduled_at:
                    check_weekday = False
            if check_weekday and self.local_dt.isoweekday() not in self.flight.weekday_list():
                raise ValidationError({"scheduled_at": "Рейс не выполняется в этот день недели."})

    def __str__(self):
        return f"{self.flight.full_number} {self.scheduled_at:%d.%m.%Y %H:%M}"


class AuditLog(models.Model):
    """Журнал действий: кто, когда и какую запись изменил."""

    user = models.ForeignKey(User, null=True, on_delete=models.SET_NULL, verbose_name="Пользователь")
    created_at = models.DateTimeField("Когда", auto_now_add=True)
    action = models.CharField("Действие", max_length=40)
    object_repr = models.CharField("Запись", max_length=200)

    class Meta:
        verbose_name = "Запись журнала"
        verbose_name_plural = "Журнал действий"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.created_at:%d.%m.%Y %H:%M} {self.user} {self.action} {self.object_repr}"


def write_log(user, action, obj):
    AuditLog.objects.create(user=user, action=action, object_repr=str(obj)[:200])
