from django.urls import path
from . import views

urlpatterns = [
    path("health/", views.health_check, name="lab-health"),
    path("series/", views.series_list, name="lab-series-list"),
    path("episodes/", views.episode_list, name="lab-episode-list"),
    path("episodes/<int:pk>/", views.episode_detail, name="lab-episode-detail"),
    path("episodes/stats/", views.episodes_stats, name="lab-episodes-stats"),
]