import io
from datetime import datetime, time, timedelta
from functools import wraps
from zoneinfo import ZoneInfo

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Count, F, Q, Value
from django.db.models.functions import Concat
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from .forms import DepartureForm, FlightForm, SearchForm, StopFormSet
from .models import Airline, Airport, AuditLog, Departure, Flight, User, write_log

PAGE_SIZE = 25
PDF_MAX_ROWS = 1000


def role_required(*roles):
    """Сервер проверяет роль при каждом запросе (ТЗ 6.8)."""

    def decorator(view):
        @wraps(view)
        @login_required
        def wrapper(request, *args, **kwargs):
            if not request.user.is_active or request.user.role not in roles:
                raise PermissionDenied
            return view(request, *args, **kwargs)

        return wrapper

    return decorator


EDITORS = ("operator", "admin")
ANY_ROLE = ("viewer", "operator", "admin")


def paginate(request, queryset):
    return Paginator(queryset, PAGE_SIZE).get_page(request.GET.get("page"))


# ---------- Рейсы ----------

SORTS = {"number": "airline__code", "route": "origin__code", "time": "local_time"}
DEPARTURE_SORTS = {
    "time": "scheduled_at",
    "number": "flight__airline__code",
    "price": "price_kzt",
    "status": "status",
}


@role_required(*ANY_ROLE)
def flight_list(request):
    tab = request.GET.get("tab")
    if tab == "departures":
        return redirect("departures")
    if tab in ("schedule", "flights"):
        return redirect("flights")
    sort = request.GET.get("sort", "number")
    order = SORTS.get(sort, "airline__code")
    active_filter = request.GET.get("active", "all")
    q = request.GET.get("q", "").strip()
    flights = Flight.objects.select_related("airline", "origin", "destination").annotate(
        stops_count=Count("stops"),
        full_code=Concat(F("airline__code"), Value(" "), F("number")),
        compact_code=Concat(F("airline__code"), F("number")),
    )
    if active_filter == "1":
        flights = flights.filter(active=True)
    elif active_filter == "0":
        flights = flights.filter(active=False)
    if q:
        compact_q = q.replace(" ", "")
        flights = flights.filter(
            Q(full_code__icontains=q)
            | Q(compact_code__icontains=compact_q)
            | Q(airline__code__icontains=q)
            | Q(airline__name__icontains=q)
            | Q(number__icontains=q)
            | Q(origin__city__icontains=q)
            | Q(origin__code__icontains=q)
            | Q(destination__city__icontains=q)
            | Q(destination__code__icontains=q)
        )
    flights = flights.order_by(order, "number")
    page = paginate(request, flights)
    page_range = list(page.paginator.get_elided_page_range(page.number, on_each_side=1, on_ends=1))
    ellipsis = page.paginator.ELLIPSIS
    stats = Flight.objects.aggregate(
        total_count=Count("id"),
        active_count=Count("id", filter=Q(active=True)),
        archived_count=Count("id", filter=Q(active=False)),
    )
    query = request.GET.copy()
    query.pop("page", None)
    query_no_sort = query.copy()
    query_no_sort.pop("sort", None)
    query_no_active = query.copy()
    query_no_active.pop("active", None)
    return render(request, "airport/flight_list.html", {
        "page": page,
        "page_range": page_range,
        "ellipsis": ellipsis,
        "sort": sort,
        "active_filter": active_filter,
        "q": q,
        "has_active_filters": bool(q or active_filter != "all"),
        "query": query.urlencode(),
        "query_no_sort": query_no_sort.urlencode(),
        "query_no_active": query_no_active.urlencode(),
        "stats": stats,
    })


@role_required(*ANY_ROLE)
def flight_detail(request, pk):
    flight = get_object_or_404(Flight.objects.select_related("airline", "origin", "destination"), pk=pk)
    return render(request, "airport/flight_detail.html", {
        "flight": flight,
        "stops": flight.stops.select_related("airport"),
        "departures": flight.departures.order_by("-scheduled_at")[:10],
    })


@role_required(*EDITORS)
def flight_edit(request, pk=None):
    flight = get_object_or_404(Flight, pk=pk) if pk else None
    form = FlightForm(request.POST or None, instance=flight)
    formset = StopFormSet(request.POST or None, instance=form.instance)
    if request.method == "POST" and form.is_valid():
        formset.instance = form.save(commit=False)
        if formset.is_valid():
            saved = form.save()  # вся запись выполняется в одной транзакции (ATOMIC_REQUESTS)
            formset.instance = saved
            formset.save()
            write_log(request.user, "изменение рейса" if flight else "создание рейса", saved)
            messages.success(request, "Рейс сохранён.")
            return redirect("flight_detail", pk=saved.pk)
    return render(request, "airport/flight_form.html", {"form": form, "formset": formset, "flight": flight})


