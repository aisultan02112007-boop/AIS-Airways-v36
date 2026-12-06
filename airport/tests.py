"""Приёмочные сценарии Т01–Т06 из раздела 5 ТЗ + проверки ограничений данных."""
from datetime import datetime, time
from decimal import Decimal
from zoneinfo import ZoneInfo

from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

from .models import Airline, Airport, AuditLog, Departure, Flight, Stop, User

TZ = ZoneInfo("Asia/Almaty")


class BaseCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.ala = Airport.objects.create(code="ALA", name="Алматы", city="Алматы")
        cls.nqz = Airport.objects.create(code="NQZ", name="Астана", city="Астана")
        cls.kgf = Airport.objects.create(code="KGF", name="Караганда", city="Караганда")
        cls.sco = Airport.objects.create(code="SCO", name="Актау", city="Актау")
        cls.kc = Airline.objects.create(code="KC", name="Air Astana")
        # 2026-12-07 — понедельник (ISO-день 1)
        cls.flight = Flight.objects.create(
            airline=cls.kc, number="901", origin=cls.nqz, destination=cls.ala,
            weekdays="1,3", local_time=time(7, 30),
        )
        cls.dep = Departure.objects.create(
            flight=cls.flight, scheduled_at=datetime(2026, 12, 7, 7, 30, tzinfo=TZ), price_kzt=Decimal("18500"),
        )
        cls.admin = User.objects.create_user("adm", password="pass12345", role="admin")
        cls.operator = User.objects.create_user("op", password="pass12345", role="operator")
        cls.viewer = User.objects.create_user("view", password="pass12345", role="viewer")


class ScenarioTests(BaseCase):
    def test_t01_list_shows_data(self):
        self.client.force_login(self.viewer)
        html = self.client.get(reverse("departures")).content.decode()
        for part in ("KC 901", "NQZ → ALA", "7 декабря 2026", "07:30", "18500"):
            self.assertIn(part, html)

    def test_t02_duplicates_rejected(self):
        self.client.force_login(self.operator)
        data = {"airline": self.kc.pk, "number": "777", "origin": self.nqz.pk, "destination": self.ala.pk,
                "weekdays": ["2"], "local_time": "09:00", "active": "on",
                "stops-TOTAL_FORMS": 0, "stops-INITIAL_FORMS": 0}
        self.client.post(reverse("flight_add"), data)
        self.client.post(reverse("flight_add"), data)
        self.assertEqual(Flight.objects.filter(number="777").count(), 1)
        dep = {"flight": self.flight.pk, "date": "2026-12-07", "time": "07:30", "price_kzt": "100", "status": "scheduled"}
        self.client.post(reverse("departure_add"), dep)
        self.assertEqual(Departure.objects.filter(flight=self.flight).count(), 1)

    def test_t03_search_and_and(self):
        self.client.force_login(self.viewer)
        url = reverse("search")
        self.assertEqual(self.client.get(url, {"number": "901"}).context["count"], 1)
        self.assertEqual(self.client.get(url, {"number": "kc 90"}).context["count"], 1)  # частичное совпадение
        self.assertEqual(self.client.get(url, {"number": "901", "date": "2026-12-08"}).context["count"], 0)
        self.assertEqual(self.client.get(url, {"number": "901", "status": "scheduled"}).context["count"], 1)
        self.assertEqual(self.client.get(url, {"number": "901", "status": "cancelled"}).context["count"], 0)
        self.assertContains(self.client.get(url, {"number": "999"}), "не найдено")

    def test_t04_stops_in_order(self):
        Stop.objects.create(flight=self.flight, airport=self.kgf, sequence_no=2)
        Stop.objects.create(flight=self.flight, airport=self.sco, sequence_no=1)
        self.assertEqual([s.sequence_no for s in self.flight.stops.all()], [1, 2])

    def test_t05_pdf(self):
        self.client.force_login(self.viewer)
        response = self.client.get(reverse("search_pdf"), {"number": "901"})
        self.assertEqual(response["Content-Type"], "application/pdf")
        self.assertTrue(response.content.startswith(b"%PDF"))

    def test_t06_viewer_cannot_edit(self):
        self.client.force_login(self.viewer)
        response = self.client.post(reverse("flight_edit", args=[self.flight.pk]), {"number": "000"})
        self.assertEqual(response.status_code, 403)
        self.assertEqual(self.client.post(reverse("flight_archive", args=[self.flight.pk])).status_code, 403)
        self.assertEqual(self.client.get(reverse("users")).status_code, 403)
        self.flight.refresh_from_db()
        self.assertEqual((self.flight.number, self.flight.active), ("901", True))


