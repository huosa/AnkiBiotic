"""
AnkiBiotic - Dashboard Renderer
Assembles Dashboard (Left) + Sidebar (Right), Live Stats,
52-Week Heatmap, Coffee Mocha & Multi-Themes, Goals, ETA,
Badges Strip, Day Details Modal, and Deck Tree.
"""

import os
import json
import html
from datetime import datetime, date, timedelta
from aqt import mw
from aqt.deckbrowser import DeckBrowser

from .config import (
    load_config, get_user_avatar_html, get_font_info, get_font_face_css,
    get_calendar_events, get_event_categories, get_calendar_events_settings,
    get_brand_badge_html
)
from .stats_engine import get_stats_data, calculate_eta, compute_badges, get_upcoming_forecast
from .heatmap_engine import get_ankibiotic_heatmap_data
from .deck_tree import build_ankibiotic_deck_tree
from .i18n import get_t, resolve_lang, get_js_locale

def get_avatar_svg() -> str:
    """Returns elegant gold-accented avatar SVG."""
    return """
    <svg viewBox="0 0 100 100" fill="none" xmlns="http://www.w3.org/2000/svg">
        <circle cx="50" cy="50" r="46" stroke="var(--ab-gold)" stroke-width="3" fill="var(--ab-card-inset)"/>
        <circle cx="50" cy="38" r="16" fill="var(--ab-gold)"/>
        <path d="M26 78C26 64.7452 36.7452 54 50 54C63.2548 54 74 64.7452 74 78V84H26V78Z" fill="var(--ab-accent)"/>
    </svg>
    """

# Cache for static web assets to prevent disk I/O on every page render
_CSS_CACHE = None
_JS_CACHE = None

def get_web_assets(addon_dir: str):
    global _CSS_CACHE, _JS_CACHE
    if _CSS_CACHE is None:
        css_path = os.path.join(addon_dir, "web", "style.css")
        if os.path.exists(css_path):
            try:
                with open(css_path, "r", encoding="utf-8") as f:
                    _CSS_CACHE = f.read()
            except Exception:
                _CSS_CACHE = ""
        else:
            _CSS_CACHE = ""

    if _JS_CACHE is None:
        js_path = os.path.join(addon_dir, "web", "ankibiotic.js")
        if os.path.exists(js_path):
            try:
                with open(js_path, "r", encoding="utf-8") as f:
                    _JS_CACHE = f.read()
            except Exception:
                _JS_CACHE = ""
        else:
            _JS_CACHE = ""

    return _CSS_CACHE, _JS_CACHE

