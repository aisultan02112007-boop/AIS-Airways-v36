from datetime import datetime
from zoneinfo import ZoneInfo

from django import forms
from django.core.exceptions import ValidationError
from django.forms import BaseInlineFormSet, inlineformset_factory

from .models import STATUSES, WEEKDAYS, Airport, Departure, Flight, Stop

DATE = forms.DateInput(attrs={"type": "date"})
TIME = forms.TimeInput(attrs={"type": "time"}, format="%H:%M")


class FlightForm(forms.ModelForm):
    weekdays = forms.MultipleChoiceField(
        label="Дни недели", choices=[(str(n), name) for n, name in WEEKDAYS],
        widget=forms.CheckboxSelectMultiple,
    )

    class Meta:
        model = Flight
        fields = ["airline", "number", "origin", "destination", "weekdays", "local_time", "active"]
        widgets = {"local_time": TIME}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk:
            self.initial["weekdays"] = [str(d) for d in self.instance.weekday_list()]

    def clean_weekdays(self):
        return ",".join(sorted(self.cleaned_data["weekdays"], key=int))

    def clean(self):
        data = super().clean()
        airline, number = data.get("airline"), data.get("number")
        if data.get("origin") and data.get("origin") == data.get("destination"):
            self.add_error("destination", "Аэропорты отправления и назначения должны различаться.")
        if airline and number:
            same = Flight.objects.filter(airline=airline, number=number).exclude(pk=self.instance.pk)
            if same.exists():
                self.add_error("number", "Такой рейс уже существует.")
        return data


class BaseStopFormSet(BaseInlineFormSet):
    def clean(self):
        super().clean()
        if any(self.errors):
            return
        seen_airports = set()
        seen_seq = set()
        origin_id = getattr(self.instance, "origin_id", None)
        dest_id = getattr(self.instance, "destination_id", None)
        for form in self.forms:
            if not form.cleaned_data or form.cleaned_data.get("DELETE"):
                continue
            airport = form.cleaned_data.get("airport")
            seq = form.cleaned_data.get("sequence_no")
            if airport:
                if airport.pk in (origin_id, dest_id):
                    form.add_error(
                        "airport",
                        "Аэропорт посадки не может совпадать с аэропортом отправления или назначения.",
                    )
                if airport.pk in seen_airports:
                    form.add_error("airport", "Этот аэропорт уже указан в промежуточных посадках.")
                seen_airports.add(airport.pk)
            if seq is not None:
                if seq in seen_seq:
                    form.add_error("sequence_no", "Порядковый номер посадки должен быть уникален.")
                seen_seq.add(seq)


StopFormSet = inlineformset_factory(
    Flight, Stop, formset=BaseStopFormSet, fields=["airport", "sequence_no"], extra=2, can_delete=True
)


class DepartureForm(forms.ModelForm):
    date = forms.DateField(label="Дата вылета (местная)", widget=DATE)
    time = forms.TimeField(
        label="Местное время", required=False, widget=TIME,
        help_text="Если пусто — берётся время из описания рейса",
    )
    status = forms.ChoiceField(label="Статус", choices=STATUSES)

    class Meta:
        model = Departure
        fields = ["flight", "date", "time", "price_kzt", "status"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["flight"].queryset = Flight.objects.filter(active=True).select_related("airline")
        if self.instance.pk:
            self.initial["date"] = self.instance.local_dt.date()
            self.initial["time"] = self.instance.local_dt.time()
            # Рейс из архива остаётся доступным при редактировании старого вылета
            self.fields["flight"].queryset = Flight.objects.filter(pk=self.instance.flight_id)

    def clean(self):
        data = super().clean()
        flight, date = data.get("flight"), data.get("date")
        if flight and date:
            when = data.get("time") or flight.local_time
            tz = ZoneInfo(flight.origin.timezone)
            moment = datetime.combine(date, when, tzinfo=tz)
            date_or_flight_changed = (
                not self.instance.pk
                or self.instance.flight_id != flight.pk
                or self.instance.local_dt.date() != date
            )
            if date_or_flight_changed and date.isoweekday() not in flight.weekday_list():
                self.add_error("date", "Рейс не выполняется в этот день недели.")
            elif Departure.objects.filter(flight=flight, scheduled_at=moment).exclude(pk=self.instance.pk).exists():
                self.add_error("date", "Такой вылет уже существует.")
            else:
                self.moment = moment
        return data

    def save(self, commit=True):
        departure = super().save(commit=False)
        departure.scheduled_at = self.moment
        if commit:
            departure.save()
        return departure


class SearchForm(forms.Form):
    number = forms.CharField(label="Номер рейса", required=False)
    origin = forms.ModelChoiceField(
        label="Откуда", queryset=Airport.objects.all(), required=False, empty_label="любой"
    )
    destination = forms.ModelChoiceField(
        label="Куда", queryset=Airport.objects.all(), required=False, empty_label="любой"
    )
    weekday = forms.ChoiceField(
        label="День недели", required=False, choices=[("", "любой")] + [(str(n), s) for n, s in WEEKDAYS]
    )
    date = forms.DateField(label="Дата", required=False, widget=DATE)
    status = forms.ChoiceField(
        label="Статус", required=False, choices=[("", "любой")] + STATUSES
    )

    def describe(self):
        """Параметры фильтра для справки (PDF)."""
        d = self.cleaned_data
        parts = []
        if d.get("number"):
            parts.append(f"номер: {d['number']}")
        if d.get("origin"):
            parts.append(f"откуда: {d['origin'].code}")
        if d.get("destination"):
            parts.append(f"куда: {d['destination'].code}")
        if d.get("weekday"):
            parts.append("день недели: " + dict(WEEKDAYS)[int(d["weekday"])])
        if d.get("date"):
            parts.append(f"дата: {d['date']:%d.%m.%Y}")
        if d.get("status"):
            parts.append("статус: " + dict(STATUSES)[d["status"]])
        return "; ".join(parts) or "без фильтров"
