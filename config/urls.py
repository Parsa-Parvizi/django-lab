from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/lab/", include("labcore.urls")),
    path("api/bookings/", include("bookings.urls"))
]