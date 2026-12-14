import os
import sys
from pathlib import Path

import django

BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))


def setup_django() -> None:
    """Initialize Django environment for standalone benchmark runs."""
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
    django.setup()


def bench_n_plus_one() -> None:
    """Compare N+1 series access against select_related('series')."""
    from labcore.models import VideoEpisode

    def without_select_related() -> int:
        # Force evaluation so each related series triggers an extra query.
        episodes = list(VideoEpisode.objects.all()[:100])
        return sum(len(ep.series.title) for ep in episodes)

    def with_select_related() -> int:
        # Join video_series in a single query.
        episodes = list(VideoEpisode.objects.select_related("series").all()[:100])
        return sum(len(ep.series.title) for ep in episodes)

    _, base_res = measure_block("N+1 (100 episodes without select_related)", without_select_related)
    _, opt_res = measure_block("Optimized (100 episodes with select_related)", with_select_related)
    print_comparison(base_res, opt_res)


def bench_heavy_vs_light_columns() -> None:
    """Compare loading full rows including BLOB/JSON text against only()."""
    from labcore.models import VideoEpisode

    def full_rows() -> int:
        rows = list(VideoEpisode.objects.all()[:300])
        return sum(len(r.title) + len(r.script_body) for r in rows)

    def only_needed_columns() -> int:
        # Skip heavy text/BLOB columns when only summary fields are needed.
        rows = list(
            VideoEpisode.objects.only("id", "title", "category", "duration_sec", "views_count")[:300]
        )
        return sum(len(r.title) for r in rows)

    _, base_res = measure_block("Full model fields (300 rows)", full_rows)
    _, opt_res = measure_block("only() selected fields (300 rows)", only_needed_columns)
    print_comparison(base_res, opt_res)


def main() -> None:
    """Execute benchmark scenarios in sequence."""
    setup_django()
    bench_n_plus_one()
    bench_heavy_vs_light_columns()


if __name__ == "__main__":
    from bench_metrics import measure_block, print_comparison

    main()