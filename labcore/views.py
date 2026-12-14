import json

from django.db import models
from django.db.models import Avg, Count, Q, Sum
from django.http import HttpRequest, JsonResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.http import require_GET

from .models import VideoEpisode, VideoSeries


@require_GET
def health_check(request: HttpRequest) -> JsonResponse:
    """Return basic row counts to verify database connectivity."""
    return JsonResponse(
        {
            "status": "ok",
            "series_count": VideoSeries.objects.count(),
            "episodes_count": VideoEpisode.objects.count(),
        }
    )


@require_GET
def series_list(request: HttpRequest) -> JsonResponse:
    """List video series along with their episode counts."""
    qs = VideoSeries.objects.annotate(episodes_total=Count("episodes")).order_by("id")
    items = [
        {
            "id": s.id,
            "slug": s.slug,
            "title": s.title,
            "target_platform": s.target_platform,
            "default_aspect_ratio": s.default_aspect_ratio,
            "target_fps": s.target_fps,
            "is_active": s.is_active,
            "episodes_total": s.episodes_total,
        }
        for s in qs
    ]
    return JsonResponse({"count": len(items), "results": items})


@require_GET
def episode_list(request: HttpRequest) -> JsonResponse:
    """Filter and paginate episodes for quick database inspection."""
    qs = VideoEpisode.objects.select_related("series").all()

    category = request.GET.get("category")
    if category:
        qs = qs.filter(category__iexact=category)

    series_slug = request.GET.get("series")
    if series_slug:
        qs = qs.filter(series__slug=series_slug)

    published_param = request.GET.get("published")
    if published_param is not None:
        is_pub = published_param.lower() in {"1", "true", "yes"}
        qs = qs.filter(is_published=is_pub)

    try:
        limit = max(1, min(int(request.GET.get("limit", 20)), 100))
        offset = max(0, int(request.GET.get("offset", 0)))
    except ValueError:
        return JsonResponse({"error": "limit and offset must be integers"}, status=400)

    total = qs.count()
    episodes = qs[offset : offset + limit]

    results = [
        {
            "id": ep.id,
            "uid": ep.uid,
            "episode_number": ep.episode_number,
            "title": ep.title,
            "category": ep.category,
            "aspect_ratio": ep.aspect_ratio,
            "duration_sec": ep.duration_sec,
            "is_published": ep.is_published,
            "priority_score": ep.priority_score,
            "views_count": ep.views_count,
            "series": {
                "id": ep.series.id,
                "slug": ep.series.slug,
                "title": ep.series.title,
            },
        }
        for ep in episodes
    ]

    return JsonResponse(
        {
            "total": total,
            "limit": limit,
            "offset": offset,
            "results": results,
        }
    )


@require_GET
def episode_detail(request: HttpRequest, pk: int) -> JsonResponse:
    """Return full details and parsed JSON payloads for a single episode."""
    ep = get_object_or_404(VideoEpisode.objects.select_related("series"), pk=pk)

    return JsonResponse(
        {
            "id": ep.id,
            "uid": ep.uid,
            "episode_number": ep.episode_number,
            "title": ep.title,
            "subtitle": ep.subtitle,
            "hook_text": ep.hook_text,
            "script_body": ep.script_body,
            "call_to_action": ep.call_to_action,
            "category": ep.category,
            "sub_topic": ep.sub_topic,
            "difficulty_level": ep.difficulty_level,
            "language_code": ep.language_code,
            "aspect_ratio": ep.aspect_ratio,
            "resolution": {"width": ep.resolution_width, "height": ep.resolution_height},
            "fps": ep.fps,
            "duration_sec": ep.duration_sec,
            "bitrate_kbps": ep.bitrate_kbps,
            "file_size_bytes": ep.file_size_bytes,
            "theme": {
                "bg_color_hex": ep.bg_color_hex,
                "accent_color_hex": ep.accent_color_hex,
                "font_family": ep.font_family,
            },
            "flags": {
                "has_voiceover": ep.has_voiceover,
                "has_captions": ep.has_captions,
                "is_published": ep.is_published,
            },
            "metrics": {
                "priority_score": ep.priority_score,
                "views_count": ep.views_count,
                "likes_count": ep.likes_count,
                "retention_rate": ep.retention_rate,
            },
            "tags": json.loads(ep.tags_json),
            "scenes": json.loads(ep.scenes_json),
            "render_config": json.loads(ep.render_config_json),
            "blob_size_bytes": len(ep.thumbnail_checksum_blob) if ep.thumbnail_checksum_blob else 0,
            "timestamps": {
                "scheduled_for": ep.scheduled_for,
                "published_at": ep.published_at,
                "created_at": ep.created_at,
                "updated_at": ep.updated_at,
            },
            "series": {
                "id": ep.series.id,
                "slug": ep.series.slug,
                "title": ep.series.title,
                "target_platform": ep.series.target_platform,
            },
        }
    )


@require_GET
def episodes_stats(request: HttpRequest) -> JsonResponse:
    """Return aggregate metrics and category breakdown."""
    agg = VideoEpisode.objects.aggregate(
        total_episodes=Count("id"),
        published_episodes=Count("id", filter=Q(is_published=True)),
        total_views=Sum("views_count"),
        total_likes=Sum("likes_count"),
        avg_duration_sec=Avg("duration_sec"),
        avg_retention_rate=Avg("retention_rate"),
    )

    by_category = list(
        VideoEpisode.objects.values("category")
        .annotate(
            episodes_count=Count("id"),
            views_sum=Sum("views_count"),
            avg_duration=Avg("duration_sec"),
        )
        .order_by("-episodes_count")
    )

    return JsonResponse(
        {
            "summary": {
                "total_episodes": agg["total_episodes"] or 0,
                "published_episodes": agg["published_episodes"] or 0,
                "total_views": agg["total_views"] or 0,
                "total_likes": agg["total_likes"] or 0,
                "avg_duration_sec": round(agg["avg_duration_sec"] or 0.0, 2),
                "avg_retention_rate": round(agg["avg_retention_rate"] or 0.0, 2),
            },
            "by_category": by_category,
        }
    )