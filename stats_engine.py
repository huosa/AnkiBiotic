"""
AnkiBiotic - Real-time statistics calculator
Retention, Pace (cards/sec), Time, Studied, and Streak metrics.
"""

from typing import Dict, Any, Tuple
from datetime import datetime, date, timedelta
import time
from aqt import mw

_STREAK_CACHE = {
    "max_id": None,
    "date": None,
    "streak": 0
}

def get_stats_data(lang: str = "auto") -> Dict[str, Any]:
    """
    Computes real-time review stats from revlog:
    - studied_today
    - time_today_seconds
    - time_today_formatted
    - pace (cards/sec or sec/card)
    - retention (percentage of successful reviews today)
    - streak (consecutive days of reviews)
    - counts: new, learn, review
    """
    try:
        from .i18n import get_t
    except (ImportError, ValueError):
        from i18n import get_t
    t = get_t(lang)

    if not mw or not mw.col:
        return {
            "studied": 0,
            "time_formatted": t.get("time_zero", "0 min"),
            "time_seconds": 0,
            "pace_cards_per_sec": 0.0,
            "pace_sec_per_card": 0.0,
            "retention": "0%",
            "streak": 0,
            "new_count": 0,
            "learn_count": 0,
            "due_count": 0,
        }

    col = mw.col
    day_cutoff = col.sched.day_cutoff
    if callable(day_cutoff):
        day_cutoff = day_cutoff()
    day_cutoff_ms = (int(day_cutoff) - 86400) * 1000

    # 1. Reviews today: Count & Time
    # type IN (0,1,2,3) = learn, review, relearn, cram
    rev_data = col.db.first(
        """
        SELECT 
            count(), 
            sum(time)/1000.0,
            sum(case when ease > 1 then 1 else 0 end)
        FROM revlog 
        WHERE type IN (0,1,2,3) AND id > ?
        """,
        day_cutoff_ms
    ) or (0, 0.0, 0)

    studied_today = rev_data[0] or 0
    time_seconds = float(rev_data[1] or 0.0)
    successful_reviews = rev_data[2] or 0

    # Retention calculation
    if studied_today > 0:
        retention_val = (successful_reviews / studied_today) * 100.0
        retention_str = f"{retention_val:.1f}%"
    else:
        retention_str = "0%"

    # Pace calculation
    if time_seconds > 0 and studied_today > 0:
        cards_per_sec = studied_today / time_seconds
        sec_per_card = time_seconds / studied_today
    else:
        cards_per_sec = 0.0
        sec_per_card = 0.0

    # Time formatted
    minutes = int(time_seconds // 60)
    hours = int(minutes // 60)
    rem_min = minutes % 60
    if hours > 0:
        time_str = t.get("time_hours_min", "{hours}h {mins}m").format(hours=hours, mins=rem_min)
    else:
        time_str = t.get("time_mins", "{mins} min").format(mins=minutes)


    # 2. Streak calculation (consecutive days with reviews)
    streak = compute_review_streak()

    # 3. Deck summary counts (due, new, learn) across all decks
    try:
        if hasattr(col.sched, "deck_due_tree"):
            tree = col.sched.deck_due_tree()
            new_c = sum(getattr(c, "new_count", 0) for c in tree.children)
            learn_c = sum(getattr(c, "learn_count", 0) for c in tree.children)
            due_c = sum(getattr(c, "review_count", 0) for c in tree.children)
        else:
            counts = col.db.first(
                """
                SELECT 
                    sum(case when queue IN (1, 3) then 1 else 0 end),
                    sum(case when queue = 2 and due <= ? then 1 else 0 end),
                    sum(case when queue = 0 then 1 else 0 end)
                FROM cards
                """,
                col.sched.today
            ) or (0, 0, 0)
            learn_c = counts[0] or 0
            due_c = counts[1] or 0
            new_c = counts[2] or 0
    except Exception:
        learn_c = due_c = new_c = 0

    return {
        "studied": studied_today,
        "time_formatted": time_str,
        "time_seconds": round(time_seconds, 1),
        "pace_cards_per_sec": round(cards_per_sec, 2),
        "pace_sec_per_card": round(sec_per_card, 1),
        "retention": retention_str,
        "streak": streak,
        "new_count": new_c,
        "learn_count": learn_c,
        "due_count": due_c,
    }

def get_upcoming_forecast(days: int = 7, lang: str = "ar") -> Dict[str, Any]:
    """
    Computes upcoming reviews forecast for the next 7 days.
    Uses indexed queries on `queue` and `due` to minimize memory and execution time.
    """
    if not mw or not mw.col:
        return {"items": [], "total_7days": 0, "due_tomorrow": 0, "daily_avg": 0, "max_due": 0}

    col = mw.col
    try:
        today_int = col.sched.today
        today_date = date.today()

        end_int = today_int + days
        rows = col.db.all(
            "SELECT due, count() FROM cards WHERE queue = 2 AND due > ? AND due <= ? GROUP BY due",
            today_int, end_int
        )
        due_map = {row[0]: row[1] for row in rows}

        try:
            from .i18n import get_t
        except (ImportError, ValueError):
            from i18n import get_t
        t = get_t(lang)

        wd_list = t.get("weekdays_mon", ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"])

        items = []
        total_7 = 0
        due_tomorrow = 0
        max_due = 1

        for offset in range(1, days + 1):
            target_int = today_int + offset
            target_date = today_date + timedelta(days=offset)
            cnt = due_map.get(target_int, 0)
            total_7 += cnt
            if offset == 1:
                due_tomorrow = cnt
                label = t.get("tomorrow", "Tomorrow")
            else:
                label = wd_list[target_date.weekday()]

            if cnt > max_due:
                max_due = cnt

            items.append({
                "offset": offset,
                "label": label,
                "date_str": target_date.strftime("%Y-%m-%d"),
                "display_date": target_date.strftime("%d/%m"),
                "due": cnt
            })

        for it in items:
            it["bar_pct"] = max(12, int((it["due"] / max_due) * 100)) if max_due > 0 else 12

        daily_avg = round(total_7 / days, 1) if days > 0 else 0

        return {
            "items": items,
            "total_7days": total_7,
            "due_tomorrow": due_tomorrow,
            "daily_avg": daily_avg,
            "max_due": max_due
        }
    except Exception as e:
        print(f"[AnkiBiotic] Forecast error: {e}")
        return {"items": [], "total_7days": 0, "due_tomorrow": 0, "daily_avg": 0, "max_due": 0}

def compute_review_streak() -> int:
    """Calculate the consecutive daily streak of study with caching and indexed query."""
    if not mw or not mw.col:
        return 0

    try:
        col = mw.col
        curr = date.today()

        try:
            current_max_id = col.db.scalar("SELECT max(id) FROM revlog") or 0
        except Exception:
            current_max_id = 0

        global _STREAK_CACHE
        if (
            _STREAK_CACHE["max_id"] == current_max_id
            and _STREAK_CACHE["date"] == curr
        ):
            return _STREAK_CACHE["streak"]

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

        # Optimization: Filter by id >= past 400 days to leverage index on id
        # and prevent full-table scan on huge collections
        min_streak_ms = int(time.time() - (400 * 86400)) * 1000

        rows = col.db.all(
            """
            SELECT DISTINCT
                STRFTIME('%Y-%m-%d', (id / 1000) - ?, 'unixepoch', 'localtime') as study_day
            FROM revlog
            WHERE type IN (0,1,2,3) AND id >= ?
            ORDER BY study_day DESC
            LIMIT 365
            """,
            rollover_sec,
            min_streak_ms
        )

        if not rows:
            _STREAK_CACHE["max_id"] = current_max_id
            _STREAK_CACHE["date"] = curr
            _STREAK_CACHE["streak"] = 0
            return 0

        study_dates = {r[0] for r in rows if r[0]}
        today_iso = curr.isoformat()
        yesterday_iso = (curr - timedelta(days=1)).isoformat()

        # Streak can continue from today or yesterday
        streak = 0
        if today_iso in study_dates:
            check_date = curr
        elif yesterday_iso in study_dates:
            check_date = curr - timedelta(days=1)
        else:
            _STREAK_CACHE["max_id"] = current_max_id
            _STREAK_CACHE["date"] = curr
            _STREAK_CACHE["streak"] = 0
            return 0

        while check_date.isoformat() in study_dates:
            streak += 1
            check_date -= timedelta(days=1)

        _STREAK_CACHE["max_id"] = current_max_id
        _STREAK_CACHE["date"] = curr
        _STREAK_CACHE["streak"] = streak
        return streak
    except Exception as e:
        print(f"[AnkiBiotic] Error computing streak: {e}")
        return 0

def calculate_eta(stats: Dict[str, Any], lang: str = "ar") -> Dict[str, Any]:
    """
    Computes estimated finish time and remaining duration based on remaining due cards
    and current pace (sec/card).
    """
    try:
        from .i18n import get_t
    except (ImportError, ValueError):
        import sys, os
        _d = os.path.dirname(__file__)
        if _d not in sys.path:
            sys.path.insert(0, _d)
        from i18n import get_t

    t = get_t(lang)

    total_due = stats.get("due_count", 0) + stats.get("learn_count", 0) + stats.get("new_count", 0)
    if total_due <= 0:
        return {
            "all_done": True,
            "total_due": 0,
            "remaining_sec": 0,
            "remaining_str": "0 " + t.get("min_unit", "د"),
            "finish_clock": "",
            "display_text": t.get("eta_all_done", "أكملت جميع بطاقات اليوم! 🌟")
        }

    pace_sec = stats.get("pace_sec_per_card", 0.0)
    if not pace_sec or pace_sec <= 0.5:
        pace_sec = 8.0  # sensible default of 8 seconds per card

    remaining_sec = int(total_due * pace_sec)
    rem_min = int(remaining_sec // 60)
    rem_hr = int(rem_min // 60)
    leftover_min = rem_min % 60

    if rem_hr > 0:
        rem_str = t.get("eta_hours_min", "{hours}h {mins}m").format(hours=rem_hr, mins=leftover_min)
    else:
        rem_str = t.get("eta_mins", "{mins} min").format(mins=rem_min)

    finish_dt = datetime.now() + timedelta(seconds=remaining_sec)
    ampm = t.get("am", "AM") if finish_dt.hour < 12 else t.get("pm", "PM")
    hour_12 = (finish_dt.hour % 12) or 12
    finish_clock = f"{hour_12:02d}:{finish_dt.minute:02d} {ampm}"

    eta_tmpl = t.get("eta_remaining", "متبقي تقريباً {time}")
    rem_label = eta_tmpl.format(time=rem_str)
    display_text = f"⏰ {finish_clock} ({rem_label})"

    return {
        "all_done": False,
        "total_due": total_due,
        "remaining_sec": remaining_sec,
        "remaining_str": rem_str,
        "finish_clock": finish_clock,
        "display_text": display_text
    }

def compute_badges(stats: Dict[str, Any], total_reviews_ever: int = 0, lang: str = "ar") -> list:
    """
    Computes the status and progress of all badges and achievements.
    Returns a list of dicts with: id, title, desc, icon, unlocked, progress_str.
    """
    try:
        from .i18n import get_t
    except (ImportError, ValueError):
        import sys, os
        _d = os.path.dirname(__file__)
        if _d not in sys.path:
            sys.path.insert(0, _d)
        from i18n import get_t

    t = get_t(lang)

    streak = stats.get("streak", 0)
    studied = stats.get("studied", 0)
    time_seconds = stats.get("time_seconds", 0.0)
    pace = stats.get("pace_sec_per_card", 0.0)
    due_remaining = stats.get("due_count", 0) + stats.get("learn_count", 0)

    try:
        ret_val = float(str(stats.get("retention", "0")).replace("%", ""))
    except Exception:
        ret_val = 0.0

    # Read daily goal from config
    try:
        from .config import load_config
        cfg = load_config()
        goal_cards = int(cfg.get("daily_goal_cards", 100))
    except Exception:
        goal_cards = 100

    # Check review times for early bird / night owl using fast EXISTS queries
    early_bird_unlocked = False
    night_owl_unlocked = False
    if mw and hasattr(mw, "col") and mw.col:
        try:
            day_cutoff = mw.col.sched.day_cutoff
            if callable(day_cutoff):
                day_cutoff = day_cutoff()
            day_cutoff_ms = (int(day_cutoff) - 86400) * 1000
            early_bird_unlocked = bool(mw.col.db.scalar(
                "SELECT 1 FROM revlog WHERE id > ? AND type IN (0,1,2,3) "
                "AND CAST(strftime('%H', (id / 1000), 'unixepoch', 'localtime') AS INTEGER) < 8 LIMIT 1",
                day_cutoff_ms
            ))
            night_owl_unlocked = bool(mw.col.db.scalar(
                "SELECT 1 FROM revlog WHERE id > ? AND type IN (0,1,2,3) "
                "AND CAST(strftime('%H', (id / 1000), 'unixepoch', 'localtime') AS INTEGER) >= 23 LIMIT 1",
                day_cutoff_ms
            ))
        except Exception:
            pass

    badges_defs = [
        # --- Streaks ---
        {
            "id": "streak_3",
            "title": t.get("badge_streak_3", "شعلة البداية"),
            "desc": t.get("badge_streak_3_desc", "استمرارية لـ 3 أيام متواصلة"),
            "icon": "🔥",
            "unlocked": streak >= 3,
            "progress_str": f"{min(streak, 3)}/3 {t.get('days', 'أيام')}"
        },
        {
            "id": "streak_7",
            "title": t.get("badge_streak_7", "بطل الأسبوع"),
            "desc": t.get("badge_streak_7_desc", "استمرارية لـ 7 أيام متواصلة"),
            "icon": "⚡",
            "unlocked": streak >= 7,
            "progress_str": f"{min(streak, 7)}/7 {t.get('days', 'أيام')}"
        },
        {
            "id": "streak_30",
            "title": t.get("badge_streak_30", "أسطورة الشهر"),
            "desc": t.get("badge_streak_30_desc", "استمرارية لـ 30 يوماً متواصلاً"),
            "icon": "👑",
            "unlocked": streak >= 30,
            "progress_str": f"{min(streak, 30)}/30 {t.get('days', 'أيام')}"
        },
        {
            "id": "streak_100",
            "title": t.get("badge_streak_100", "المئوية الذهبية"),
            "desc": t.get("badge_streak_100_desc", "استمرارية أسطورية لـ 100 يوم"),
            "icon": "🏆",
            "unlocked": streak >= 100,
            "progress_str": f"{min(streak, 100)}/100 {t.get('days', 'أيام')}"
        },
        {
            "id": "streak_180",
            "title": t.get("badge_streak_180", "نصف عام أسطوري"),
            "desc": t.get("badge_streak_180_desc", "استمرارية لـ 180 يوماً متواصلاً دون انقطاع"),
            "icon": "🌟",
            "unlocked": streak >= 180,
            "progress_str": f"{min(streak, 180)}/180 {t.get('days', 'أيام')}"
        },
        {
            "id": "streak_365",
            "title": t.get("badge_streak_365", "الماسة السنوية"),
            "desc": t.get("badge_streak_365_desc", "إكمال عام كامل (365 يوماً) من المذاكرة اليومية"),
            "icon": "💎",
            "unlocked": streak >= 365,
            "progress_str": f"{min(streak, 365)}/365 {t.get('days', 'أيام')}"
        },

        # --- Lifetime Reviews ---
        {
            "id": "century_club",
            "title": t.get("badge_century_club", "نادي الألفية"),
            "desc": t.get("badge_century_club_desc", "تجاوز 1,000 مراجعة إجمالية"),
            "icon": "🎖️",
            "unlocked": total_reviews_ever >= 1000,
            "progress_str": f"{min(total_reviews_ever, 1000)}/1000"
        },
        {
            "id": "century_5k",
            "title": t.get("badge_century_5k", "المحارب المتقدم"),
            "desc": t.get("badge_century_5k_desc", "تجاوز 5,000 مراجعة إجمالية في مسيرتك"),
            "icon": "⚔️",
            "unlocked": total_reviews_ever >= 5000,
            "progress_str": f"{min(total_reviews_ever, 5000)}/5000"
        },
        {
            "id": "century_10k",
            "title": t.get("badge_century_10k", "سيد البطاقات"),
            "desc": t.get("badge_century_10k_desc", "تجاوز 10,000 مراجعة إجمالية"),
            "icon": "👑",
            "unlocked": total_reviews_ever >= 10000,
            "progress_str": f"{min(total_reviews_ever, 10000)}/10000"
        },
        {
            "id": "century_50k",
            "title": t.get("badge_century_50k", "أسطورة الذاكرة"),
            "desc": t.get("badge_century_50k_desc", "تجاوز 50,000 مراجعة إجمالية"),
            "icon": "🌌",
            "unlocked": total_reviews_ever >= 50000,
            "progress_str": f"{min(total_reviews_ever, 50000)}/50000"
        },

        # --- Daily Grind & Stamina ---
        {
            "id": "scholar",
            "title": t.get("badge_scholar", "القارئ الشغوف"),
            "desc": t.get("badge_scholar_desc", "مراجعة 100 بطاقة أو أكثر اليوم"),
            "icon": "📚",
            "unlocked": studied >= 100,
            "progress_str": f"{min(studied, 100)}/100"
        },
        {
            "id": "beast_mode",
            "title": t.get("badge_beast_mode", "الوحش الدراسي"),
            "desc": t.get("badge_beast_mode_desc", "مراجعة 250 بطاقة أو أكثر في يوم واحد"),
            "icon": "🦁",
            "unlocked": studied >= 250,
            "progress_str": f"{min(studied, 250)}/250"
        },
        {
            "id": "marathon",
            "title": t.get("badge_marathon", "الماراثون الفولاذي"),
            "desc": t.get("badge_marathon_desc", "دراسة أكثر من 60 دقيقة فعلية اليوم"),
            "icon": "🌋",
            "unlocked": time_seconds >= 3600,
            "progress_str": f"{int(time_seconds // 60)}/60 {t.get('min_unit', 'د')}"
        },
        {
            "id": "goal_crusher",
            "title": t.get("badge_goal_crusher", "الهدف المحقق"),
            "desc": t.get("badge_goal_crusher_desc", "إنجاز 100% من هدف الدراسة اليومي"),
            "icon": "🎯",
            "unlocked": studied >= goal_cards and goal_cards > 0,
            "progress_str": f"{min(studied, goal_cards)}/{goal_cards}"
        },

        # --- Accuracy & Mastery ---
        {
            "id": "sniper",
            "title": t.get("badge_sniper", "قناص الدقة"),
            "desc": t.get("badge_sniper_desc", "تحقيق نسبة دقة 90% فأعلى اليوم"),
            "icon": "🎯",
            "unlocked": studied >= 10 and ret_val >= 90.0,
            "progress_str": f"{ret_val:.1f}% ({studied} {t.get('reviews', 'مراجعة')})"
        },
        {
            "id": "flawless",
            "title": t.get("badge_flawless", "العلامة الكاملة"),
            "desc": t.get("badge_flawless_desc", "تحقيق نسبة دقة 100% (20 بطاقة فأكثر)"),
            "icon": "💯",
            "unlocked": studied >= 20 and ret_val >= 99.9,
            "progress_str": f"{ret_val:.1f}% ({studied}/20)"
        },
        {
            "id": "clean_slate",
            "title": t.get("badge_clean_slate", "تصفير الرزم"),
            "desc": t.get("badge_clean_slate_desc", "إنهاء جميع البطاقات المستحقة لليوم"),
            "icon": "🧹",
            "unlocked": due_remaining == 0 and studied >= 5,
            "progress_str": t.get("badge_status_all_clear", "✅ All clear") if (due_remaining == 0 and studied >= 5) else f"{due_remaining} {t.get('stat_due', 'Due')}"
        },

        # --- Speed & Rhythm ---
        {
            "id": "speed",
            "title": t.get("badge_speed", "السرعة الخارقة"),
            "desc": t.get("badge_speed_desc", "معدل سرعة أقل من 6 ثوانٍ للبطاقة"),
            "icon": "🚀",
            "unlocked": studied >= 10 and 0 < pace <= 6.0,
            "progress_str": f"{pace:.1f} {t.get('stat_pace_unit', 'ث/بطاقة')}"
        },
        {
            "id": "lightning",
            "title": t.get("badge_lightning", "البرق الخاطف"),
            "desc": t.get("badge_lightning_desc", "سرعة أقل من 4 ثوانٍ مع دقة تفوق 85%"),
            "icon": "⚡",
            "unlocked": studied >= 15 and 0 < pace <= 4.0 and ret_val >= 85.0,
            "progress_str": f"{pace:.1f}s • {ret_val:.0f}%"
        },

        # --- Habits & Timings ---
        {
            "id": "early_bird",
            "title": t.get("badge_early_bird", "طائر الصباح"),
            "desc": t.get("badge_early_bird_desc", "إتمام جلسة مراجعة قبل الساعة 8 صباحاً"),
            "icon": "🌅",
            "unlocked": early_bird_unlocked,
            "progress_str": t.get("badge_status_today", "✅ Today") if early_bird_unlocked else t.get("badge_before_8am", "Before 8:00 AM")
        },
        {
            "id": "night_owl",
            "title": t.get("badge_night_owl", "بومة الليل"),
            "desc": t.get("badge_night_owl_desc", "إتمام جلسة مراجعة بعد الساعة 11 مساءً"),
            "icon": "🦉",
            "unlocked": night_owl_unlocked,
            "progress_str": t.get("badge_status_today", "✅ Today") if night_owl_unlocked else t.get("badge_after_11pm", "After 11:00 PM")
        },

        # --- Antibiotic Med Badges (منظومة المضادات الحيوية السريرية) ---
        {
            "id": "med_penicillin",
            "title": t.get("badge_med_penicillin", "جرعة البنسلين"),
            "desc": t.get("badge_med_penicillin_desc", "إتمام الجرعة الأساسية بمراجعة 30 بطاقة اليوم"),
            "icon": "💊",
            "unlocked": studied >= 30,
            "progress_str": f"{min(studied, 30)}/30"
        },
        {
            "id": "med_azithromycin",
            "title": t.get("badge_med_azithromycin", "أزيثروميسين السريع"),
            "desc": t.get("badge_med_azithromycin_desc", "سرعة فائقة (أقل من 5 ثوانٍ للبطاقة مع 20+ مراجعة)"),
            "icon": "⚡",
            "unlocked": studied >= 20 and 0 < pace <= 5.0,
            "progress_str": f"{pace:.1f}s ({min(studied, 20)}/20)"
        },
        {
            "id": "med_vancomycin",
            "title": t.get("badge_med_vancomycin", "فانكومايسين الخط الأخير"),
            "desc": t.get("badge_med_vancomycin_desc", "جلسة علاج مكثفة (150 بطاقة أو أكثر من 45 دقيقة دراسة)"),
            "icon": "🛡️",
            "unlocked": studied >= 150 or time_seconds >= 2700,
            "progress_str": f"{min(studied, 150)}/150 | {int(time_seconds // 60)}/45 {t.get('min_unit', 'د')}"
        },
        {
            "id": "med_broad_spectrum",
            "title": t.get("badge_med_broad_spectrum", "مضاد واسع الطيف"),
            "desc": t.get("badge_med_broad_spectrum_desc", "تغطية شاملة ومناعة صلبة (دقة 92% فأكثر مع 40+ بطاقة)"),
            "icon": "🧬",
            "unlocked": studied >= 40 and ret_val >= 92.0,
            "progress_str": f"{ret_val:.1f}% ({min(studied, 40)}/40)"
        },
        {
            "id": "med_vaccine",
            "title": t.get("badge_med_vaccine", "لقاح الاستمرارية"),
            "desc": t.get("badge_med_vaccine_desc", "تعزيز المناعة المعرفية بدراسة 5 أيام متتالية دون انقطاع"),
            "icon": "💉",
            "unlocked": streak >= 5,
            "progress_str": f"{min(streak, 5)}/5 {t.get('days', 'أيام')}"
        },
        {
            "id": "med_culture_negative",
            "title": t.get("badge_med_culture_negative", "مزرعة سالبة (تعقيم كامل)"),
            "desc": t.get("badge_med_culture_negative_desc", "القضاء على العدوى بتصفير الرزم بالكامل (15+ بطاقة اليوم)"),
            "icon": "🧪",
            "unlocked": due_remaining == 0 and studied >= 15,
            "progress_str": t.get("badge_status_sterile", "✅ Sterile") if (due_remaining == 0 and studied >= 15) else f"{due_remaining} {t.get('stat_due', 'Due')}"
        },
    ]

    return badges_defs