def render_ankibiotic_deck_browser(self: DeckBrowser, reuse: bool = False) -> None:
    """
    Primary entry point replacing DeckBrowser._renderPage with AnkiBiotic Dashboard.
    """
    # 1. Clear any contents in DeckBrowser's bottom bar and detach previous handlers
    if hasattr(self, "bottom") and self.bottom:
        try:
            self.bottom.draw("")
        except Exception:
            pass

    # 2. Force collapse and hide mw.bottomWeb
    if mw and hasattr(mw, "bottomWeb") and mw.bottomWeb:
        try:
            mw.bottomWeb.setHtml("<!DOCTYPE html><html><head><style>html,body{background:transparent;margin:0;padding:0;overflow:hidden;}</style></head><body></body></html>")
            mw.bottomWeb.setFixedHeight(0)
            mw.bottomWeb.setMaximumHeight(0)
            mw.bottomWeb.hide()
        except Exception:
            pass

    cfg = load_config()
    lang = resolve_lang(cfg.get("language", "auto"))
    t = get_t(lang)
    lite_mode = cfg.get('lite_mode', False)

    stats = get_stats_data(lang=lang)
    heatmap_data = get_ankibiotic_heatmap_data()
    heatmap_data["lang"] = lang
    heatmap_data["lite_mode"] = lite_mode
    heatmap_data["weeks_limit"] = 26 if lite_mode else 52
    heatmap_data["events"] = get_calendar_events(cfg)

    raw_cats = get_event_categories(cfg)
    localized_cats = []
    for c in raw_cats:
        c_copy = dict(c)
        cid = c_copy.get("id", "")
        if f"cat_{cid}" in t:
            c_copy["name"] = t[f"cat_{cid}"]
            c_copy["name_en"] = t[f"cat_{cid}"]
        elif lang != "ar" and c_copy.get("name_en"):
            c_copy["name"] = c_copy["name_en"]
        localized_cats.append(c_copy)
    heatmap_data["categories"] = localized_cats
    heatmap_data["events_settings"] = get_calendar_events_settings(cfg)

    # Base web assets path (loaded via memory cache)
    addon_dir = os.path.dirname(__file__)
    css_content, js_content = get_web_assets(addon_dir)

    # Dynamic Deck Tree with localization (also syncs DeckBrowser._render_data.tree)
    deck_tree_html = build_ankibiotic_deck_tree(lang=lang, deck_browser=self)

    # User profile metadata
    default_name = t.get("default_user_name", "Learner")
    default_sub = t.get("default_profile_subtitle", "Medical Student & Avid Reviewer")
    raw_name = str(cfg.get("user_name", "")).strip()
    raw_sub = str(cfg.get("profile_subtitle", "")).strip()
    if not raw_name or raw_name in ("المستخدم", "User", "Learner"):
        raw_name = default_name
    if not raw_sub or raw_sub in ("طالب علم ومراجع متميز", "Avid Scholar & Continuous Learner"):
        raw_sub = default_sub
    user_name = html.escape(raw_name)
    profile_subtitle = html.escape(raw_sub)
    avatar_html = get_user_avatar_html(cfg)

    # Theme body class & performance lite mode
    theme = cfg.get('theme', 'sapphire_platinum')
    lite_class = " ab-lite-mode" if lite_mode else ""
    body_class = f'theme-{theme}{lite_class}'
    brand_badge_html = get_brand_badge_html(cfg, addon_dir)
    raw_app_title = html.escape(t.get('app_title', 'AnkiBiotic'))
    app_title_html = raw_app_title.replace(
        'AnkiBiotic',
        '<span class="ab-brand-wordmark"><span class="ab-wordmark-anki">Anki</span><span class="ab-wordmark-biotic">Biotic</span></span>',
        1,
    )

    # Total due across all types
    total_due = stats.get('due_count', 0) + stats.get('new_count', 0) + stats.get('learn_count', 0)

    # Configurable Quick Nav Bar
    quick_nav_html = ""
    if cfg.get("show_quick_nav", True):
        quick_nav_html = f"""
                <!-- Quick Navigation Bar -->
                <div class="quick-nav-bar">
                    <button class="quick-btn" onclick="pycmd('browse')" title="{t['browse_title']}">
                        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                            <circle cx="11" cy="11" r="8"></circle>
                            <line x1="21" y1="21" x2="16.65" y2="16.65"></line>
                        </svg>
                        <span>{t['browse']}</span>
                    </button>
                    <button class="quick-btn" onclick="pycmd('stats')" title="{t['stats_title']}">
                        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                            <line x1="18" y1="20" x2="18" y2="10"></line>
                            <line x1="12" y1="20" x2="12" y2="4"></line>
                            <line x1="6" y1="20" x2="6" y2="14"></line>
                        </svg>
                        <span>{t['stats']}</span>
                    </button>
                    <button class="quick-btn" onclick="pycmd('sync')" title="{t['sync_title']}">
                        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                            <polyline points="23 4 23 10 17 10"></polyline>
                            <polyline points="1 20 1 14 7 14"></polyline>
                            <path d="M3.51 9a9 9 0 0 1 14.85-3.36L23 10M1 14l4.64 4.36A9 9 0 0 0 20.49 15"></path>
                        </svg>
                        <span>{t['sync']}</span>
                    </button>
                    <button class="quick-btn" onclick="pycmd('openAnkiBioticSettings')" title="{t['settings_title']}">
                        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                            <circle cx="12" cy="12" r="3"></circle>
                            <path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1 0 2.83 2 2 0 0 1-2.83 0l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-2 2 2 2 0 0 1-2-2v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83 0 2 2 0 0 1 0-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1-2-2 2 2 0 0 1 2-2h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 0-2.83 2 2 0 0 1 2.83 0l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 2-2 2 2 0 0 1 2 2v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 0 2 2 0 0 1 0 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 2 2 2 2 0 0 1-2 2h-.09a1.65 1.65 0 0 0-1.51 1z"></path>
                        </svg>
                        <span>{t['settings']}</span>
                    </button>
                </div>
        """

    # Configurable Streak Badge
    show_streak = cfg.get("show_streak", True)
    streak_header_html = f"""
                    <div class="header-status-pill">
                        <span class="status-dot"></span>
                        <span>🔥 {stats['streak']} {t['streak_pill']}</span>
                    </div>
    """ if show_streak else ""

    # Estimated Finish Time (ETA)
    show_eta = cfg.get("show_eta", True)
    eta_header_html = ""
    if show_eta:
        eta_info = calculate_eta(stats, lang=lang)
        eta_header_html = f"""
                    <div class="header-status-pill eta-pill" title="{eta_info.get('display_text', '')}">
                        <span>{eta_info.get('display_text', '')}</span>
                    </div>
        """

    streak_footer_html = f"""
                        <div class="streak-badge">
                            <span>🔥 {t['streak_label']}{stats['streak']} {t['days']}</span>
                        </div>
    """ if show_streak else ""

    # Daily Study Goal & Progress
    goal_html = ""
    if cfg.get("daily_goal_enabled", True):
        goal_target = int(cfg.get("daily_goal_cards", 100))
        studied = stats.get("studied", 0)
        pct = min(100, int((studied / goal_target) * 100)) if goal_target > 0 else 100
        is_achieved = studied >= goal_target and goal_target > 0
        achieved_badge = f'<div class="goal-achieved-badge">{t["goal_achieved"]}</div>' if is_achieved else ""
        progress_text = t["goal_progress"].format(studied=studied, goal=goal_target, percent=pct)
        goal_html = f"""
                <!-- Daily Study Goal Card -->
                <section class="daily-goal-card {'goal-completed' if is_achieved else ''}">
                    <div class="goal-card-header">
                        <div class="goal-title-group">
                            <span class="goal-icon">🎯</span>
                            <span class="goal-title">{t['goal_title']}</span>
                        </div>
                        <span class="goal-percentage">{pct}%</span>
                    </div>
                    <div class="goal-progress-wrap">
                        <div class="goal-bar-bg">
                            <div class="goal-bar-fill" style="width: {pct}%;"></div>
                        </div>
                    </div>
                    <div class="goal-footer">
                        <span class="goal-progress-text">{progress_text}</span>
                        {achieved_badge}
                    </div>
                </section>
        """

    # Achievements & Badges Strip (Collapsible & Configurable)
    badges_strip_html = ""
    if cfg.get("show_badges", True):
        badges_list = compute_badges(stats, total_reviews_ever=heatmap_data.get("total_reviews", 0), lang=lang)
        unlocked_count = sum(1 for b in badges_list if b["unlocked"])
        badges_items = []
        for b in badges_list:
            cls = "badge-item-unlocked" if b["unlocked"] else "badge-item-locked"
            lock_icon = "" if b["unlocked"] else '<span class="lock-overlay">🔒</span>'
            tooltip = f"{b['title']} - {b['desc']} ({b['progress_str']})"
            badges_items.append(f"""
                <div class="badge-mini-item {cls}" onclick="pycmd('openAnkiBioticSettings:badges')" title="{html.escape(tooltip)}" style="cursor: pointer;">
                    <span class="badge-mini-icon">{b['icon']}</span>
                    {lock_icon}
                    <span class="badge-mini-title">{html.escape(b['title'])}</span>
                </div>
            """)

        collapsed_cls = "collapsed" if cfg.get("badges_default_collapsed", True) else ""
        badges_strip_html = f"""
                <!-- Badges & Achievements Strip (Collapsible & Under Heatmap) -->
                <section class="badges-strip-card collapsible-badges {collapsed_cls}" id="ankibiotic-badges-card">
                    <div class="badges-header" onclick="AnkiBiotic.toggleBadges()" title="{t.get('badges_toggle_hint', 'انقر للطي / العرض ▾')}">
                        <div class="badges-title">
                            <span class="badges-chevron-icon">
                                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
                                    <polyline points="6 9 12 15 18 9"></polyline>
                                </svg>
                            </span>
                            <span>🏆 {t['badges_title']}</span>
                            <span class="badges-count-pill">{unlocked_count}/{len(badges_list)} {t['badges_unlocked']}</span>
                        </div>
                        <div class="badges-header-actions">
                            <span class="badges-toggle-label">{t.get('badges_toggle_hint', 'انقر للطي / العرض ▾')}</span>
                            <button class="badges-config-btn" onclick="event.stopPropagation(); pycmd('openAnkiBioticSettings')" title="{t['settings']}">⚙️</button>
                        </div>
                    </div>
                    <div class="badges-collapsible-body" id="ankibiotic-badges-body">
                        <div class="badges-grid-mini">
                            {''.join(badges_items)}
                        </div>
                    </div>
                </section>
        """

    # Configurable Live Metrics
    stat_cards = []
    if cfg.get("show_stat_studied", True):
        stat_cards.append(f"""
                    <!-- 1. Studied -->
                    <div class="stat-card">
                        <div class="stat-card-header">
                            <span class="stat-card-label">{t['stat_studied_title']}</span>
                            <div class="stat-card-icon icon-studied">
                                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                                    <path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"></path>
                                    <path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"></path>
                                </svg>
                            </div>
                        </div>
                        <div class="stat-card-value">{stats['studied']}</div>
                        <div class="stat-card-sub">
                            <span class="sub-new">● {t['stat_new']}: {stats['new_count']}</span>
                            <span class="sub-sep">|</span>
                            <span class="sub-learn">● {t['stat_learn']}: {stats['learn_count']}</span>
                            <span class="sub-sep">|</span>
                            <span class="sub-due">● {t['stat_due']}: {stats['due_count']}</span>
                        </div>
                    </div>
        """)

    if cfg.get("show_stat_retention", True):
        stat_cards.append(f"""
                    <!-- 2. Retention -->
                    <div class="stat-card">
                        <div class="stat-card-header">
                            <span class="stat-card-label">{t['stat_retention_title']}</span>
                            <div class="stat-card-icon icon-retention">
                                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                                    <path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"></path>
                                    <polyline points="22 4 12 14.01 9 11.01"></polyline>
                                </svg>
                            </div>
                        </div>
                        <div class="stat-card-value">{stats['retention']}</div>
                        <div class="stat-card-sub">
                            <span>{t['stat_retention_sub']}</span>
                        </div>
                    </div>
        """)

    if cfg.get("show_stat_pace", True):
        stat_cards.append(f"""
                    <!-- 3. Pace -->
                    <div class="stat-card">
                        <div class="stat-card-header">
                            <span class="stat-card-label">{t['stat_pace_title']}</span>
                            <div class="stat-card-icon icon-pace">
                                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                                    <circle cx="12" cy="12" r="10"></circle>
                                    <polyline points="12 6 12 12 16 14"></polyline>
                                </svg>
                            </div>
                        </div>
                        <div class="stat-card-value">{stats['pace_sec_per_card']} <span class="stat-unit">{t['stat_pace_unit']}</span></div>
                        <div class="stat-card-sub">
                            <span>{stats['pace_cards_per_sec']} {t['stat_pace_sub']}</span>
                        </div>
                    </div>
        """)

    if cfg.get("show_stat_time", True):
        stat_cards.append(f"""
                    <!-- 4. Time -->
                    <div class="stat-card">
                        <div class="stat-card-header">
                            <span class="stat-card-label">{t['stat_time_title']}</span>
                            <div class="stat-card-icon icon-time">
                                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                                    <polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"></polygon>
                                </svg>
                            </div>
                        </div>
                        <div class="stat-card-value">{stats['time_formatted']}</div>
                        <div class="stat-card-sub">
                            <span>{t['stat_time_sub']}</span>
                        </div>
                    </div>
        """)

    stats_grid_html = ""
    if stat_cards:
        stats_grid_html = f"""
                <!-- Live Metrics Grid -->
                <section class="stats-grid">
                    {''.join(stat_cards)}
                </section>
        """

    # 7-Day Due Forecast Card (Lightweight & 4GB RAM optimized)
    forecast_html = ""
    if cfg.get("show_forecast", True):
        try:
            forecast_data = get_upcoming_forecast(days=7, lang=lang)
            forecast_bars = []
            for it in forecast_data.get("items", []):
                cnt_val = it["due"]
                is_zero = " is-zero" if cnt_val == 0 else ""
                forecast_bars.append(f"""
                    <div class="forecast-col{is_zero}" title="{it['label']} ({it['date_str']}): {cnt_val} {t.get('stat_due', 'مستحقة')}">
                        <span class="forecast-count">{cnt_val}</span>
                        <div class="forecast-bar-track">
                            <div class="forecast-bar-fill" style="height: {it['bar_pct']}%;"></div>
                        </div>
                        <span class="forecast-label">{it['label']}</span>
                        <span class="forecast-date">{it['display_date']}</span>
                    </div>
                """)

            forecast_html = f"""
                <!-- 7-Day Due Forecast Card -->
                <section class="forecast-card" id="ankibiotic-forecast-card">
                    <div class="forecast-header">
                        <div class="forecast-title-box">
                            <span class="forecast-icon">📈</span>
                            <span class="forecast-title">{t.get('forecast_title', 'توقعات المراجعات للأيام الـ 7 القادمة')}</span>
                        </div>
                        <div class="forecast-meta-pills">
                            <span class="forecast-pill highlight" title="{t.get('forecast_due_tomorrow', 'مستحق غداً: {count} بطاقة').format(count=forecast_data['due_tomorrow'])}">
                                ⏳ {t.get('forecast_due_tomorrow', 'مستحق غداً: {count} بطاقة').format(count=forecast_data['due_tomorrow'])}
                            </span>
                            <span class="forecast-pill" title="{t.get('forecast_total_7days', 'إجمالي 7 أيام: {count} بطاقة').format(count=forecast_data['total_7days'])}">
                                📅 {t.get('forecast_total_7days', 'إجمالي 7 أيام: {count} بطاقة').format(count=forecast_data['total_7days'])}
                            </span>
                        </div>
                    </div>
                    <div class="forecast-grid">
                        {''.join(forecast_bars)}
                    </div>
                </section>
            """
        except Exception as e:
            print(f"[AnkiBiotic] Error assembling forecast HTML: {e}")
            forecast_html = ""

    # Important Dates List (قائمة التواريخ المهمة القادمة)
    important_dates_html = ""
    if cfg.get("show_important_dates", True):
        try:
            today_obj = date.today()
            cat_map = {c["id"]: c for c in get_event_categories(cfg)}
            upcoming_events = []
            for ev in get_calendar_events(cfg):
                try:
                    ev_date = datetime.strptime(ev["date"], "%Y-%m-%d").date()
                    diff_days = (ev_date - today_obj).days
                    if diff_days >= 0:
                        cat = cat_map.get(ev.get("category_id"), {"id": "default", "name": "عام", "name_en": "General", "color": "#e9b872", "emoji": "📌"})
                        upcoming_events.append({
                            "id": ev["id"],
                            "date_str": ev["date"],
                            "date_obj": ev_date,
                            "diff_days": diff_days,
                            "title": html.escape(ev.get("title", "")),
                            "notes": html.escape(ev.get("notes", "")),
                            "category": cat
                        })
                except Exception:
                    continue

            upcoming_events.sort(key=lambda x: x["date_obj"])

            months_list = t.get("months_full", ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"])

            event_items_html = []
            for uev in upcoming_events[:12]:
                d_obj = uev["date_obj"]
                month_name = months_list[d_obj.month - 1]
                diff = uev["diff_days"]

                if diff == 0:
                    countdown_label = t.get("events_countdown_today", "اليوم ⚡")
                    countdown_class = "today-glow"
                elif diff == 1:
                    countdown_label = t.get("events_countdown_tomorrow", "غداً ⏳")
                    countdown_class = "tomorrow-badge"
                else:
                    countdown_label = t.get("events_countdown_days", "بعد {days} يوماً").format(days=diff)
                    countdown_class = "future-badge"

                cat_info = uev["category"]
                cid = cat_info.get("id", "")
                if f"cat_{cid}" in t:
                    cat_name = t[f"cat_{cid}"]
                elif lang == "ar":
                    cat_name = cat_info.get("name", t.get("cat_general", "General"))
                else:
                    cat_name = cat_info.get("name_en") or cat_info.get("name", t.get("cat_general", "General"))
                cat_color = cat_info.get("color", "#e9b872")
                cat_emoji = cat_info.get("emoji", "📌")

                event_items_html.append(f"""
                    <div class="important-date-item" data-date="{uev['date_str']}" data-event-id="{uev['id']}" onclick="AnkiBiotic.locateDateOnHeatmap('{uev['date_str']}')" title="{t.get('events_locate_hint', 'انقر لتحديد وتكبير اليوم على جدول الخريطة')}">
                        <div class="date-strip-indicator" style="background-color: {cat_color};"></div>
                        <div class="date-badge-box">
                            <span class="date-day-num">{d_obj.day}</span>
                            <span class="date-month-name">{month_name}</span>
                        </div>
                        <div class="date-main-content">
                            <div class="date-top-row">
                                <span class="date-cat-pill" style="background-color: {cat_color}22; color: {cat_color}; border: 1px solid {cat_color}44;">
                                    <span>{cat_emoji}</span>
                                    <span>{html.escape(cat_name)}</span>
                                </span>
                                <span class="date-countdown-pill {countdown_class}">{countdown_label}</span>
                            </div>
                            <h4 class="date-event-title">{uev['title']}</h4>
                            {f'<p class="date-event-notes">{uev["notes"]}</p>' if uev["notes"] else ''}
                        </div>
                        <div class="date-actions-group" onclick="event.stopPropagation()">
                            <button class="date-action-icon-btn locate-btn" onclick="AnkiBiotic.locateDateOnHeatmap('{uev['date_str']}')" title="{t.get('events_locate_hint', 'تحديد في الجدول')}">
                                🔍
                            </button>
                            <button class="date-action-icon-btn edit-btn" onclick="pycmd('ab_edit_event:{uev['id']}')" title="{t.get('edit', 'تعديل')}">
                                ✏️
                            </button>
                            <button class="date-action-icon-btn delete-btn" onclick="pycmd('ab_delete_event:{uev['id']}')" title="{t.get('delete', 'حذف')}">
                                🗑️
                            </button>
                        </div>
                    </div>
                """)

            count_badge_text = t.get("events_list_count", "{count} مواعيد قادمة").format(count=len(upcoming_events))
            empty_hint_html = f"""
                <div class="important-dates-empty">
                    <span class="empty-icon">🗓️</span>
                    <p>{t.get('events_list_empty', 'لا توجد مواعيد مسجلة قادمة • أضف مواعيد اختباراتك وتذكيراتك لتظهر على الجدول')}</p>
                    <button type="button" class="empty-add-btn" onclick="pycmd('ab_add_event')">
                        {t.get('events_list_add_btn', '➕ إضافة موعد جديد')}
                    </button>
                </div>
            """ if not event_items_html else ""

            important_dates_html = f"""
                <!-- Important Dates & Milestones List -->
                <section class="important-dates-card" id="ankibiotic-important-dates-card">
                    <div class="important-dates-header">
                        <div class="important-dates-title-group">
                            <span class="dates-header-icon">📌</span>
                            <h3 class="dates-header-title">{t.get('events_list_title', 'المواعيد والتواريخ المهمة القادمة')}</h3>
                            <span class="dates-count-pill">{count_badge_text}</span>
                        </div>
                        <div class="important-dates-actions">
                            <button type="button" class="add-event-quick-btn" onclick="pycmd('ab_add_event')" title="{t.get('events_list_add_btn', '➕ إضافة موعد جديد')}">
                                <span>{t.get('events_list_add_btn', '➕ إضافة موعد جديد')}</span>
                            </button>
                        </div>
                    </div>
                    <div class="important-dates-list-wrap">
                        {''.join(event_items_html)}
                        {empty_hint_html}
                    </div>
                </section>
            """
        except Exception as e:
            print(f"[AnkiBiotic] Error assembling important dates HTML: {e}")
            important_dates_html = ""

    # Heatmap default view & buttons state
    default_view = cfg.get("default_heatmap_view", "year")
    start_of_week = cfg.get("start_of_week", "sunday")
    heatmap_data["default_view"] = default_view
    heatmap_data["start_of_week"] = start_of_week

    btn_active_week = " active" if default_view == "week" else ""
    btn_active_month = " active" if default_view == "month" else ""
    btn_active_year = " active" if default_view == "year" else ""

    # Appearance options
    card_radius = int(cfg.get("card_radius", 16))
    card_opacity = float(cfg.get("card_opacity", 0.94))
    font_key = cfg.get("font_family_preset", "cairo")
    font_info = get_font_info(font_key)
    font_css = font_info.get("css", "'Cairo', 'Segoe UI', Tahoma, sans-serif")
    addon_pkg = os.path.basename(addon_dir)
    font_face_css = get_font_face_css(font_key, addon_pkg=addon_pkg)
    google_font_url = f"https://fonts.googleapis.com/css2?family={font_info['google']}&display=swap" if font_info.get("google") and not cfg.get("lite_mode", False) else ""
    google_font_tag = f'<link rel="stylesheet" href="{google_font_url}">' if google_font_url else ""
    ui_scale = float(cfg.get("ui_scale", 100)) / 100.0

    # Heatmap Day Details Modal
    day_modal_html = f"""
        <!-- Heatmap Day Details Modal -->
        <div id="ankibiotic-day-modal" class="hm-day-modal-overlay" style="display:none;" onclick="if(event.target===this) AnkiBiotic.closeDayModal();">
            <div class="hm-day-modal-card">
                <div class="hm-modal-header">
                    <h3 id="hm-modal-date-title">{t['day_details_title']}</h3>
                    <button class="hm-modal-close-btn" onclick="AnkiBiotic.closeDayModal()">✕</button>
                </div>
                <div class="hm-modal-body">
                    <div class="hm-modal-count-row">
                        <span class="hm-modal-count-val" id="hm-modal-count-val">0</span>
                        <span class="hm-modal-count-label">{t['day_details_reviews']}</span>
                    </div>
                    <div class="hm-modal-level-tag" id="hm-modal-level-tag"></div>
                    <p class="hm-modal-desc" id="hm-modal-desc"></p>

                    <!-- Events & Reminders Section -->
                    <div id="hm-modal-events-section" class="hm-modal-events-section">
                        <div class="hm-modal-events-header">
                            <span class="hm-events-title">{t.get('modal_events_title', '📌 Events & Reminders')}</span>
                            <button type="button" class="hm-modal-add-event-btn" id="hm-modal-add-event-btn">
                                {t.get('modal_add_event_btn', '➕ Add Event for This Day')}
                            </button>
                        </div>
                        <div id="hm-modal-events-list" class="hm-modal-events-list"></div>
                    </div>
                </div>
                <div class="hm-modal-footer">
                    <button class="hm-modal-browse-btn" id="hm-modal-browse-btn">
                        <span>{t['day_details_browse_btn']}</span>
                    </button>
                </div>
            </div>
        </div>
    """

    # Assemble HTML document
    full_html = f"""
    <!DOCTYPE html>
    <html lang="{lang}" dir="{t['dir']}" class="{body_class} lang-{lang}" data-theme="{theme}">
    <head>
        <meta charset="utf-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>{t['app_title']}</title>
        <link rel="preconnect" href="https://fonts.googleapis.com">
        <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
        {google_font_tag}
        <style>
            {font_face_css}
            :root, body, html {{
                --ab-radius: {card_radius}px !important;
                --ab-card-opacity: {card_opacity} !important;
                --ab-font-family: {font_css} !important;
                --ab-zoom: {ui_scale} !important;
            }}
            body {{
                font-family: var(--ab-font-family) !important;
                zoom: var(--ab-zoom, 1);
            }}
            {css_content}
        </style>
    </head>
    <body class="{body_class} lang-{lang} dir-{t['dir']}" dir="{t['dir']}" data-theme="{theme}">
        <div class="ankibiotic-app {body_class} lang-{lang} dir-{t['dir']}" dir="{t['dir']}" id="ankibiotic-app" data-theme="{theme}">

            <!-- SIDEBAR -->
            <aside class="ankibiotic-sidebar">

                <!-- Profile Card -->
                <div class="profile-section" onclick="pycmd('openAnkiBioticSettings:profile')" style="cursor: pointer;" title="{t['settings_title']}">
                    <div class="profile-avatar-box">
                        {avatar_html}
                    </div>
                    <div class="profile-meta">
                        <h2>{user_name}</h2>
                        <p>{profile_subtitle}</p>
                    </div>
                </div>

                <!-- Add Card CTA Button -->
                <button class="add-card-btn" onclick="pycmd('add')">
                    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round">
                        <line x1="12" y1="5" x2="12" y2="19"></line>
                        <line x1="5" y1="12" x2="19" y2="12"></line>
                    </svg>
                    <span>{t['add_card_btn']}</span>
                </button>

                {quick_nav_html}

                <!-- Decks Panel -->
                <div class="decks-panel">
                    <div class="decks-panel-header">
                        <div class="decks-title-group">
                            <h3>{t['decks_title']}</h3>
                            <span class="badge badge-due">{total_due} {t['due_badge']}</span>
                        </div>
                        <div class="deck-tree-tools">
                            <button type="button" class="deck-tree-tool-btn" onclick="AnkiBiotic.collapseAllDecks()" title="{t.get('deck_collapse_all', 'طي الكل')}">
                                <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><line x1="5" y1="12" x2="19" y2="12"></line></svg>
                            </button>
                            <button type="button" class="deck-tree-tool-btn" onclick="AnkiBiotic.expandAllDecks()" title="{t.get('deck_expand_all', 'توسيع الكل')}">
                                <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><line x1="12" y1="5" x2="12" y2="19"></line><line x1="5" y1="12" x2="19" y2="12"></line></svg>
                            </button>
                        </div>
                    </div>

                    <!-- Instant Deck Search Bar -->
                    <div class="deck-search-wrap">
                        <span class="deck-search-icon">
                            <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><circle cx="11" cy="11" r="8"></circle><line x1="21" y1="21" x2="16.65" y2="16.65"></line></svg>
                        </span>
                        <input type="text" id="ankibiotic-deck-search" class="deck-search-input" placeholder="{t.get('deck_search_placeholder', 'Search decks... ( / )')}" autocomplete="off" spellcheck="false" oninput="AnkiBiotic.filterDecks(this.value)">
                        <button type="button" id="deck-search-clear" class="deck-search-clear" style="display:none;" onclick="AnkiBiotic.clearDeckSearch()" title="{t.get('clear', 'Clear')}">✕</button>
                    </div>
                    <div id="deck-search-no-results" class="deck-search-empty" style="display:none;">{t.get('deck_search_no_results', 'لا توجد رزم مطابقة')}</div>

                    <div class="deck-scroll-list" id="ankibiotic-deck-tree">
                        {deck_tree_html}
                    </div>

                    <!-- Deck Actions Footer (Create, Import, Get Shared) -->
                    <div class="deck-actions-footer">
                        <button class="deck-action-btn" onclick="pycmd('ankibiotic:create_deck')" title="{t['deck_create']}">
                            <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round"><line x1="12" y1="5" x2="12" y2="19"></line><line x1="5" y1="12" x2="19" y2="12"></line></svg>
                            <span>{t['deck_create']}</span>
                        </button>
                        <button class="deck-action-btn" onclick="pycmd('ankibiotic:import_file')" title="{t['deck_import']}">
                            <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"></path><polyline points="7 10 12 15 17 10"></polyline><line x1="12" y1="15" x2="12" y2="3"></line></svg>
                            <span>{t['deck_import']}</span>
                        </button>
                        <button class="deck-action-btn" onclick="pycmd('ankibiotic:get_shared')" title="{t['deck_get_shared']}">
                            <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"></circle><line x1="2" y1="12" x2="22" y2="12"></line><path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"></path></svg>
                            <span>{t['deck_get_shared']}</span>
                        </button>
                    </div>
                </div>

            </aside>

            <!-- MAIN: DASHBOARD -->
            <main class="ankibiotic-dashboard">

                <header class="dashboard-header">
                    <div class="dashboard-title-group">
                        <h1>
                            {brand_badge_html}
                            <span>{app_title_html}</span>
                        </h1>
                        <p class="dashboard-subtitle">{t['app_subtitle']}</p>
                    </div>
                    <div class="header-pills-row">
                        {streak_header_html}
                        {eta_header_html}
                    </div>
                </header>

                {goal_html}

                {stats_grid_html}

                {forecast_html}

                <!-- 52-Week Heatmap Card -->
                <section class="heatmap-card">
                    <div class="heatmap-card-header">
                        <div class="heatmap-title-box">
                            <h3>
                                <span>{t['heatmap_title']}</span>
                                <span class="heatmap-year-label" id="ankibiotic-period-label">({t['year_52w']})</span>
                            </h3>
                            <p>{t['heatmap_sub']}</p>
                        </div>
                        <div class="heatmap-header-actions">
                            <button class="hm-today-btn" id="hm-today-btn" style="display:none;" title="{t['return_today']}">{t['return_today']}</button>
                            <div class="heatmap-nav-controls">
                                <button class="heatmap-nav-btn{btn_active_week}" data-view="week">{t['week']}</button>
                                <button class="heatmap-nav-btn{btn_active_month}" data-view="month">{t['month']}</button>
                                <button class="heatmap-nav-btn{btn_active_year}" data-view="year">{t['year']}</button>
                            </div>
                        </div>
                    </div>

                    <!-- Navigation Wrapper with Side Arrows -->
                    <div class="heatmap-table-container">
                        <button class="hm-arrow-btn hm-arrow-prev" id="hm-prev-btn" title="{t['prev_period']}" aria-label="{t['prev_period']}">
                            <span class="hm-arrow-symbol">‹</span>
                        </button>

                        <div class="heatmap-grid-scroll" id="ankibiotic-heatmap-scroll">
                            <div id="ankibiotic-month-row" class="hm-month-row"></div>
                            <div class="heatmap-matrix" id="ankibiotic-heatmap-matrix"></div>
                        </div>

                        <button class="hm-arrow-btn hm-arrow-next disabled" id="hm-next-btn" title="{t['next_period']}" aria-label="{t['next_period']}" disabled>
                            <span class="hm-arrow-symbol">›</span>
                        </button>
                    </div>

                    <div class="heatmap-footer">
                        <div class="heatmap-legend">
                            <span>{t['hm_less']}</span>
                            <div class="legend-cell" data-level="0"></div>
                            <div class="legend-cell" data-level="1"></div>
                            <div class="legend-cell" data-level="2"></div>
                            <div class="legend-cell" data-level="3"></div>
                            <div class="legend-cell" data-level="4"></div>
                            <span>{t['hm_more']}</span>
                        </div>
                        <div class="heatmap-total">
                            <span id="hm-total-period-label">{t['hm_total_prefix']}</span>
                            <strong id="hm-total-period-revs">{heatmap_data['total_reviews']}</strong>
                        </div>
                        {streak_footer_html}
                    </div>
                </section>

                {important_dates_html}

                {badges_strip_html}

                <!-- Subtle Keyboard Shortcuts Bar -->
                <div class="shortcuts-footer-bar">
                    <span>⌨️ {t.get('shortcuts_hint', 'اختصارات سريعة: [/] للبحث • [S] للمذاكرة • [W/M/Y] للخريطة • [,] للإعدادات • [A] لإضافة بطاقة • [B] للمتصفح')}</span>
                </div>

            </main>

            <button type="button" id="ab-scroll-top-btn" class="ab-scroll-top-btn" onclick="AnkiBiotic.scrollDashboardTop()" style="display:none;" aria-label="Top">↑</button>

        </div>

        {day_modal_html}

        <script>
            window.ANKIBIOTIC_HEATMAP_DATA = {json.dumps(heatmap_data)};
            window.ANKIBIOTIC_STATS = {json.dumps(stats)};
            window.ANKIBIOTIC_LANG = "{lang}";
            window.ANKIBIOTIC_LOCALE = {json.dumps(get_js_locale(lang))};
            window.ANKIBIOTIC_ENABLE_SHORTCUTS = {json.dumps(bool(cfg.get("enable_shortcuts", True)))};
            {js_content}
        </script>
    </body>
    </html>
    """

    try:
        self.web.stdHtml(full_html, css=[], js=[], context=self)
    except TypeError:
        try:
            self.web.stdHtml(body=full_html, css=[], js=[], context=self)
        except Exception:
            self.web.setHtml(full_html)
