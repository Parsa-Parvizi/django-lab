import json
import random
import sqlite3
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Create and seed the video_studio_1000.sqlite3 database with 1000 video rows."

    def add_arguments(self, parser) -> None:
        parser.add_argument(
            "--rows",
            type=int,
            default=1000,
            help="Number of rows to insert into video_episodes (default: 1000).",
        )
        parser.add_argument(
            "--output",
            type=str,
            default="",
            help="Optional custom output path for the SQLite file.",
        )

    def handle(self, *args, **options) -> None:
        row_count: int = options["rows"]
        custom_output: str = options["output"]

        base_dir = Path(getattr(settings, "BASE_DIR", Path.cwd()))
        db_path = Path(custom_output) if custom_output else base_dir / "video_studio_1000.sqlite3"
        db_path.parent.mkdir(parents=True, exist_ok=True)

        conn = sqlite3.connect(str(db_path))
        cur = conn.cursor()

        try:
            cur.executescript(
                """
                PRAGMA journal_mode = WAL;
                PRAGMA busy_timeout = 5000;
                PRAGMA synchronous = NORMAL;
                PRAGMA foreign_keys = ON;

                DROP TABLE IF EXISTS video_episodes;
                DROP TABLE IF EXISTS video_series;

                CREATE TABLE video_series (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    slug TEXT NOT NULL UNIQUE,
                    title TEXT NOT NULL,
                    target_platform TEXT NOT NULL,
                    default_aspect_ratio TEXT NOT NULL,
                    target_fps INTEGER NOT NULL DEFAULT 30,
                    is_active INTEGER NOT NULL DEFAULT 1,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE video_episodes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    uid TEXT NOT NULL UNIQUE,
                    series_id INTEGER NOT NULL REFERENCES video_series(id) ON DELETE CASCADE,
                    episode_number INTEGER NOT NULL,
                    title TEXT NOT NULL,
                    subtitle TEXT,
                    hook_text TEXT NOT NULL,
                    script_body TEXT NOT NULL,
                    call_to_action TEXT,
                    category TEXT NOT NULL,
                    sub_topic TEXT,
                    difficulty_level INTEGER NOT NULL DEFAULT 2,
                    language_code TEXT NOT NULL DEFAULT 'fa',
                    aspect_ratio TEXT NOT NULL DEFAULT '9:16',
                    resolution_width INTEGER NOT NULL DEFAULT 1080,
                    resolution_height INTEGER NOT NULL DEFAULT 1920,
                    fps INTEGER NOT NULL DEFAULT 30,
                    duration_sec REAL NOT NULL,
                    bitrate_kbps INTEGER NOT NULL DEFAULT 6000,
                    file_size_bytes INTEGER,
                    bg_color_hex TEXT NOT NULL DEFAULT '#171A1F',
                    accent_color_hex TEXT NOT NULL DEFAULT '#A88B62',
                    font_family TEXT NOT NULL DEFAULT 'Vazirmatn',
                    has_voiceover INTEGER NOT NULL DEFAULT 1,
                    has_captions INTEGER NOT NULL DEFAULT 1,
                    is_published INTEGER NOT NULL DEFAULT 0,
                    priority_score REAL NOT NULL DEFAULT 50.0,
                    views_count INTEGER NOT NULL DEFAULT 0,
                    likes_count INTEGER NOT NULL DEFAULT 0,
                    retention_rate REAL NOT NULL DEFAULT 0.0,
                    tags_json TEXT NOT NULL,
                    scenes_json TEXT NOT NULL,
                    render_config_json TEXT NOT NULL,
                    thumbnail_checksum_blob BLOB,
                    scheduled_for TEXT,
                    published_at TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE INDEX idx_episodes_series_num ON video_episodes(series_id, episode_number);
                CREATE INDEX idx_episodes_category_pub ON video_episodes(category, is_published);
                CREATE INDEX idx_episodes_priority ON video_episodes(priority_score DESC);
                """
            )

            series_rows = [
                ("python-deep-dive", "عمیق در پایتون", "YouTube", "16:9", 60, 1),
                ("shorts-code-tips", "تکه‌کدهای کوتاه", "YouTube Shorts", "9:16", 30, 1),
                ("rust-systems", "سیستم‌ها با راست", "YouTube", "16:9", 60, 1),
                ("api-architecture", "معماری API و دیتابیس", "Instagram Reels", "9:16", 30, 1),
                ("visual-explainers", "توضیح بصری مفاهیم", "YouTube", "16:9", 30, 1),
            ]

            now = datetime.now(timezone.utc)
            for slug, title, platform, ratio, fps, active in series_rows:
                cur.execute(
                    """
                    INSERT INTO video_series (slug, title, target_platform, default_aspect_ratio, target_fps, is_active, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (slug, title, platform, ratio, fps, active, now.isoformat()),
                )

            series_ids = [r[0] for r in cur.execute("SELECT id FROM video_series").fetchall()]
            categories = ["Backend", "Database", "Rust", "DevOps", "Security", "UI/Motion", "Algorithms"]
            ratios = [("9:16", 1080, 1920), ("16:9", 1920, 1080), ("1:1", 1080, 1080), ("4:5", 1080, 1350)]
            fonts = ["Vazirmatn", "JetBrains Mono", "Inter", "Manrope"]
            palettes = [("#171A1F", "#A88B62"), ("#263E54", "#E9E7E1"), ("#0F172A", "#38BDF8"), ("#18181B", "#F59E0B")]
            tag_pool = ["sqlite", "python", "django", "fastapi", "rust", "async", "video", "automation", "perf"]

            episodes_to_insert = []
            for i in range(1, row_count + 1):
                sid = random.choice(series_ids)
                cat = random.choice(categories)
                ratio_str, w, h = random.choice(ratios)
                bg, accent = random.choice(palettes)
                font = random.choice(fonts)
                fps = random.choice([24, 30, 60])
                duration = round(random.uniform(12.0, 420.0), 2)
                bitrate = random.choice([3500, 6000, 8000, 12000])
                file_size = int((duration * bitrate * 1000) / 8)
                is_pub = 1 if i % 3 != 0 else 0
                views = random.randint(120, 250000) if is_pub else 0
                likes = int(views * random.uniform(0.03, 0.14)) if is_pub else 0
                retention = round(random.uniform(28.5, 84.0), 2) if is_pub else 0.0

                created_dt = now - timedelta(days=random.randint(0, 180), minutes=random.randint(0, 1440))
                updated_dt = created_dt + timedelta(hours=random.randint(0, 72))
                sched_dt = created_dt + timedelta(days=random.randint(1, 30))
                pub_dt = (created_dt + timedelta(hours=random.randint(1, 48))).isoformat() if is_pub else None

                tags = random.sample(tag_pool, k=random.randint(2, 5))
                scenes = [
                    {"scene": 1, "type": "hook", "start_sec": 0.0, "end_sec": min(4.0, duration)},
                    {"scene": 2, "type": "demo", "start_sec": min(4.0, duration), "end_sec": round(duration * 0.8, 2)},
                    {"scene": 3, "type": "outro", "start_sec": round(duration * 0.8, 2), "end_sec": duration},
                ]
                render_cfg = {
                    "codec": "libx264",
                    "crf": random.choice([18, 20, 23]),
                    "audio_codec": "aac",
                    "audio_bitrate_kbps": 192,
                    "normalize_lufs": -14.0,
                }
                blob_data = bytes((i * 37 + k * 13) % 256 for k in range(16))

                episodes_to_insert.append(
                    (
                        str(uuid.uuid4()),
                        sid,
                        i,
                        f"قسمت #{i}: {cat} در عمل",
                        f"بررسی سناریوی شماره {i}",
                        f"در {int(duration)} ثانیه این نکته کلیدی {cat} را ببینید.",
                        f"متن کامل سناریو برای آیتم {i} با موضوع {cat} و فرمت {ratio_str}.",
                        "اگر مفید بود ذخیره کنید و نظر خود را بنویسید.",
                        cat,
                        f"subtopic_{(i % 12) + 1}",
                        random.randint(1, 5),
                        "fa" if i % 5 != 0 else "en",
                        ratio_str,
                        w,
                        h,
                        fps,
                        duration,
                        bitrate,
                        file_size,
                        bg,
                        accent,
                        font,
                        1 if i % 4 != 0 else 0,
                        1,
                        is_pub,
                        round(random.uniform(10.0, 99.9), 2),
                        views,
                        likes,
                        retention,
                        json.dumps(tags, ensure_ascii=False),
                        json.dumps(scenes, ensure_ascii=False),
                        json.dumps(render_cfg, ensure_ascii=False),
                        sqlite3.Binary(blob_data),
                        sched_dt.isoformat(),
                        pub_dt,
                        created_dt.isoformat(),
                        updated_dt.isoformat(),
                    )
                )

            cur.executemany(
                """
                INSERT INTO video_episodes (
                    uid, series_id, episode_number, title, subtitle, hook_text, script_body,
                    call_to_action, category, sub_topic, difficulty_level, language_code,
                    aspect_ratio, resolution_width, resolution_height, fps, duration_sec,
                    bitrate_kbps, file_size_bytes, bg_color_hex, accent_color_hex, font_family,
                    has_voiceover, has_captions, is_published, priority_score, views_count,
                    likes_count, retention_rate, tags_json, scenes_json, render_config_json,
                    thumbnail_checksum_blob, scheduled_for, published_at, created_at, updated_at
                ) VALUES (
                    ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
                    ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
                )
                """,
                episodes_to_insert,
            )

            conn.commit()
        finally:
            conn.close()

        self.stdout.write(
            self.style.SUCCESS(f"Database ready at: {db_path} ({row_count} rows in video_episodes)")
        )