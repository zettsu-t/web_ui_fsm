from django.urls import path
from . import views

app_name = "bath"

urlpatterns = [
    path("", views.index, name="index"),
    path("api/status/", views.status_api, name="status_api"),
    path("api/logs/", views.logs_api, name="logs_api"),
    path("api/start_filling/", views.start_filling, name="start_filling"),
    path("api/start_draining/", views.start_draining, name="start_draining"),
]