class ConstraintTests(BaseCase):
    def test_db_constraints(self):
        cases = [
            dict(flight=self.flight, scheduled_at=self.dep.scheduled_at, price_kzt=1),  # дубликат
            dict(flight=self.flight, scheduled_at=datetime(2026, 12, 9, 7, 30, tzinfo=TZ), price_kzt=-1),
        ]
        for fields in cases:
            with self.assertRaises(IntegrityError), transaction.atomic():
                Departure.objects.create(**fields)
        with self.assertRaises(IntegrityError), transaction.atomic():
            Flight.objects.create(airline=self.kc, number="1", origin=self.ala, destination=self.ala,
                                  weekdays="1", local_time=time(1, 0))

    def test_stop_validation(self):
        self.client.force_login(self.operator)
        data = {
            "airline": self.kc.pk, "number": "888", "origin": self.nqz.pk, "destination": self.ala.pk,
            "weekdays": ["2"], "local_time": "10:00", "active": "on",
            "stops-TOTAL_FORMS": 1, "stops-INITIAL_FORMS": 0,
            "stops-0-airport": self.nqz.pk, "stops-0-sequence_no": 1,
        }
        response = self.client.post(reverse("flight_add"), data)
        self.assertContains(response, "не может совпадать")
        self.assertFalse(Flight.objects.filter(number="888").exists())

    def test_departure_sorting_and_status_edit(self):
        self.client.force_login(self.operator)
        res = self.client.get(reverse("departures"), {"sort": "price"})
        self.assertEqual(res.status_code, 200)
        # Даже если у рейса поменяли дни выполнения, цену/статус существующего вылета можно обновить
        self.flight.weekdays = "2,4"
        self.flight.save()
        res = self.client.post(
            reverse("departure_edit", args=[self.dep.pk]),
            {"flight": self.flight.pk, "date": "2026-12-07", "time": "07:30", "price_kzt": "19500", "status": "delayed"},
        )
        self.assertRedirects(res, reverse("departures"))
        self.dep.refresh_from_db()
        self.assertEqual(self.dep.status, "delayed")

    def test_used_airport_protected(self):
        from django.db.models import ProtectedError
        with self.assertRaises(ProtectedError):
            self.ala.delete()

    def test_wrong_weekday_rejected(self):
        self.client.force_login(self.operator)
        dep = {"flight": self.flight.pk, "date": "2026-12-08", "price_kzt": "100", "status": "scheduled"}  # вторник
        response = self.client.post(reverse("departure_add"), dep)
        self.assertContains(response, "не выполняется")

    def test_audit_log(self):
        self.client.force_login(self.operator)
        self.client.post(reverse("flight_archive", args=[self.flight.pk]))
        self.assertTrue(AuditLog.objects.filter(user=self.operator, action="архивирование рейса").exists())

    def test_schedule_route_and_legacy_tab_redirects(self):
        self.client.force_login(self.viewer)
        res = self.client.get(reverse("schedule"))
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, "Расписание рейсов")
        self.assertRedirects(self.client.get("/?tab=departures"), reverse("departures"))
        self.assertRedirects(self.client.get("/departures/?tab=schedule"), reverse("flights"))
