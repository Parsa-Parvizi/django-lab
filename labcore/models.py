from django.db import models


class VideoSeries(models.Model):
    slug = models.SlugField(max_length=120, unique=True)
    title = models.CharField(max_length=255)
    target_platform = models.CharField(max_length=100)
    default_aspect_ratio = models.CharField(max_length=20)
    target_fps = models.IntegerField(default=30)
    is_active = models.BooleanField(default=True)
    created_at = models.CharField(max_length=64)

    class Meta:
        db_table = "video_series"
        ordering = ["id"]

    def __str__(self) -> str:
        return self.title


class VideoEpisode(models.Model):
    uid = models.CharField(max_length=64, unique=True)
    series = models.ForeignKey(
        VideoSeries,
        on_delete=models.CASCADE,
        related_name="episodes",
        db_column="series_id",
    )
    episode_number = models.IntegerField()
    title = models.CharField(max_length=255)
    subtitle = models.CharField(max_length=255, blank=True, null=True)
    hook_text = models.TextField()
    script_body = models.TextField()
    call_to_action = models.TextField(blank=True, null=True)
    category = models.CharField(max_length=100)
    sub_topic = models.CharField(max_length=150, blank=True, null=True)
    difficulty_level = models.IntegerField(default=2)
    language_code = models.CharField(max_length=16, default="fa")
    aspect_ratio = models.CharField(max_length=20, default="9:16")
    resolution_width = models.IntegerField(default=1080)
    resolution_height = models.IntegerField(default=1920)
    fps = models.IntegerField(default=30)
    duration_sec = models.FloatField()
    bitrate_kbps = models.IntegerField(default=6000)
    file_size_bytes = models.BigIntegerField(blank=True, null=True)
    bg_color_hex = models.CharField(max_length=16, default="#171A1F")
    accent_color_hex = models.CharField(max_length=16, default="#A88B62")
    font_family = models.CharField(max_length=100, default="Vazirmatn")
    has_voiceover = models.BooleanField(default=True)
    has_captions = models.BooleanField(default=True)
    is_published = models.BooleanField(default=False)
    priority_score = models.FloatField(default=50.0)
    views_count = models.BigIntegerField(default=0)
    likes_count = models.BigIntegerField(default=0)
    retention_rate = models.FloatField(default=0.0)
    tags_json = models.TextField()
    scenes_json = models.TextField()
    render_config_json = models.TextField()
    thumbnail_checksum_blob = models.BinaryField(blank=True, null=True)
    scheduled_for = models.CharField(max_length=64, blank=True, null=True)
    published_at = models.CharField(max_length=64, blank=True, null=True)
    created_at = models.CharField(max_length=64)
    updated_at = models.CharField(max_length=64)

    class Meta:
        db_table = "video_episodes"
        ordering = ["-priority_score", "episode_number"]
        indexes = [
            models.Index(fields=["series", "episode_number"], name="idx_episodes_series_num"),
            models.Index(fields=["category", "is_published"], name="idx_episodes_category_pub"),
            models.Index(fields=["-priority_score"], name="idx_episodes_priority"),
        ]

    def __str__(self) -> str:
        return f"{self.episode_number} - {self.title}"

