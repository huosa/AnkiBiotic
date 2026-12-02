"""
AnkiBiotic - Heatmap generator with 52-week activity map,
streaks, and week/month/year navigation data.
"""

from typing import Dict, Any, List
from datetime import date, timedelta
import time
from aqt import mw

_HEATMAP_CACHE: Dict[str, Any] = {
    "max_id": None,
    "date": None,
    "data": None
}

def get_ankibiotic_heatmap_data() -> Dict[str, Any]:
    """
    Builds heatmap dataset representing 52 weeks of review activity.
    Uses indexed queries and caching based on the latest review ID for optimal performance.
    """
    if not mw or not mw.col:
        return {
            "calendar": {},
            "streak": 0,
            "total_reviews": 0,
            "max_reviews": 0,
            "today": date.today().isoformat(),
            "start_date": (date.today() - timedelta(days=364)).isoformat(),
            "start_weekday": 0,
        }

    try:
        col = mw.col
        today_date = date.today()

        # Check cache: if max(id) and today_date have not changed, return cached data immediately
        try:
            current_max_id = col.db.scalar("SELECT max(id) FROM revlog") or 0
        except Exception:
            current_max_id = 0

        global _HEATMAP_CACHE
        if (
            _HEATMAP_CACHE["data"] is not None
            and _HEATMAP_CACHE["max_id"] == current_max_id
            and _HEATMAP_CACHE["date"] == today_date
        ):
            # Return a shallow copy with updated today if needed
            return dict(_HEATMAP_CACHE["data"])

        try:
            if hasattr(col, "get_config"):
                rollover_hours = col.get_config("rollover", 4)
            else:
                rollover_hours = col.conf.get("rollover", 4)
        except Exception:
            rollover_hours = 4
        if rollover_hours is None:
            rollover_hours = 4
        rollover_sec = int(rollover_hours * 3600)

        # 52 weeks = 364 days back from today
        start_date = today_date - timedelta(days=364)

        # Index optimization: filter by id >= min_id_ms (past 2 years / 730 days) to leverage B-tree index
        # and prevent full-table scans across years of old reviews
        min_id_ms = int(time.time() - (730 * 86400)) * 1000

        query = """
            SELECT
                STRFTIME('%Y-%m-%d', (id / 1000) - ?, 'unixepoch', 'localtime') as day_key,
                COUNT() as cnt
            FROM revlog
            WHERE type IN (0,1,2,3) AND id >= ?
            GROUP BY day_key
            ORDER BY day_key ASC
        """
        rows = col.db.all(query, rollover_sec, min_id_ms)

        calendar = {row[0]: row[1] for row in rows if row[0]}

        # Lifetime total reviews count (fast indexed count)
        total_revs = col.db.scalar("SELECT count() FROM revlog WHERE type IN (0,1,2,3)") or sum(calendar.values())
        max_rev = max(calendar.values()) if calendar else 0

        from .stats_engine import compute_review_streak
        streak = compute_review_streak()

        result = {
            "calendar": calendar,
            "streak": streak,
            "total_reviews": total_revs,
            "max_reviews": max_rev,
            "today": today_date.isoformat(),
            "start_date": start_date.isoformat(),
            "start_weekday": start_date.weekday(),
        }

        # Save to cache
        _HEATMAP_CACHE["max_id"] = current_max_id
        _HEATMAP_CACHE["date"] = today_date
        _HEATMAP_CACHE["data"] = result

        return dict(result)
    except Exception as e:
        print(f"[AnkiBiotic] Error generating heatmap data: {e}")
        return {
            "calendar": {},
            "streak": 0,
            "total_reviews": 0,
            "max_reviews": 0,
            "today": date.today().isoformat(),
            "start_weekday": 0,
        }
