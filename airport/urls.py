from django.urls import path

from . import views

urlpatterns = [
    path("", views.flight_list, name="flights"),
    path("schedule/", views.flight_list, name="schedule"),
    path("flights/add/", views.flight_edit, name="flight_add"),
    path("flights/<int:pk>/", views.flight_detail, name="flight_detail"),
    path("flights/<int:pk>/edit/", views.flight_edit, name="flight_edit"),
    path("flights/<int:pk>/archive/", views.flight_archive, name="flight_archive"),
    path("departures/", views.departure_list, name="departures"),
    path("departures/add/", views.departure_edit, name="departure_add"),
    path("departures/<int:pk>/edit/", views.departure_edit, name="departure_edit"),
    path("search/", views.search, name="search"),
    path("search/pdf/", views.search_pdf, name="search_pdf"),
    path("references/", views.references, name="references"),
    path("users/", views.users, name="users"),
]