@role_required(*EDITORS)
def flight_archive(request, pk):
    if request.method != "POST":
        raise PermissionDenied
    flight = get_object_or_404(Flight, pk=pk)
    flight.active = not flight.active
    flight.save()
    write_log(request.user, "возврат из архива" if flight.active else "архивирование рейса", flight)
    return redirect("flights")


# ---------- Вылеты ----------

def apply_departure_sort(qs, sort_key):
    order = DEPARTURE_SORTS.get(sort_key, "scheduled_at")
    if order == "flight__airline__code":
        return qs.order_by("flight__airline__code", "flight__number", "scheduled_at")
    if order == "scheduled_at":
        return qs.order_by("scheduled_at")
    return qs.order_by(order, "scheduled_at")


@role_required(*ANY_ROLE)
def departure_list(request):
    tab = request.GET.get("tab")
    if tab in ("schedule", "flights"):
        return redirect("flights")
    if tab == "departures":
        return redirect("departures")
    sort = request.GET.get("sort", "time")
    status_filter = request.GET.get("status", "all")
    q = request.GET.get("q", "").strip()
    deps = Departure.objects.select_related("flight__airline", "flight__origin", "flight__destination").annotate(
        full_code=Concat(F("flight__airline__code"), Value(" "), F("flight__number")),
        compact_code=Concat(F("flight__airline__code"), F("flight__number")),
    )
    if status_filter in ("scheduled", "delayed", "cancelled", "departed"):
        deps = deps.filter(status=status_filter)
    else:
        status_filter = "all"
    if q:
        compact_q = q.replace(" ", "")
        deps = deps.filter(
            Q(full_code__icontains=q)
            | Q(compact_code__icontains=compact_q)
            | Q(flight__airline__code__icontains=q)
            | Q(flight__airline__name__icontains=q)
            | Q(flight__number__icontains=q)
            | Q(flight__origin__city__icontains=q)
            | Q(flight__origin__code__icontains=q)
            | Q(flight__destination__city__icontains=q)
            | Q(flight__destination__code__icontains=q)
        )
    deps = apply_departure_sort(deps, sort)
    page = paginate(request, deps)
    page_range = list(page.paginator.get_elided_page_range(page.number, on_each_side=1, on_ends=1))
    ellipsis = page.paginator.ELLIPSIS
    stats = Departure.objects.aggregate(
        total_count=Count("id"),
        scheduled_count=Count("id", filter=Q(status="scheduled")),
        delayed_count=Count("id", filter=Q(status="delayed")),
        cancelled_count=Count("id", filter=Q(status="cancelled")),
        departed_count=Count("id", filter=Q(status="departed")),
    )
    query = request.GET.copy()
    query.pop("page", None)
    query_no_sort = query.copy()
    query_no_sort.pop("sort", None)
    query_no_status = query.copy()
    query_no_status.pop("status", None)
    return render(request, "airport/departure_list.html", {
        "page": page,
        "page_range": page_range,
        "ellipsis": ellipsis,
        "sort": sort,
        "status_filter": status_filter,
        "q": q,
        "has_active_filters": bool(q or status_filter != "all"),
        "query": query.urlencode(),
        "query_no_sort": query_no_sort.urlencode(),
        "query_no_status": query_no_status.urlencode(),
        "stats": stats,
    })


@role_required(*EDITORS)
def departure_edit(request, pk=None):
    departure = get_object_or_404(Departure, pk=pk) if pk else None
    form = DepartureForm(request.POST or None, instance=departure)
    if request.method == "POST" and form.is_valid():
        saved = form.save()
        write_log(request.user, "изменение вылета" if departure else "создание вылета", saved)
        messages.success(request, "Вылет сохранён.")
        return redirect("departures")
    return render(request, "airport/departure_form.html", {"form": form, "departure": departure})


# ---------- Поиск и справки ----------

def find_departures(form):
    """Фильтры объединяются по «И». Поиск по номеру допускает частичное совпадение."""
    deps = Departure.objects.select_related("flight__airline", "flight__origin", "flight__destination")
    if not form.is_valid():
        return deps.none()
    d = form.cleaned_data
    if d["number"]:
        deps = deps.annotate(
            full=Concat(F("flight__airline__code"), F("flight__number"), Value(""))
        ).filter(full__icontains=d["number"].replace(" ", ""))
    if d["origin"]:
        deps = deps.filter(flight__origin=d["origin"])
    if d["destination"]:
        deps = deps.filter(flight__destination=d["destination"])
    if d.get("status"):
        deps = deps.filter(status=d["status"])
    if d["date"]:
        tz_names = list(Airport.objects.values_list("timezone", flat=True).distinct()) or [settings.TIME_ZONE]
        date_q = Q()
        for tz_name in tz_names:
            start = datetime.combine(d["date"], time.min, tzinfo=ZoneInfo(tz_name))
            end = start + timedelta(days=1)
            date_q |= Q(flight__origin__timezone=tz_name, scheduled_at__gte=start, scheduled_at__lt=end)
        deps = deps.filter(date_q)
    if d["weekday"]:
        target_wd = int(d["weekday"])
        tz_names = set(Airport.objects.values_list("timezone", flat=True).distinct())
        if not tz_names or tz_names == {settings.TIME_ZONE}:
            deps = deps.filter(scheduled_at__iso_week_day=target_wd)
        else:
            matching_ids = [dep.pk for dep in deps if dep.local_dt.isoweekday() == target_wd]
            deps = deps.filter(pk__in=matching_ids)
    return deps


