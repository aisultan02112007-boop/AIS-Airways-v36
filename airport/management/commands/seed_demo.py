"""Заполнение базы учебными данными: python manage.py seed_demo [--count 10000]"""
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from django.core.management.base import BaseCommand

from airport.models import Airline, Airport, Departure, Flight, Stop, User

AIRPORTS = [
    ("ALA", "Международный аэропорт Алматы", "Алматы"),
    ("NQZ", "Международный аэропорт Астана", "Астана"),
    ("KGF", "Аэропорт Сары-Арка", "Караганда"),
    ("SCO", "Международный аэропорт Актау", "Актау"),
    ("CIT", "Международный аэропорт Шымкент", "Шымкент"),
    ("AKX", "Аэропорт Актобе", "Актобе"),
]
AIRLINES = [("KC", "Air Astana"), ("DV", "SCAT Airlines"), ("FS", "FlyArystan")]
# (авиакомпания, номер, откуда, куда, дни, время, цена, посадки)
FLIGHTS = [
    ("KC", "901", "NQZ", "ALA", "1,2,3,4,5,6,7", time(7, 30), 18500, []),
    ("KC", "902", "ALA", "NQZ", "1,2,3,4,5,6,7", time(10, 15), 18500, []),
    ("DV", "805", "KGF", "ALA", "1,3,5", time(8, 40), 14900, ["NQZ"]),
    ("FS", "120", "ALA", "SCO", "2,4,6,7", time(6, 50), 12900, []),
    ("KC", "755", "SCO", "ALA", "1,4,6", time(13, 20), 21500, ["AKX", "KGF"]),
]
USERS = [("admin", "admin", "admin12345"), ("operator", "operator", "operator12345"), ("viewer", "viewer", "viewer12345")]


class Command(BaseCommand):
    help = "Создаёт учебные аэропорты, рейсы, вылеты и пользователей"

    def add_arguments(self, parser):
        parser.add_argument(
            "--count",
            type=int,
            default=0,
            help="Сгенерировать заданное количество вылетов (например, 10000 для нагрузочной проверки)",
        )

    def handle(self, *args, **options):
        for code, name, city in AIRPORTS:
            Airport.objects.get_or_create(code=code, defaults={"name": name, "city": city})
        for code, name in AIRLINES:
            Airline.objects.get_or_create(code=code, defaults={"name": name})

        today = date.today()
        flights_created = []
        for al, num, o, d, days, t, price, stops in FLIGHTS:
            origin = Airport.objects.get(code=o)
            flight, created = Flight.objects.get_or_create(
                airline=Airline.objects.get(code=al), number=num,
                defaults={"origin": origin, "destination": Airport.objects.get(code=d),
                          "weekdays": days, "local_time": t},
            )
            if created:
                for n, code in enumerate(stops, start=1):
                    Stop.objects.create(flight=flight, airport=Airport.objects.get(code=code), sequence_no=n)
            flights_created.append((flight, origin, t, price))

            tz = ZoneInfo(origin.timezone)
            for i in range(30):
                day = today + timedelta(days=i)
                if day.isoweekday() in flight.weekday_list():
                    Departure.objects.get_or_create(
                        flight=flight, scheduled_at=datetime.combine(day, t, tzinfo=tz),
                        defaults={"price_kzt": price + (i % 3) * 1500},
                    )

        target_count = options["count"]
        if target_count > 0:
            existing = Departure.objects.count()
            to_create = []
            # Генерируем дополнительные ежедневные рейсы и вылеты до достижения target_count
            airports = list(Airport.objects.all())
            airlines = list(Airline.objects.all())
            extra_flights = []
            for idx in range(20):
                o_ap = airports[idx % len(airports)]
                d_ap = airports[(idx + 1) % len(airports)]
                al = airlines[idx % len(airlines)]
                fl, _ = Flight.objects.get_or_create(
                    airline=al,
                    number=str(500 + idx),
                    defaults={
                        "origin": o_ap,
                        "destination": d_ap,
                        "weekdays": "1,2,3,4,5,6,7",
                        "local_time": time((6 + idx) % 24, 15),
                    },
                )
                extra_flights.append(fl)

            day_offset = 40
            while existing + len(to_create) < target_count:
                day = today + timedelta(days=day_offset)
                for fl in extra_flights:
                    if existing + len(to_create) >= target_count:
                        break
                    tz = ZoneInfo(fl.origin.timezone)
                    dt = datetime.combine(day, fl.local_time, tzinfo=tz)
                    if not Departure.objects.filter(flight=fl, scheduled_at=dt).exists():
                        to_create.append(
                            Departure(flight=fl, scheduled_at=dt, price_kzt=15000 + (day_offset % 5) * 1000)
                        )
                day_offset += 1
            if to_create:
                Departure.objects.bulk_create(to_create, ignore_conflicts=True)

        for username, role, password in USERS:
            if not User.objects.filter(username=username).exists():
                User.objects.create_user(username=username, password=password, role=role)
        self.stdout.write(
            self.style.SUCCESS(
                f"Готово (вылетов в БД: {Departure.objects.count()}). "
                "Пользователи: admin / operator / viewer (пароли в README)"
            )
        )
