from django.urls import path
from .api import views as api_views


urlpatterns = [
    path("result/", api_views.book_list_unoptimized, name="list_unoptimized"),
    path("result-optimized/", api_views.book_list_optimized, name="list_optimized"),
]