@role_required(*ANY_ROLE)
def search(request):
    form = SearchForm(request.GET or None)
    sort = request.GET.get("sort", "time")
    results = None
    has_filters = any(k != "page" and k != "sort" for k in request.GET)
    if has_filters:
        results = apply_departure_sort(find_departures(form), sort)
    query_full = request.GET.copy()
    query_full.pop("page", None)
    query = query_full.copy()
    query.pop("sort", None)
    page = paginate(request, results) if results is not None else None
    page_range = list(page.paginator.get_elided_page_range(page.number, on_each_side=1, on_ends=1)) if page is not None else []
    ellipsis = page.paginator.ELLIPSIS if page is not None else "…"
    return render(request, "airport/search.html", {
        "form": form,
        "page": page,
        "page_range": page_range,
        "ellipsis": ellipsis,
        "count": results.count() if results is not None else 0,
        "query": query.urlencode(),
        "query_full": query_full.urlencode(),
        "sort": sort,
    })


def pdf_font():
    if "DejaVu" not in pdfmetrics.getRegisteredFontNames():
        path = settings.BASE_DIR / "airport" / "static" / "fonts" / "DejaVuSans.ttf"
        pdfmetrics.registerFont(TTFont("DejaVu", str(path)))
    return "DejaVu"


@role_required(*ANY_ROLE)
def search_pdf(request):
    form = SearchForm(request.GET)
    sort = request.GET.get("sort", "time")
    qs = apply_departure_sort(find_departures(form), sort)
    total_count = qs.count()
    deps = list(qs[:PDF_MAX_ROWS])
    font = pdf_font()
    small = ParagraphStyle("small", fontName=font, fontSize=9)
    title = ParagraphStyle("title", fontName=font, fontSize=14, spaceAfter=6)

    rows = [["Рейс", "Маршрут", "Дата", "Время (зона)", "Цена, ₸", "Статус"]]
    for x in deps:
        local = x.local_dt
        rows.append([
            x.flight.full_number, f"{x.flight.origin.code} → {x.flight.destination.code}",
            f"{local:%d.%m.%Y}", f"{local:%H:%M} ({local.strftime('%z')[:3]}, {x.flight.origin.timezone})",
            f"{x.price_kzt:,.0f}".replace(",", " "), x.get_status_display(),
        ])
    table = Table(rows, repeatRows=1)
    table.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (-1, -1), font), ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey), ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
    ]))
    count_text = (
        f"Записей: показано {len(deps)} из {total_count} (лимит PDF — {PDF_MAX_ROWS})"
        if total_count > PDF_MAX_ROWS
        else f"Записей: {total_count}"
    )
    story = [
        Paragraph("AIS Airways · Справка о рейсах", title),
        Paragraph(f"Параметры поиска: {form.describe() if form.is_valid() else 'некорректные'}", small),
        Paragraph(count_text, small), Spacer(1, 8), table,
    ]
    buffer = io.BytesIO()
    SimpleDocTemplate(buffer, pagesize=landscape(A4)).build(story)
    response = HttpResponse(buffer.getvalue(), content_type="application/pdf")
    response["Content-Disposition"] = 'attachment; filename="spravka.pdf"'
    return response


# ---------- Справочники и пользователи ----------

@role_required(*ANY_ROLE)
def references(request):
    q = request.GET.get("q", "").strip()
    airports = Airport.objects.all()
    airlines = Airline.objects.all()
    if q:
        airports = airports.filter(
            Q(code__icontains=q) | Q(city__icontains=q) | Q(name__icontains=q) | Q(timezone__icontains=q)
        )
        airlines = airlines.filter(Q(code__icontains=q) | Q(name__icontains=q))
    return render(request, "airport/references.html", {
        "airports": airports,
        "airlines": airlines,
        "q": q,
    })


@role_required("admin")
def users(request):
    return render(request, "airport/users.html", {
        "users": User.objects.order_by("username"), "log": AuditLog.objects.select_related("user")[:50],
    })
