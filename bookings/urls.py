from django.urls import path
from .api.views import *

urlpatterns = [
    path("api/result", book_list_unoptimized, name="list_unoptimized"),
    # path("api/result", book_list_optimized, name="list_optimized")
]