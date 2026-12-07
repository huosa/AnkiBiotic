"""
AnkiBiotic - Modern Advanced Settings Dialog
Tabbed layout: Themes & Palette, Profile & Avatar, Heatmap & Stats, Layout & Decks.
"""

import os
from typing import Dict, Any, Optional, List, Tuple, Callable
from aqt.qt import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QSpinBox, QDoubleSpinBox, QComboBox, QPushButton, QGroupBox,
    QFormLayout, QMessageBox, Qt, QFrame, QTabWidget, QWidget,
    QCheckBox, QFileDialog, QScrollArea, QGridLayout, QButtonGroup,
    QColor, QStackedWidget, QTableWidget, QTableWidgetItem,
    QHeaderView, QAbstractItemView, QLocale
)
from aqt import mw
from .config import (
    load_config, save_config, invalidate_cache,
    reset_config, get_available_themes, get_day_themes, get_night_themes,
    is_theme_light, get_theme_palette, get_theme_display_name, THEME_PALETTES, AVATAR_PRESETS,
    get_available_fonts, AVATAR_CATEGORIES, get_avatar_categories,
    get_calendar_events, get_event_categories, delete_calendar_event,
    get_calendar_events_settings, resolve_custom_avatar_path, persist_custom_avatar_file
)
from .events_dialog import EventEditDialog, CategoryEditDialog, CategoryManagerDialog, _localized_cat_name
from .stats_engine import get_stats_data, compute_badges
from .heatmap_engine import get_ankibiotic_heatmap_data
from .i18n import get_t, resolve_lang, get_supported_languages


class AnkiBioticSettingsDialog(QDialog):
    def __init__(self, parent=None, initial_tab: Optional[str] = None):
        super().__init__(parent)
        self.initial_tab = initial_tab

        self.cfg = load_config()
        self.lang = resolve_lang(self.cfg.get("language", "auto"))
        self.t = get_t(self.lang)
        t = self.t

        self.setWindowTitle(t.get("settings_dialog_title", "⚙️ AnkiBiotic Settings"))
        self.setMinimumWidth(840)
        self.setMinimumHeight(640)
        self.resize(880, 700)
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft if t.get("dir") == "rtl" else Qt.LayoutDirection.LeftToRight)
        target_loc = QLocale(QLocale.Language.Arabic, QLocale.Country.Egypt) if t.get("dir") == "rtl" else QLocale.c()
        self.setLocale(target_loc)

        self.selected_theme = self.cfg.get("theme", "sapphire_platinum")
        self.selected_avatar = self.cfg.get("avatar_type", "default")
        self.custom_avatar_path = self.cfg.get("custom_avatar_path", "")
        self.custom_avatar_emoji = self.cfg.get("custom_avatar_emoji", "☕")
        self.custom_avatar_title = self.cfg.get("custom_avatar_title", "")
        self.current_theme_mode = "day" if is_theme_light(self.selected_theme) else "night"
        self.selected_avatar_category = "all"

        self.theme_buttons = {}
        self.avatar_buttons = {}
        self.avatar_category_buttons = {}

        self.setup_ui()
        self._finalize_qt_labels()

        self.apply_dialog_theme(self.selected_theme)

    def _finalize_qt_labels(self):
        """Escape literal '&' as '&&' for Qt widgets/tabs and sync numeric locale."""
        is_rtl = (self.t.get("dir") == "rtl")
        target_dir = Qt.LayoutDirection.RightToLeft if is_rtl else Qt.LayoutDirection.LeftToRight
        target_loc = QLocale(QLocale.Language.Arabic, QLocale.Country.Egypt) if is_rtl else QLocale.c()
        if hasattr(self, "tabs"):
            for i in range(self.tabs.count()):
                txt = self.tabs.tabText(i)
                if txt and "&" in txt and "&&" not in txt:
                    self.tabs.setTabText(i, txt.replace("&", "&&"))
        for w in self.findChildren((QPushButton, QGroupBox, QCheckBox)):
            w.setLayoutDirection(target_dir)
            txt = w.title() if isinstance(w, QGroupBox) else w.text()
            if txt and "&" in txt and "&&" not in txt:
                escaped = txt.replace("&", "&&")
                if isinstance(w, QGroupBox):
                    w.setTitle(escaped)
                else:
                    w.setText(escaped)
        for spn in self.findChildren((QSpinBox, QDoubleSpinBox)):
            spn.setLocale(target_loc)
            spn.setLayoutDirection(target_dir)

    def setup_ui(self):
        t = self.t
        main_layout = QVBoxLayout(self)
        main_layout.setSpacing(14)
        main_layout.setContentsMargins(18, 18, 18, 18)

        # Header Title Banner
        banner = QHBoxLayout()
        title_box = QVBoxLayout()
        lbl_title = QLabel(t.get("settings_banner_title", "🎨 AnkiBiotic Dashboard Settings"))
        lbl_title.setStyleSheet("font-size: 18px; font-weight: 800; color: inherit;")
        lbl_sub = QLabel(t.get("settings_banner_sub", ""))
        lbl_sub.setStyleSheet("font-size: 11px; opacity: 0.8;")
        title_box.addWidget(lbl_title)
        title_box.addWidget(lbl_sub)
        banner.addLayout(title_box)
        banner.addStretch()
        main_layout.addLayout(banner)

        # Main Tab Widget
        self.tabs = QTabWidget()
        self.tabs.setLayoutDirection(Qt.LayoutDirection.RightToLeft if t.get("dir") == "rtl" else Qt.LayoutDirection.LeftToRight)

        # Add 7 Tabs
        self.tab_theme = self.create_theme_tab()
        self.tab_general = self.create_general_tab()
        self.tab_profile = self.create_profile_tab()
        self.tab_heatmap = self.create_heatmap_tab()
        self.tab_calendar = self.create_calendar_tab()
        self.tab_badges = self.create_badges_tab()
        self.tab_layout = self.create_layout_tab()

        self.tabs.addTab(self.tab_theme, t.get("tab_theme", "🎨 Themes & Colors"))
        self.tabs.addTab(self.tab_general, t.get("tab_goals", "🎯 Goals & Language"))
        self.tabs.addTab(self.tab_profile, t.get("tab_profile", "👤 Profile & Avatar"))
        self.tabs.addTab(self.tab_heatmap, t.get("tab_heatmap", "📊 Heatmap & Stats"))
        self.tabs.addTab(self.tab_calendar, t.get("tab_calendar", "📅 Calendar & Events"))
        self.tabs.addTab(self.tab_badges, t.get("tab_badges", "🏆 Badges & Achievements"))
        self.tabs.addTab(self.tab_layout, t.get("tab_layout", "🎛️ Layout & Decks"))
        self.tabs.currentChanged.connect(self._on_tab_changed)

        if getattr(self, "initial_tab", None):
            tab_map = {
                "theme": 0, "themes": 0, "colors": 0,
                "general": 1, "goals": 1, "goal": 1, "fonts": 1, "lang": 1,
                "profile": 2, "user": 2, "avatar": 2,
                "heatmap": 3, "stats": 3,
                "calendar": 4, "events": 4, "dates": 4,
                "badges": 5, "achievements": 5,
                "layout": 6, "decks": 6
            }
            target_idx = tab_map.get(str(self.initial_tab).lower())
            if target_idx is not None and target_idx < self.tabs.count():
                self.tabs.setCurrentIndex(target_idx)
                if target_idx == 5:
                    self._load_badges_if_needed()

        main_layout.addWidget(self.tabs)


        # ── Bottom Action Buttons ──
        btn_layout = QHBoxLayout()

        btn_reset = QPushButton(t.get("btn_reset", "🔄 Reset to Defaults"))
        btn_reset.setObjectName("btn_reset")
        btn_reset.setStyleSheet("color: #e06666; font-weight: bold;")
        btn_reset.clicked.connect(self.reset_defaults)

        btn_cancel = QPushButton(t.get("btn_cancel", "Cancel"))
        btn_cancel.clicked.connect(self.reject)

        btn_save = QPushButton(t.get("btn_save", "💾 Save & Apply Changes"))
        btn_save.setObjectName("btn_save")
        btn_save.setStyleSheet("font-weight: 800; padding: 10px 22px;")
        btn_save.clicked.connect(self.save)

        btn_layout.addWidget(btn_reset)
        btn_layout.addStretch()
        btn_layout.addWidget(btn_cancel)
        btn_layout.addWidget(btn_save)
        main_layout.addLayout(btn_layout)

    # ============================================================
    # TAB 1: THEMES & PALETTES
    # ============================================================
    def create_theme_tab(self) -> QWidget:
        t = self.t
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setSpacing(12)
        layout.setContentsMargins(14, 14, 14, 14)

        lbl_info = QLabel(t.get("set_theme_sub", ""))
        lbl_info.setStyleSheet("font-weight: 700; font-size: 12px;")
        layout.addWidget(lbl_info)

        mode_btn_box = QHBoxLayout()
        mode_btn_box.setSpacing(8)

        day_count = len(get_day_themes())
        night_count = len(get_night_themes())
        self.btn_day_mode = QPushButton(t.get("set_day_mode_btn", "☀️ Day Mode ({count})").format(count=day_count))
        self.btn_day_mode.setFixedHeight(38)
        self.btn_day_mode.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_day_mode.clicked.connect(lambda: self.switch_theme_mode("day", auto_select_theme=True))

        self.btn_night_mode = QPushButton(t.get("set_night_mode_btn", "🌙 Night Mode ({count})").format(count=night_count))
        self.btn_night_mode.setFixedHeight(38)
        self.btn_night_mode.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_night_mode.clicked.connect(lambda: self.switch_theme_mode("night", auto_select_theme=True))

        mode_btn_box.addWidget(self.btn_day_mode)
        mode_btn_box.addWidget(self.btn_night_mode)
        layout.addLayout(mode_btn_box)

        self.theme_stack = QStackedWidget()

        page_day = self._create_theme_grid_page(get_day_themes())
        self.theme_stack.addWidget(page_day)

        page_night = self._create_theme_grid_page(get_night_themes())
        self.theme_stack.addWidget(page_night)

        layout.addWidget(self.theme_stack)

        grp_card = QGroupBox(t.get("set_card_props", "✨ Card Appearance"))
        vbox_card = QVBoxLayout(grp_card)
        vbox_card.setSpacing(10)
        vbox_card.setContentsMargins(16, 22, 16, 16)

        row_rad = QHBoxLayout()
        row_rad.setSpacing(12)
        lbl_rad = QLabel(t.get("set_card_radius", "Border Radius:"))
        lbl_rad.setStyleSheet("font-size: 12px; font-weight: 600;")
        self.spn_radius = QSpinBox()
        self.spn_radius.setRange(0, 36)
        self.spn_radius.setValue(int(self.cfg.get("card_radius", 16)))
        self.spn_radius.setSuffix(" px")
        self.spn_radius.setMinimumHeight(32)
        self.spn_radius.setMinimumWidth(120)
        row_rad.addWidget(lbl_rad)
        row_rad.addStretch()
        row_rad.addWidget(self.spn_radius)
        vbox_card.addLayout(row_rad)

        row_op = QHBoxLayout()
        row_op.setSpacing(12)
        lbl_op = QLabel(t.get("set_card_opacity", "Card Opacity:"))
        lbl_op.setStyleSheet("font-size: 12px; font-weight: 600;")
        self.spn_opacity = QDoubleSpinBox()
        self.spn_opacity.setRange(0.60, 1.0)
        self.spn_opacity.setSingleStep(0.02)
        self.spn_opacity.setDecimals(2)
        self.spn_opacity.setValue(float(self.cfg.get("card_opacity", 0.94)))
        self.spn_opacity.setMinimumHeight(32)
        self.spn_opacity.setMinimumWidth(120)
        row_op.addWidget(lbl_op)
        row_op.addStretch()
        row_op.addWidget(self.spn_opacity)
        vbox_card.addLayout(row_op)

        row_logo = QHBoxLayout()
        row_logo.setSpacing(12)
        lbl_logo_style = QLabel(t.get("set_logo_style_lbl", "Header Brand Logo:"))
        lbl_logo_style.setStyleSheet("font-size: 12px; font-weight: 600;")
        self.cmb_logo_style = QComboBox()
        self.cmb_logo_style.setMinimumHeight(32)
        self.cmb_logo_style.setMinimumWidth(250)
        self.cmb_logo_style.addItem(t.get("set_logo_official", "💎 Official Brand (Sapphire & Platinum)"), "official")
        self.cmb_logo_style.addItem(t.get("set_logo_adaptive", "🎨 Adaptive to Active Theme (SVG)"), "adaptive")
        self.cmb_logo_style.addItem(t.get("set_logo_hidden", "🚫 Minimal Header (Hide Logo)"), "hidden")
        cur_logo = self.cfg.get("logo_style", "official")
        idx_logo = self.cmb_logo_style.findData(cur_logo)
        if idx_logo >= 0:
            self.cmb_logo_style.setCurrentIndex(idx_logo)
        row_logo.addWidget(lbl_logo_style)
        row_logo.addStretch()
        row_logo.addWidget(self.cmb_logo_style)
        vbox_card.addLayout(row_logo)

        layout.addWidget(grp_card)

        # Select initial mode page matching selected theme
        initial_mode = "day" if is_theme_light(self.selected_theme) else "night"
        self.switch_theme_mode(initial_mode, auto_select_theme=False)
        self._update_theme_cards_state()
        return widget

    def _create_theme_grid_page(self, themes_dict: Dict[str, str]) -> QWidget:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setStyleSheet("background-color: transparent; background: transparent; border: none;")
        if scroll.viewport():
            scroll.viewport().setStyleSheet("background-color: transparent; background: transparent; border: none;")
        scroll_content = QWidget()
        scroll_content.setStyleSheet("background-color: transparent; background: transparent; border: none;")
        grid = QGridLayout(scroll_content)
        grid.setSpacing(10)

        row, col = 0, 0
        for theme_id, display_name in themes_dict.items():
            loc_name = get_theme_display_name(theme_id, self.lang) or display_name
            btn = self.create_theme_card(theme_id, loc_name)
            grid.addWidget(btn, row, col)
            self.theme_buttons[theme_id] = btn
            col += 1
            if col >= 2:
                col = 0
                row += 1

        scroll.setWidget(scroll_content)
        return scroll

    def switch_theme_mode(self, mode: str, auto_select_theme: bool = True):
        self.current_theme_mode = mode
        if hasattr(self, "theme_stack"):
            self.theme_stack.setCurrentIndex(0 if mode == "day" else 1)
        self._update_mode_buttons_style()

        if auto_select_theme:
            is_curr_light = is_theme_light(self.selected_theme)
            if mode == "day" and not is_curr_light:
                target = self.cfg.get("last_light_theme", "latte_cream")
                self.select_theme(target)
            elif mode == "night" and is_curr_light:
                target = self.cfg.get("last_dark_theme", "sapphire_platinum")
                self.select_theme(target)

    def _update_mode_buttons_style(self):
        if not hasattr(self, "btn_day_mode") or not hasattr(self, "btn_night_mode"):
            return
        pal = get_theme_palette(self.selected_theme)
        accent = pal.get("accent", "#d4a373")
        card_inset = pal.get("card_inset", "#2e2119")
        card_bg = pal.get("card_bg", "#241a13")
        border = pal.get("border", "#4a3729")
        fg = pal.get("fg", "#faecd0")
        is_day_active = (self.current_theme_mode == "day")

        style_active = f"""
            QPushButton {{
                background-color: {accent};
                color: #ffffff;
                font-weight: 800;
                font-size: 13px;
                border-radius: 8px;
                border: 2px solid {accent};
            }}
        """
        style_inactive = f"""
            QPushButton {{
                background-color: {card_inset};
                color: {fg};
                font-weight: 600;
                font-size: 13px;
                border-radius: 8px;
                border: 1px solid {border};
            }}
            QPushButton:hover {{
                border-color: {accent};
                background-color: {card_bg};
            }}
        """
        self.btn_day_mode.setStyleSheet(style_active if is_day_active else style_inactive)
        self.btn_night_mode.setStyleSheet(style_inactive if is_day_active else style_active)

    def create_theme_card(self, theme_id: str, display_name: str) -> QPushButton:
        t_pal = THEME_PALETTES.get(theme_id, THEME_PALETTES["sapphire_platinum"])
        t_bg = t_pal.get("bg", "#1a120e")
        t_card = t_pal.get("card_bg", "#241a13")
        t_inset = t_pal.get("card_inset", "#2e2119")
        t_border = t_pal.get("border", "#4a3729")
        t_fg = t_pal.get("fg", "#faecd0")
        t_fg_muted = t_pal.get("fg_muted", "#b89f8c")
        t_accent = t_pal.get("accent", "#d4a373")
        t_gold = t_pal.get("gold", "#f4c06b")
        is_light = is_theme_light(theme_id)

        btn = QPushButton()
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.setFixedHeight(62)
        btn.clicked.connect(lambda checked=False, t=theme_id: self.select_theme(t))

        card_layout = QHBoxLayout(btn)
        card_layout.setContentsMargins(10, 6, 12, 6)
        card_layout.setSpacing(10)

        # ── Realistic Mini-Dashboard Thumbnail (الثامنييل المصغر الحقيقي) ──
        thumb_frame = QFrame()
        thumb_frame.setFixedSize(54, 38)
        thumb_frame.setStyleSheet(f"""
            QFrame {{
                background-color: {t_bg};
                border: 1px solid {t_border};
                border-radius: 6px;
            }}
        """)
        thumb_layout = QVBoxLayout(thumb_frame)
        thumb_layout.setContentsMargins(4, 4, 4, 4)
        thumb_layout.setSpacing(3)

        mini_card = QFrame()
        mini_card.setStyleSheet(f"""
            QFrame {{
                background-color: {t_card};
                border: 1px solid {t_border};
                border-radius: 4px;
            }}
        """)
        mini_layout = QHBoxLayout(mini_card)
        mini_layout.setContentsMargins(3, 2, 3, 2)
        mini_layout.setSpacing(3)

        bar_accent = QFrame()
        bar_accent.setFixedHeight(8)
        bar_accent.setStyleSheet(f"background-color: {t_accent}; border-radius: 2px;")
        mini_layout.addWidget(bar_accent, 2)

        dot_gold = QFrame()
        dot_gold.setFixedSize(8, 8)
        dot_gold.setStyleSheet(f"background-color: {t_gold}; border-radius: 4px;")
        mini_layout.addWidget(dot_gold, 0)

        thumb_layout.addWidget(mini_card)
        card_layout.addWidget(thumb_frame)

        # ── Theme Name and Mode Subtitle ──
        text_vbox = QVBoxLayout()
        text_vbox.setSpacing(2)
        lbl_name = QLabel(display_name)
        lbl_name.setStyleSheet(f"font-weight: 800; font-size: 12px; color: {t_fg};")
        
        mode_desc = self.t.get("menu_day_themes", "☀️ Day Mode") if is_light else self.t.get("menu_night_themes", "🌙 Night Mode")
        lbl_desc = QLabel(mode_desc)
        lbl_desc.setStyleSheet(f"font-size: 10px; color: {t_fg_muted};")

        text_vbox.addWidget(lbl_name)
        text_vbox.addWidget(lbl_desc)
        card_layout.addLayout(text_vbox)
        card_layout.addStretch()

        # ── 4 Harmonized Color Dots ──
        dots_layout = QHBoxLayout()
        dots_layout.setSpacing(4)
        for c in (t_bg, t_card, t_accent, t_gold):
            dot = QLabel()
            dot.setFixedSize(12, 12)
            dot.setStyleSheet(f"background-color: {c}; border-radius: 6px; border: 1px solid rgba(128,128,128,0.3);")
            dots_layout.addWidget(dot)
        card_layout.addLayout(dots_layout)

        # Active checkmark
        lbl_check = QLabel("✓")
        lbl_check.setStyleSheet(f"color: {t_accent}; font-weight: 900; font-size: 14px; margin-right: 2px;")
        lbl_check.setVisible(theme_id == self.selected_theme)
        card_layout.addWidget(lbl_check)
        btn._check_label = lbl_check

        return btn

    def select_theme(self, theme_id: str):
        self.selected_theme = theme_id
        is_light = is_theme_light(theme_id)
        if is_light:
            self.cfg["last_light_theme"] = theme_id
        else:
            self.cfg["last_dark_theme"] = theme_id

        # Update current mode state if needed
        target_mode = "day" if is_light else "night"
        if self.current_theme_mode != target_mode:
            self.current_theme_mode = target_mode
            if hasattr(self, "theme_stack"):
                self.theme_stack.setCurrentIndex(0 if is_light else 1)
            self._update_mode_buttons_style()

        self._update_theme_cards_state()
        self.apply_dialog_theme(theme_id)

        # Apply live preview across Anki
        try:
            import sys
            mod = sys.modules.get(__package__) or sys.modules.get("AnkiBiotic")
            if mod and hasattr(mod, "apply_theme_quick"):
                mod.apply_theme_quick(theme_id)
            else:
                from . import apply_theme_quick
                apply_theme_quick(theme_id)
        except Exception:
            pass

    def _update_theme_cards_state(self):
        text_align = "right" if self.t.get("dir") == "rtl" else "left"
        for tid, btn in self.theme_buttons.items():
            t_pal = THEME_PALETTES.get(tid, THEME_PALETTES["sapphire_platinum"])
            t_card = t_pal.get("card_bg", "#241a13")
            t_border = t_pal.get("border", "#4a3729")
            t_accent = t_pal.get("accent", "#d4a373")

            is_selected = (tid == self.selected_theme)
            if hasattr(btn, "_check_label"):
                btn._check_label.setVisible(is_selected)

            if is_selected:
                btn.setStyleSheet(f"""
                    QPushButton {{
                        background-color: {t_card};
                        border: 2px solid {t_accent};
                        border-radius: 10px;
                        text-align: {text_align};
                    }}
                """)
            else:
                btn.setStyleSheet(f"""
                    QPushButton {{
                        background-color: {t_card};
                        border: 1px solid {t_border};
                        border-radius: 10px;
                        text-align: {text_align};
                    }}
                    QPushButton:hover {{
                        border-color: {t_accent};
                    }}
                """)

    # ============================================================
    # TAB 2: PROFILE & AVATAR
    # ============================================================
    def create_profile_tab(self) -> QWidget:
        t = self.t
        scroll_outer = QScrollArea()
        scroll_outer.setWidgetResizable(True)
        scroll_outer.setFrameShape(QFrame.Shape.NoFrame)
        scroll_outer.setStyleSheet("background-color: transparent; background: transparent; border: none;")
        if scroll_outer.viewport():
            scroll_outer.viewport().setStyleSheet("background-color: transparent; background: transparent; border: none;")

        widget = QWidget()
        widget.setStyleSheet("background-color: transparent; background: transparent; border: none;")
        layout = QVBoxLayout(widget)
        layout.setSpacing(12)
        layout.setContentsMargins(12, 12, 12, 12)

        grp_info = QGroupBox(t.get("set_prof_grp", "📝 Profile"))
        h_info = QHBoxLayout(grp_info)
        h_info.setSpacing(14)
        h_info.setContentsMargins(14, 20, 14, 12)

        v_user = QVBoxLayout()
        v_user.setSpacing(4)
        lbl_u = QLabel(t.get("set_prof_name", "Username:"))
        lbl_u.setStyleSheet("font-size: 11px; font-weight: 700;")
        self.txt_username = QLineEdit()
        self.txt_username.setText(self.cfg.get("user_name", t.get("default_user_name", "Learner")))
        self.txt_username.setPlaceholderText(t.get("set_prof_name_ph", ""))
        v_user.addWidget(lbl_u)
        v_user.addWidget(self.txt_username)
        h_info.addLayout(v_user)

        v_sub = QVBoxLayout()
        v_sub.setSpacing(4)
        lbl_s = QLabel(t.get("set_prof_sub", "Subtitle:"))
        lbl_s.setStyleSheet("font-size: 11px; font-weight: 700;")
        self.txt_subtitle = QLineEdit()
        self.txt_subtitle.setText(self.cfg.get("profile_subtitle", t.get("default_profile_subtitle", "")))
        self.txt_subtitle.setPlaceholderText(t.get("set_prof_sub_ph", ""))
        v_sub.addWidget(lbl_s)
        v_sub.addWidget(self.txt_subtitle)
        h_info.addLayout(v_sub)

        layout.addWidget(grp_info, 0)

        grp_avatar = QGroupBox(t.get("set_av_grp", "🖼️ Avatar"))
        vbox_av = QVBoxLayout(grp_avatar)
        vbox_av.setSpacing(10)
        vbox_av.setContentsMargins(16, 22, 16, 16)

        preview_box = QHBoxLayout()
        preview_box.setSpacing(14)

        self.lbl_avatar_preview = QLabel()
        self.lbl_avatar_preview.setFixedSize(52, 52)
        self.lbl_avatar_preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        preview_box.addWidget(self.lbl_avatar_preview)

        status_vbox = QVBoxLayout()
        status_vbox.setSpacing(3)
        self.lbl_custom_path = QLabel()
        self.lbl_avatar_hint = QLabel(t.get("set_av_sub", ""))
        self.lbl_avatar_hint.setStyleSheet("font-size: 11px; opacity: 0.8;")
        status_vbox.addWidget(self.lbl_custom_path)
        status_vbox.addWidget(self.lbl_avatar_hint)
        preview_box.addLayout(status_vbox)
        preview_box.addStretch()

        vbox_av.addLayout(preview_box)

        grp_custom_emoji = QGroupBox(t.get("set_custom_em_grp", "✨ Custom Emoji"))
        v_custom_em = QVBoxLayout(grp_custom_emoji)
        v_custom_em.setSpacing(8)
        v_custom_em.setContentsMargins(14, 20, 14, 12)

        lbl_em_hint = QLabel(t.get("set_custom_em_sub", ""))
        lbl_em_hint.setStyleSheet("font-size: 11px; opacity: 0.85;")
        v_custom_em.addWidget(lbl_em_hint)

        h_em_inputs = QHBoxLayout()
        h_em_inputs.setSpacing(10)

        v_em_field = QVBoxLayout()
        v_em_field.setSpacing(3)
        lbl_em_tag = QLabel(t.get("set_custom_em_lbl", "Emoji:"))
        lbl_em_tag.setStyleSheet("font-size: 11px; font-weight: 700;")
        self.txt_custom_emoji = QLineEdit()
        self.txt_custom_emoji.setMaxLength(6)
        self.txt_custom_emoji.setFixedWidth(64)
        self.txt_custom_emoji.setStyleSheet("font-size: 18px; text-align: center; padding: 4px;")
        self.txt_custom_emoji.setText(self.custom_avatar_emoji or "☕")
        v_em_field.addWidget(lbl_em_tag)
        v_em_field.addWidget(self.txt_custom_emoji)
        h_em_inputs.addLayout(v_em_field)

        v_title_field = QVBoxLayout()
        v_title_field.setSpacing(3)
        lbl_title_tag = QLabel(t.get("set_custom_role_lbl", "Role:"))
        lbl_title_tag.setStyleSheet("font-size: 11px; font-weight: 700;")
        self.txt_custom_avatar_title = QLineEdit()
        self.txt_custom_avatar_title.setPlaceholderText(t.get("set_custom_role_ph", ""))
        self.txt_custom_avatar_title.setText(self.custom_avatar_title or "")
        v_title_field.addWidget(lbl_title_tag)
        v_title_field.addWidget(self.txt_custom_avatar_title)
        h_em_inputs.addLayout(v_title_field, 1)

        v_custom_em.addLayout(h_em_inputs)

        quick_em_row = QHBoxLayout()
        quick_em_row.setSpacing(6)
        quick_emojis = ["☕", "🩺", "🎓", "🔬", "💻", "🧠", "📚", "💊", "🫀", "🚀", "⚖️", "🎨", "🏆", "🌿", "💡", "🎯"]
        for qe in quick_emojis:
            btn_qe = QPushButton(qe)
            btn_qe.setFixedSize(28, 28)
            btn_qe.setStyleSheet("font-size: 14px; padding: 0;")
            btn_qe.setCursor(Qt.CursorShape.PointingHandCursor)
            btn_qe.clicked.connect(lambda _, e=qe: self.set_quick_avatar_emoji(e))
            quick_em_row.addWidget(btn_qe)
        quick_em_row.addStretch()
        v_custom_em.addLayout(quick_em_row)

        btn_apply_custom_em = QPushButton(t.get("set_custom_em_apply", "✨ Apply Custom Emoji"))
        btn_apply_custom_em.setFixedHeight(34)
        btn_apply_custom_em.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_apply_custom_em.setStyleSheet("background-color: #e9b872; color: #1c1410; font-weight: 800; border-radius: 6px;")
        btn_apply_custom_em.clicked.connect(self.apply_custom_emoji_avatar)
        v_custom_em.addWidget(btn_apply_custom_em)

        vbox_av.addWidget(grp_custom_emoji)

        self.txt_custom_avatar_title.textChanged.connect(self._on_custom_avatar_title_changed)

        # ── Category Filter Bar for Avatars ──
        cat_bar = QHBoxLayout()
        cat_bar.setSpacing(6)

        for cat_key, cat_title in AVATAR_CATEGORIES.items():
            btn_cat = QPushButton(cat_title)
            btn_cat.setFixedHeight(32)
            btn_cat.setCursor(Qt.CursorShape.PointingHandCursor)
            btn_cat.clicked.connect(lambda checked=False, k=cat_key: self.filter_avatars(k))
            cat_bar.addWidget(btn_cat)
            self.avatar_category_buttons[cat_key] = btn_cat

        vbox_av.addLayout(cat_bar)

        # ── Preset Avatar Grid in Transparent Scroll Area ──
        self.scroll_av = QScrollArea()
        self.scroll_av.setWidgetResizable(True)
        self.scroll_av.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll_av.setMinimumHeight(280)
        self.scroll_av.setFixedHeight(310)
        self.scroll_av.setStyleSheet("background-color: transparent; background: transparent; border: none;")
        if self.scroll_av.viewport():
            self.scroll_av.viewport().setStyleSheet("background-color: transparent; background: transparent; border: none;")

        self.scroll_av_widget = QWidget()
        self.scroll_av_widget.setStyleSheet("background-color: transparent; background: transparent; border: none;")
        self.av_grid = QGridLayout(self.scroll_av_widget)
        self.av_grid.setContentsMargins(0, 4, 8, 4)
        self.av_grid.setSpacing(8)

        def _make_avatar_handler(av_key: str):
            return lambda: self.select_avatar_preset(av_key)

        for av_id, av_info in AVATAR_PRESETS.items():
            btn_av = QPushButton(av_info["title"])
            btn_av.setCursor(Qt.CursorShape.PointingHandCursor)
            btn_av.setFixedHeight(40)
            btn_av.clicked.connect(_make_avatar_handler(av_id))
            self.avatar_buttons[av_id] = btn_av

        self.rebuild_avatar_grid()
        self.scroll_av.setWidget(self.scroll_av_widget)
        vbox_av.addWidget(self.scroll_av, 1)
        layout.addWidget(grp_avatar, 1)

        # ── Dedicated Custom Image Group ──
        grp_custom = QGroupBox(t.get("set_custom_img_grp", "📁 Custom Image"))
        custom_layout = QVBoxLayout(grp_custom)
        custom_layout.setSpacing(8)
        custom_layout.setContentsMargins(12, 10, 12, 10)

        lbl_custom_desc = QLabel(t.get("set_custom_img_sub", ""))
        lbl_custom_desc.setStyleSheet("font-size: 11px; opacity: 0.85;")
        custom_layout.addWidget(lbl_custom_desc)

        custom_box = QHBoxLayout()
        custom_box.setSpacing(10)

        btn_browse = QPushButton(t.get("set_custom_img_browse", "📁 Browse..."))
        btn_browse.setFixedHeight(34)
        btn_browse.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_browse.clicked.connect(self.browse_custom_avatar)
        custom_box.addWidget(btn_browse)

        self.btn_clear_avatar = QPushButton(t.get("set_custom_img_clear", "🗑️ Remove"))
        self.btn_clear_avatar.setFixedHeight(34)
        self.btn_clear_avatar.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_clear_avatar.clicked.connect(self.clear_custom_avatar)
        custom_box.addWidget(self.btn_clear_avatar)
        custom_layout.addLayout(custom_box)

        layout.addWidget(grp_custom, 0)

        self._update_avatar_preview()
        self._update_custom_path_label()
        self._update_avatar_buttons_state()
        self._update_category_buttons_style()

        scroll_outer.setWidget(widget)
        return scroll_outer

    def filter_avatars(self, category_key: str):
        self.selected_avatar_category = category_key
        self.rebuild_avatar_grid()
        self._update_category_buttons_style()
        self._update_avatar_buttons_state()

    def rebuild_avatar_grid(self):
        while self.av_grid.count():
            item = self.av_grid.takeAt(0)
            if item.widget():
                item.widget().setParent(None)

        col, row = 0, 0
        for av_id, av_info in AVATAR_PRESETS.items():
            btn_cat = av_info.get("category", "academic")
            if self.selected_avatar_category != "all" and btn_cat != self.selected_avatar_category:
                continue

            btn = self.avatar_buttons[av_id]
            self.av_grid.addWidget(btn, row, col)
            btn.show()
            col += 1
            if col >= 3:
                col = 0
                row += 1

    def _update_category_buttons_style(self):
        pal = get_theme_palette(self.selected_theme)
        accent = pal.get("accent", "#d4a373")
        gold = pal.get("gold", "#f4c06b")
        card_bg = pal.get("card_bg", "#241a13")
        card_inset = pal.get("card_inset", "#2e2119")
        border = pal.get("border", "#4a3729")
        fg = pal.get("fg", "#faecd0")
        fg_muted = pal.get("fg_muted", "#b89f8c")

        for cat_k, cat_btn in self.avatar_category_buttons.items():
            if cat_k == self.selected_avatar_category:
                cat_btn.setStyleSheet(f"""
                    QPushButton {{
                        background-color: {accent};
                        color: {pal.get('bg', '#ffffff')};
                        border: 1px solid {gold};
                        border-radius: 6px;
                        font-weight: 800;
                        font-size: 11px;
                        padding: 4px 8px;
                    }}
                """)
            else:
                cat_btn.setStyleSheet(f"""
                    QPushButton {{
                        background-color: {card_inset};
                        color: {fg_muted};
                        border: 1px solid {border};
                        border-radius: 6px;
                        font-size: 11px;
                        padding: 4px 8px;
                    }}
                    QPushButton:hover {{
                        color: {fg};
                        border-color: {accent};
                    }}
                """)

    def set_quick_avatar_emoji(self, em: str):
        if hasattr(self, "txt_custom_emoji"):
            self.txt_custom_emoji.setText(em)
        self.apply_custom_emoji_avatar()

    def apply_custom_emoji_avatar(self):
        emoji = self.txt_custom_emoji.text().strip() if hasattr(self, "txt_custom_emoji") else "☕"
        title = self.txt_custom_avatar_title.text().strip() if hasattr(self, "txt_custom_avatar_title") else ""
        self.custom_avatar_emoji = emoji or "☕"
        self.custom_avatar_title = title
        self.selected_avatar = "custom_emoji"
        self.custom_avatar_path = ""

        if title and hasattr(self, "txt_subtitle"):
            cur_sub = self.txt_subtitle.text().strip()
            if not cur_sub or cur_sub == "طالب علم ومراجع متميز":
                self.txt_subtitle.setText(title)

        self._update_avatar_preview()
        self._update_custom_path_label()
        self._update_avatar_buttons_state()

    def _on_custom_avatar_title_changed(self, text: str):
        self.custom_avatar_title = text.strip()
        if self.selected_avatar == "custom_emoji":
            self._update_custom_path_label()

    def select_avatar_preset(self, av_id: str):
        self.selected_avatar = av_id
        self.custom_avatar_path = ""
        self._update_avatar_preview()
        self._update_custom_path_label()
        self._update_avatar_buttons_state()

    def browse_custom_avatar(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, self.t.get("set_custom_img_dialog", "Select Profile Image"), "", "Images (*.png *.jpg *.jpeg *.svg *.webp)"
        )
        if file_path:
            self.custom_avatar_path = persist_custom_avatar_file(file_path)
            self.selected_avatar = "custom"
            self._update_avatar_preview()
            self._update_custom_path_label()
            self._update_avatar_buttons_state()

    def clear_custom_avatar(self):
        self.custom_avatar_path = ""
        self.selected_avatar = "default"
        self._update_avatar_preview()
        self._update_custom_path_label()
        self._update_avatar_buttons_state()

    def _update_avatar_preview(self):
        if not hasattr(self, "lbl_avatar_preview"):
            return
        pal = get_theme_palette(self.selected_theme)
        gold = pal.get("gold", "#f4c06b")
        card_inset = pal.get("card_inset", "#2e2119")

        # 1. Custom Image file
        resolved_avatar = resolve_custom_avatar_path(self.custom_avatar_path)
        if resolved_avatar and os.path.exists(resolved_avatar):
            from aqt.qt import QPixmap
            pix = QPixmap(resolved_avatar)
            if not pix.isNull():
                scaled = pix.scaled(50, 50, Qt.AspectRatioMode.KeepAspectRatioByExpanding, Qt.TransformationMode.SmoothTransformation)
                self.lbl_avatar_preview.setPixmap(scaled)
                self.lbl_avatar_preview.setText("")
                self.lbl_avatar_preview.setStyleSheet(f"""
                    border: 2px solid {gold};
                    border-radius: 27px;
                    background-color: {card_inset};
                """)
                return

        # 2. Custom Emoji Persona
        if self.selected_avatar == "custom_emoji":
            em = getattr(self, "custom_avatar_emoji", "☕") or "☕"
            from aqt.qt import QPixmap
            self.lbl_avatar_preview.setPixmap(QPixmap())
            self.lbl_avatar_preview.setText(em)
            self.lbl_avatar_preview.setStyleSheet(f"""
                border: 2px solid {gold};
                border-radius: 27px;
                background-color: {card_inset};
                font-size: 26px;
            """)
            return

        # 3. Preset Avatar
        from aqt.qt import QPixmap
        self.lbl_avatar_preview.setPixmap(QPixmap())
        emoji_map = {
            "ankibiotic_brand": "💎", "default": "☕", "student": "🎓", "doctor": "🩺", "med_student": "🩺",
            "caduceus_student": "⚕️", "researcher": "🔬", "book": "📚", "engineer": "⚙️",
            "coder": "💻", "pharmacist": "💊", "dentist": "🦷", "lawyer": "⚖️",
            "mathematician": "📐", "linguist": "🗣️", "artist": "🎨", "writer": "✒️",
            "astronomer": "🔭", "neuro": "🧠", "champion": "🏆", "nature": "🌿",
            "historian": "🏛️", "pilot": "✈️", "morning_sun": "☀️", "night_owl": "🦉",
            "surgeon": "🔪", "psychologist": "🧘", "software_eng": "💻", "bookworm": "📖"
        }
        em = emoji_map.get(self.selected_avatar)
        if not em:
            info = AVATAR_PRESETS.get(self.selected_avatar, {})
            title = info.get("title", "")
            em = title.split()[0] if title else "☕"

        self.lbl_avatar_preview.setText(em)
        self.lbl_avatar_preview.setStyleSheet(f"""
            border: 2px solid {gold};
            border-radius: 27px;
            background-color: {card_inset};
            font-size: 26px;
        """)

    def _update_custom_path_label(self):
        if not hasattr(self, "lbl_custom_path"):
            return
        pal = get_theme_palette(self.selected_theme)
        gold = pal.get("gold", "#f4c06b")

        resolved_avatar = resolve_custom_avatar_path(self.custom_avatar_path)
        if resolved_avatar and os.path.exists(resolved_avatar):
            name = os.path.basename(resolved_avatar)
            self.lbl_custom_path.setText(self.t.get("set_custom_img_set", "✅ Selected: {name}").format(name=name))
            self.lbl_custom_path.setStyleSheet("color: #4fa85b; font-weight: 800; font-size: 12px;")
        elif self.selected_avatar == "custom_emoji":
            em = getattr(self, "custom_avatar_emoji", "☕")
            title = getattr(self, "custom_avatar_title", "")
            disp = f"{em}  {title}" if title else f"{em}  {self.t.get('set_custom_role_default', 'Custom Avatar')}"
            self.lbl_custom_path.setText(self.t.get("set_custom_av_active", "✅ Active: {title}").format(title=disp))
            self.lbl_custom_path.setStyleSheet(f"color: {gold}; font-weight: 800; font-size: 12px;")
        else:
            info = AVATAR_PRESETS.get(self.selected_avatar, AVATAR_PRESETS.get("default", {}))
            title = info.get("title", "☕")
            self.lbl_custom_path.setText(self.t.get("set_custom_av_active", "✅ Active: {title}").format(title=title))
            self.lbl_custom_path.setStyleSheet(f"color: {gold}; font-weight: 800; font-size: 12px;")

    def _update_avatar_buttons_state(self):
        pal = get_theme_palette(self.selected_theme)
        accent = pal.get("accent", "#d4a373")
        gold = pal.get("gold", "#f4c06b")
        card_bg = pal.get("card_bg", "#241a13")
        card_inset = pal.get("card_inset", "#2e2119")
        border = pal.get("border", "#4a3729")
        fg = pal.get("fg", "#faecd0")

        is_custom = bool(self.custom_avatar_path) or (self.selected_avatar == "custom_emoji")

        for aid, btn in self.avatar_buttons.items():
            info = AVATAR_PRESETS.get(aid, {})
            base_title = info.get("title", aid)
            is_active = (aid == self.selected_avatar and not is_custom)

            if is_active:
                btn.setText(f"✔  {base_title}")
                btn.setStyleSheet(f"""
                    QPushButton {{
                        background-color: {card_bg};
                        border: 2px solid {gold};
                        border-radius: 8px;
                        font-weight: 800;
                        color: {gold};
                        font-size: 13px;
                        text-align: center;
                    }}
                """)
            else:
                btn.setText(base_title)
                btn.setStyleSheet(f"""
                    QPushButton {{
                        background-color: {card_inset};
                        border: 1px solid {border};
                        border-radius: 8px;
                        color: {fg};
                        font-size: 12px;
                        text-align: center;
                    }}
                    QPushButton:hover {{
                        border-color: {accent};
                    }}
                """)

            if is_active:
                btn.setText(f"✔  {base_title}")
                btn.setStyleSheet(f"""
                    QPushButton {{
                        background-color: {card_bg};
                        border: 2px solid {gold};
                        border-radius: 8px;
                        font-weight: 800;
                        color: {gold};
                        font-size: 13px;
                        text-align: center;
                    }}
                """)
            else:
                btn.setText(base_title)
                btn.setStyleSheet(f"""
                    QPushButton {{
                        background-color: {card_inset};
                        border: 1px solid {border};
                        border-radius: 8px;
                        color: {fg};
                        font-size: 12px;
                        text-align: center;
                    }}
                    QPushButton:hover {{
                        border-color: {accent};
                        color: {gold};
                    }}
                """)

    # ============================================================
    # TAB 3: HEATMAP & STATS
    # ============================================================
    def create_heatmap_tab(self) -> QWidget:
        t = self.t
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setStyleSheet("background-color: transparent; background: transparent; border: none;")
        if scroll.viewport():
            scroll.viewport().setStyleSheet("background-color: transparent; background: transparent; border: none;")

        widget = QWidget()
        widget.setStyleSheet("background-color: transparent; background: transparent; border: none;")
        layout = QVBoxLayout(widget)
        layout.setSpacing(14)
        layout.setContentsMargins(12, 12, 12, 12)

        grp_hm = QGroupBox(t.get("set_hm_grp", "📊 Heatmap Options"))
        vbox_hm = QVBoxLayout(grp_hm)
        vbox_hm.setSpacing(10)
        vbox_hm.setContentsMargins(16, 22, 16, 16)

        row_def = QHBoxLayout()
        lbl_def = QLabel(t.get("set_hm_default_view", "Default view:"))
        lbl_def.setStyleSheet("font-size: 12px;")
        self.cmb_hm_default = QComboBox()
        self.cmb_hm_default.addItem(t.get("set_hm_view_year", "Full Year (52 Weeks)"), "year")
        self.cmb_hm_default.addItem(t.get("set_hm_view_month", "Full Month"), "month")
        self.cmb_hm_default.addItem(t.get("set_hm_view_week", "Single Week"), "week")
        self.cmb_hm_default.setMinimumWidth(200)
        cur_def = self.cfg.get("default_heatmap_view", "year")
        idx_def = self.cmb_hm_default.findData(cur_def)
        if idx_def >= 0:
            self.cmb_hm_default.setCurrentIndex(idx_def)
        row_def.addWidget(lbl_def)
        row_def.addStretch()
        row_def.addWidget(self.cmb_hm_default)
        vbox_hm.addLayout(row_def)

        row_week = QHBoxLayout()
        lbl_week = QLabel(t.get("set_hm_start_week", "Start of week:"))
        lbl_week.setStyleSheet("font-size: 12px;")
        self.cmb_start_week = QComboBox()
        self.cmb_start_week.addItem(t.get("set_hm_sun", "Sunday"), "sunday")
        self.cmb_start_week.addItem(t.get("set_hm_sat", "Saturday"), "saturday")
        self.cmb_start_week.addItem(t.get("set_hm_mon", "Monday"), "monday")
        self.cmb_start_week.setMinimumWidth(200)
        cur_sw = self.cfg.get("start_of_week", "sunday")
        idx_sw = self.cmb_start_week.findData(cur_sw)
        if idx_sw >= 0:
            self.cmb_start_week.setCurrentIndex(idx_sw)
        row_week.addWidget(lbl_week)
        row_week.addStretch()
        row_week.addWidget(self.cmb_start_week)
        vbox_hm.addLayout(row_week)

        self.chk_streak = QCheckBox(t.get("set_hm_streak_chk", "Show Streak"))
        self.chk_streak.setChecked(bool(self.cfg.get("show_streak", True)))
        self.chk_streak.setStyleSheet("font-size: 12px; font-weight: 600; margin-top: 4px;")
        vbox_hm.addWidget(self.chk_streak)

        layout.addWidget(grp_hm)

        grp_stats = QGroupBox(t.get("set_stats_grp", "📈 Live Stats"))
        vbox_stats = QVBoxLayout(grp_stats)
        vbox_stats.setSpacing(8)
        vbox_stats.setContentsMargins(16, 22, 16, 16)

        lbl_stats_note = QLabel(t.get("set_stats_sub", ""))
        lbl_stats_note.setStyleSheet("font-size: 11px; opacity: 0.85;")
        vbox_stats.addWidget(lbl_stats_note)

        self.chk_stat_studied = QCheckBox(t.get("set_stat_studied_chk", "Studied Today"))
        self.chk_stat_studied.setChecked(bool(self.cfg.get("show_stat_studied", True)))
        vbox_stats.addWidget(self.chk_stat_studied)

        self.chk_stat_retention = QCheckBox(t.get("set_stat_retention_chk", "Retention Rate"))
        self.chk_stat_retention.setChecked(bool(self.cfg.get("show_stat_retention", True)))
        vbox_stats.addWidget(self.chk_stat_retention)

        self.chk_stat_pace = QCheckBox(t.get("set_stat_pace_chk", "Pace"))
        self.chk_stat_pace.setChecked(bool(self.cfg.get("show_stat_pace", True)))
        vbox_stats.addWidget(self.chk_stat_pace)

        self.chk_stat_time = QCheckBox(t.get("set_stat_time_chk", "Study Time"))
        self.chk_stat_time.setChecked(bool(self.cfg.get("show_stat_time", True)))
        vbox_stats.addWidget(self.chk_stat_time)

        self.chk_stat_forecast = QCheckBox(t.get("set_stat_forecast_chk", "7-Day Forecast"))
        self.chk_stat_forecast.setChecked(bool(self.cfg.get("show_forecast", True)))
        vbox_stats.addWidget(self.chk_stat_forecast)

        layout.addWidget(grp_stats)
        layout.addStretch()
        scroll.setWidget(widget)
        return scroll

    # ============================================================
    # TAB: CALENDAR, EXAMS & CATEGORIES (📅 المواعيد والتصنيفات)
    # ============================================================
    def create_calendar_tab(self) -> QWidget:
        t = self.t
        widget = QWidget()
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)

        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setSpacing(14)
        layout.setContentsMargins(14, 14, 14, 14)

        grp_vis = QGroupBox(t.get("set_cal_opts_grp", "🎨 Heatmap Event Highlighting"))
        vis_layout = QVBoxLayout(grp_vis)
        vis_layout.setSpacing(10)
        vis_layout.setContentsMargins(16, 22, 16, 16)

        cal_settings = self.cfg.get("calendar_events_settings", {
            "show_border": True,
            "show_emoji": True,
            "pulse_border": True
        })

        self.chk_event_border = QCheckBox(t.get("set_cal_border_chk", "Highlight border"))
        self.chk_event_border.setChecked(bool(cal_settings.get("show_border", True)))

        self.chk_event_emoji = QCheckBox(t.get("set_cal_emoji_chk", "Show emoji"))
        self.chk_event_emoji.setChecked(bool(cal_settings.get("show_emoji", True)))

        self.chk_event_pulse = QCheckBox(t.get("set_cal_pulse_chk", "Pulse border"))
        self.chk_event_pulse.setChecked(bool(cal_settings.get("pulse_border", True)))

        self.chk_show_important_dates = QCheckBox(t.get("set_cal_list_chk", "Show upcoming dates"))
        self.chk_show_important_dates.setChecked(bool(self.cfg.get("show_important_dates", True)))

        vis_layout.addWidget(self.chk_event_border)
        vis_layout.addWidget(self.chk_event_emoji)
        vis_layout.addWidget(self.chk_event_pulse)
        vis_layout.addWidget(self.chk_show_important_dates)
        layout.addWidget(grp_vis)

        grp_cats = QGroupBox(t.get("set_cal_cats_grp", "🏷️ Categories"))
        cats_layout = QVBoxLayout(grp_cats)
        cats_layout.setSpacing(10)
        cats_layout.setContentsMargins(16, 22, 16, 16)

        lbl_cat_sub = QLabel(t.get("set_cal_cats_sub", ""))
        lbl_cat_sub.setStyleSheet("font-size: 11px; opacity: 0.8;")
        cats_layout.addWidget(lbl_cat_sub)

        self.cats_flow_widget = QWidget()
        self.cats_flow_layout = QHBoxLayout(self.cats_flow_widget)
        self.cats_flow_layout.setContentsMargins(0, 4, 0, 4)
        self.cats_flow_layout.setSpacing(8)
        self._refresh_cat_chips()
        cats_layout.addWidget(self.cats_flow_widget)

        btn_manage_all_cats = QPushButton(t.get("set_cal_cats_btn", "⚙️ Manage Categories..."))
        btn_manage_all_cats.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_manage_all_cats.setStyleSheet("padding: 6px 14px; font-weight: bold;")
        btn_manage_all_cats.clicked.connect(self._open_cat_manager)
        cats_layout.addWidget(btn_manage_all_cats)

        layout.addWidget(grp_cats)

        grp_events = QGroupBox(t.get("set_cal_table_grp", "📅 Scheduled Events"))
        events_layout = QVBoxLayout(grp_events)
        events_layout.setSpacing(10)
        events_layout.setContentsMargins(16, 22, 16, 16)

        ev_action_bar = QHBoxLayout()
        btn_add_ev = QPushButton(t.get("set_cal_add_btn", "➕ Add Exam or Event"))
        btn_add_ev.setStyleSheet("background-color: #e9b872; color: #1c1410; font-weight: 800; padding: 7px 16px; border-radius: 6px;")
        btn_add_ev.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_add_ev.clicked.connect(self._add_calendar_event)
        ev_action_bar.addWidget(btn_add_ev)
        ev_action_bar.addStretch()
        events_layout.addLayout(ev_action_bar)

        self.tbl_events = QTableWidget()
        self.tbl_events.setColumnCount(4)
        self.tbl_events.setHorizontalHeaderLabels([
            t.get("set_cal_col_date", "Date"),
            t.get("set_cal_col_cat", "Category"),
            t.get("set_cal_col_title", "Title & Notes"),
            t.get("set_cal_col_actions", "Actions")
        ])
        self.tbl_events.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self.tbl_events.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.tbl_events.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.tbl_events.setMinimumHeight(220)
        events_layout.addWidget(self.tbl_events)

        self._refresh_events_table()
        layout.addWidget(grp_events)

        layout.addStretch()
        scroll.setWidget(content)

        tab_widget = QWidget()
        tab_layout = QVBoxLayout(tab_widget)
        tab_layout.setContentsMargins(0, 0, 0, 0)
        tab_layout.addWidget(scroll)
        return tab_widget

    def _refresh_cat_chips(self):
        while self.cats_flow_layout.count() > 0:
            item = self.cats_flow_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        categories = get_event_categories()
        for cat in categories[:6]:
            emoji = cat.get("emoji", "📌")
            name = _localized_cat_name(cat, self.t, self.lang)
            col = cat.get("color", "#3b82f6")

            chip = QLabel(f"{emoji} {name}")
            chip.setStyleSheet(f"""
                background-color: {col};
                color: #ffffff;
                font-size: 11px;
                font-weight: 700;
                padding: 4px 10px;
                border-radius: 12px;
            """)
            self.cats_flow_layout.addWidget(chip)
        self.cats_flow_layout.addStretch()

    def _open_cat_manager(self):
        dlg = CategoryManagerDialog(self, on_changed=self._on_categories_changed)
        dlg.exec()

    def _on_categories_changed(self):
        self._refresh_cat_chips()
        self._refresh_events_table()

    def _add_calendar_event(self):
        dlg = EventEditDialog(self, on_saved=self._refresh_events_table)
        dlg.exec()

    def _refresh_events_table(self):
        events = sorted(get_calendar_events(), key=lambda e: e.get("date", ""))
        cats = {c["id"]: c for c in get_event_categories()}

        self.tbl_events.setRowCount(len(events))
        for row, ev in enumerate(events):
            cat = cats.get(ev.get("category_id"), {"emoji": "📌", "name": self.t.get("cat_general", "General"), "color": "#3b82f6"})

            # Date
            dt_item = QTableWidgetItem(ev.get("date", ""))
            dt_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.tbl_events.setItem(row, 0, dt_item)

            # Category Badge
            cat_widget = QWidget()
            cat_lay = QHBoxLayout(cat_widget)
            cat_lay.setContentsMargins(4, 2, 4, 2)
            cat_lbl = QLabel(f"{cat.get('emoji', '📌')} {_localized_cat_name(cat, self.t, self.lang)}")
            cat_lbl.setStyleSheet(f"background-color: {cat.get('color', '#3b82f6')}; color: #fff; padding: 2px 8px; border-radius: 10px; font-weight: bold; font-size: 11px;")
            cat_lay.addWidget(cat_lbl)
            cat_lay.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.tbl_events.setCellWidget(row, 1, cat_widget)

            # Title & Notes
            title = ev.get("title", "")
            notes = ev.get("notes", "")
            display_title = f"{title} ({notes})" if notes else title
            title_item = QTableWidgetItem(display_title)
            self.tbl_events.setItem(row, 2, title_item)

            # Actions
            act_widget = QWidget()
            act_lay = QHBoxLayout(act_widget)
            act_lay.setContentsMargins(2, 2, 2, 2)
            act_lay.setSpacing(6)

            btn_edit = QPushButton("✏️")
            btn_edit.setFixedSize(28, 26)
            btn_edit.setToolTip(self.t.get("set_cal_edit_tip", "Edit"))
            btn_edit.clicked.connect(lambda _, ev_id=ev.get("id"): self._edit_event_by_id(ev_id))
            act_lay.addWidget(btn_edit)

            btn_del = QPushButton("🗑️")
            btn_del.setFixedSize(28, 26)
            btn_del.setToolTip(self.t.get("set_cal_del_tip", "Delete"))
            btn_del.clicked.connect(lambda _, ev_id=ev.get("id"): self._delete_event_by_id(ev_id))
            act_lay.addWidget(btn_del)

            self.tbl_events.setCellWidget(row, 3, act_widget)

    def _edit_event_by_id(self, event_id: str):
        dlg = EventEditDialog(self, event_id=event_id, on_saved=self._refresh_events_table, on_deleted=self._refresh_events_table)
        dlg.exec()

    def _delete_event_by_id(self, event_id: str):
        reply = QMessageBox.question(
            self,
            self.t.get("confirm_delete_title", "Confirm Deletion"),
            self.t.get("confirm_delete_event_body", "Are you sure you want to delete this event?"),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            delete_calendar_event(event_id)
            self._refresh_events_table()
            if mw and hasattr(mw, "deckBrowser") and mw.deckBrowser:
                mw.deckBrowser.refresh()


    # ============================================================
    # TAB 4: LAYOUT & DECKS
    # ============================================================
    def create_layout_tab(self) -> QWidget:
        t = self.t
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setStyleSheet("background-color: transparent; background: transparent; border: none;")
        if scroll.viewport():
            scroll.viewport().setStyleSheet("background-color: transparent; background: transparent; border: none;")

        widget = QWidget()
        widget.setStyleSheet("background-color: transparent; background: transparent; border: none;")
        layout = QVBoxLayout(widget)
        layout.setSpacing(14)
        layout.setContentsMargins(12, 12, 12, 12)

        grp_decks = QGroupBox(t.get("set_layout_decks_grp", "🗂️ Deck Hierarchy"))
        vbox_decks = QVBoxLayout(grp_decks)
        vbox_decks.setSpacing(10)
        vbox_decks.setContentsMargins(16, 22, 16, 16)

        self.chk_collapse_decks = QCheckBox(t.get("set_layout_collapse_chk", "Collapse sub-decks"))
        self.chk_collapse_decks.setStyleSheet("font-size: 12px; font-weight: 600; padding: 4px 0;")
        self.chk_collapse_decks.setChecked(bool(self.cfg.get("decks_default_collapsed", False)))
        vbox_decks.addWidget(self.chk_collapse_decks)

        layout.addWidget(grp_decks)

        grp_nav = QGroupBox(t.get("set_layout_nav_grp", "⚡ Quick Navigation"))
        vbox_nav = QVBoxLayout(grp_nav)
        vbox_nav.setSpacing(10)
        vbox_nav.setContentsMargins(16, 22, 16, 16)

        self.chk_quick_nav = QCheckBox(t.get("set_layout_nav_chk", "Show quick action bar"))
        self.chk_quick_nav.setStyleSheet("font-size: 12px; font-weight: 600; padding: 4px 0;")
        self.chk_quick_nav.setChecked(bool(self.cfg.get("show_quick_nav", True)))
        vbox_nav.addWidget(self.chk_quick_nav)

        layout.addWidget(grp_nav)

        grp_info = QGroupBox(t.get("set_layout_tips_grp", "💡 Tips"))
        vbox_info = QVBoxLayout(grp_info)
        vbox_info.setSpacing(8)
        vbox_info.setContentsMargins(16, 22, 16, 16)
        lbl_tip1 = QLabel(t.get("set_layout_tip_1", ""))
        lbl_tip2 = QLabel(t.get("set_layout_tip_2", ""))
        lbl_tip3 = QLabel(t.get("set_layout_tip_3", ""))
        for l in (lbl_tip1, lbl_tip2, lbl_tip3):
            l.setWordWrap(True)
            l.setStyleSheet("font-size: 11px; opacity: 0.85; padding: 2px 0;")
            vbox_info.addWidget(l)

        layout.addWidget(grp_info)
        layout.addStretch()
        scroll.setWidget(widget)
        return scroll

    # ============================================================
    # TAB: GOALS, LANGUAGE & TYPOGRAPHY
    # ============================================================
    def create_general_tab(self) -> QWidget:
        t = self.t
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setStyleSheet("background-color: transparent; background: transparent; border: none;")
        if scroll.viewport():
            scroll.viewport().setStyleSheet("background-color: transparent; background: transparent; border: none;")

        widget = QWidget()
        widget.setStyleSheet("background-color: transparent; background: transparent; border: none;")
        layout = QVBoxLayout(widget)
        layout.setSpacing(14)
        layout.setContentsMargins(12, 12, 12, 12)

        # 1. Language & Direction
        grp_lang = QGroupBox(t.get("set_lang_grp", "🌐 Language & Direction"))
        vbox_lang = QVBoxLayout(grp_lang)
        vbox_lang.setSpacing(10)
        vbox_lang.setContentsMargins(16, 22, 16, 16)

        row_lang = QHBoxLayout()
        row_lang.setSpacing(12)
        lbl_lang = QLabel(t.get("set_lang_lbl", "Display language:"))
        lbl_lang.setStyleSheet("font-size: 12px; font-weight: 600;")
        self.cmb_language = QComboBox()
        self.cmb_language.addItem(t.get("set_lang_auto", "🌐 Auto (Match Anki)"), "auto")
        for l_code, l_name in get_supported_languages():
            self.cmb_language.addItem(l_name, l_code)
        self.cmb_language.setMinimumHeight(32)
        self.cmb_language.setMinimumWidth(240)
        cur_lang = self.cfg.get("language", "auto")
        idx_lang = self.cmb_language.findData(cur_lang)
        if idx_lang >= 0:
            self.cmb_language.setCurrentIndex(idx_lang)
        row_lang.addWidget(lbl_lang)
        row_lang.addStretch()
        row_lang.addWidget(self.cmb_language)
        vbox_lang.addLayout(row_lang)
        layout.addWidget(grp_lang)

        # 2. Daily Study Goal & ETA
        grp_goal = QGroupBox(t.get("set_goal_grp", "🎯 Daily Goal & ETA"))
        vbox_goal = QVBoxLayout(grp_goal)
        vbox_goal.setSpacing(10)
        vbox_goal.setContentsMargins(16, 22, 16, 16)

        self.chk_goal_enabled = QCheckBox(t.get("set_goal_chk", "Enable Daily Study Goal"))
        self.chk_goal_enabled.setStyleSheet("font-size: 12px; font-weight: 600; padding: 4px 0;")
        self.chk_goal_enabled.setChecked(bool(self.cfg.get("daily_goal_enabled", True)))
        vbox_goal.addWidget(self.chk_goal_enabled)

        row_goal = QHBoxLayout()
        row_goal.setSpacing(12)
        lbl_goal = QLabel(t.get("set_goal_lbl", "Daily target cards:"))
        lbl_goal.setStyleSheet("font-size: 12px; font-weight: 600;")
        self.spn_goal_cards = QSpinBox()
        self.spn_goal_cards.setRange(5, 5000)
        self.spn_goal_cards.setSingleStep(10)
        self.spn_goal_cards.setValue(int(self.cfg.get("daily_goal_cards", 100)))
        self.spn_goal_cards.setMinimumHeight(32)
        self.spn_goal_cards.setMinimumWidth(120)
        row_goal.addWidget(lbl_goal)
        row_goal.addStretch()
        row_goal.addWidget(self.spn_goal_cards)
        vbox_goal.addLayout(row_goal)

        self.chk_show_eta = QCheckBox(t.get("set_eta_chk", "Show Smart ETA"))
        self.chk_show_eta.setStyleSheet("font-size: 12px; font-weight: 600; padding: 4px 0;")
        self.chk_show_eta.setChecked(bool(self.cfg.get("show_eta", True)))
        vbox_goal.addWidget(self.chk_show_eta)

        layout.addWidget(grp_goal)

        # 3. Typography & UI Zoom Scaling
        grp_font = QGroupBox(t.get("set_font_grp", "🔤 Fonts & UI Scaling"))
        vbox_font = QVBoxLayout(grp_font)
        vbox_font.setSpacing(10)
        vbox_font.setContentsMargins(16, 22, 16, 16)

        row_font = QHBoxLayout()
        row_font.setSpacing(12)
        lbl_font = QLabel(t.get("set_font_lbl", "Interface font:"))
        lbl_font.setStyleSheet("font-size: 12px; font-weight: 600;")
        self.cmb_font_family = QComboBox()
        self.cmb_font_family.setMinimumHeight(32)
        self.cmb_font_family.setMinimumWidth(220)
        for f_key, f_val in get_available_fonts().items():
            self.cmb_font_family.addItem(f_val["name"], f_key)
        cur_font = self.cfg.get("font_family_preset", "cairo")
        idx_font = self.cmb_font_family.findData(cur_font)
        if idx_font >= 0:
            self.cmb_font_family.setCurrentIndex(idx_font)
        row_font.addWidget(lbl_font)
        row_font.addStretch()
        row_font.addWidget(self.cmb_font_family)
        vbox_font.addLayout(row_font)

        row_scale = QHBoxLayout()
        row_scale.setSpacing(12)
        lbl_scale = QLabel(t.get("set_scale_lbl", "Zoom Scaling:"))
        lbl_scale.setStyleSheet("font-size: 12px; font-weight: 600;")
        self.cmb_ui_scale = QComboBox()
        self.cmb_ui_scale.setMinimumHeight(32)
        self.cmb_ui_scale.setMinimumWidth(220)
        self.cmb_ui_scale.addItem(t.get("set_scale_90", "90% (Compact)"), 90)
        self.cmb_ui_scale.addItem(t.get("set_scale_100", "100% (Default)"), 100)
        self.cmb_ui_scale.addItem(t.get("set_scale_110", "110% (Large)"), 110)
        self.cmb_ui_scale.addItem(t.get("set_scale_120", "120% (Extra Large)"), 120)
        cur_scale = int(self.cfg.get("ui_scale", 100))
        idx_scale = self.cmb_ui_scale.findData(cur_scale)
        if idx_scale >= 0:
            self.cmb_ui_scale.setCurrentIndex(idx_scale)
        row_scale.addWidget(lbl_scale)
        row_scale.addStretch()
        row_scale.addWidget(self.cmb_ui_scale)
        vbox_font.addLayout(row_scale)

        layout.addWidget(grp_font)

        # 4. Performance & Low-End Hardware Mode
        grp_perf = QGroupBox(t.get("set_perf_grp", "⚡ Performance"))
        vbox_perf = QVBoxLayout(grp_perf)
        vbox_perf.setSpacing(8)
        vbox_perf.setContentsMargins(16, 22, 16, 16)

        self.chk_lite_mode = QCheckBox(t.get("set_lite_chk", "⚡ Enable Lite Mode"))
        self.chk_lite_mode.setStyleSheet("font-size: 12px; font-weight: 600; padding: 4px 0;")
        self.chk_lite_mode.setChecked(bool(self.cfg.get("lite_mode", False)))
        lbl_lite_hint = QLabel(t.get("set_lite_desc", ""))
        lbl_lite_hint.setWordWrap(True)
        lbl_lite_hint.setStyleSheet("font-size: 11px; opacity: 0.85; margin-right: 24px; line-height: 1.4;")
        vbox_perf.addWidget(self.chk_lite_mode)
        vbox_perf.addWidget(lbl_lite_hint)

        layout.addWidget(grp_perf)

        # 5. First-Run Setup Wizard Re-run
        grp_onboarding = QGroupBox(t.get("set_wizard_grp", "🚀 Setup Wizard"))
        vbox_onb = QVBoxLayout(grp_onboarding)
        vbox_onb.setSpacing(8)
        vbox_onb.setContentsMargins(16, 22, 16, 16)
        btn_run_onb = QPushButton(t.get("set_wizard_btn", "✨ Run Setup Wizard Again"))
        btn_run_onb.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_run_onb.setMinimumHeight(38)
        btn_run_onb.setStyleSheet("""
            QPushButton {
                background: rgba(244, 192, 107, 0.15);
                border: 1px solid #f4c06b;
                border-radius: 8px;
                color: #f4c06b;
                font-weight: 800;
                padding: 8px 16px;
                font-size: 12px;
            }
            QPushButton:hover {
                background: rgba(244, 192, 107, 0.28);
                color: #ffffff;
            }
        """)
        def _launch_wizard():
            self.reject()
            from .onboarding_dialog import open_onboarding_dialog
            open_onboarding_dialog()
        btn_run_onb.clicked.connect(_launch_wizard)
        vbox_onb.addWidget(btn_run_onb)
        layout.addWidget(grp_onboarding)

        layout.addStretch()
        scroll.setWidget(widget)
        return scroll

    # ============================================================
    # TAB: ACHIEVEMENTS & BADGES
    # ============================================================
    def create_badges_tab(self) -> QWidget:
        t = self.t
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setSpacing(12)
        layout.setContentsMargins(14, 14, 14, 14)

        grp_display = QGroupBox(t.get("set_badges_opts_grp", "🎛️ Badges Display"))
        form_display = QVBoxLayout(grp_display)
        form_display.setSpacing(10)
        form_display.setContentsMargins(16, 22, 16, 16)

        self.chk_show_badges = QCheckBox(t.get("show_badges_setting", "Show Badges"))
        self.chk_show_badges.setChecked(bool(self.cfg.get("show_badges", True)))
        form_display.addWidget(self.chk_show_badges)

        self.chk_badges_default_collapsed = QCheckBox(t.get("badges_default_collapsed_setting", "Collapse by default"))
        self.chk_badges_default_collapsed.setChecked(bool(self.cfg.get("badges_default_collapsed", True)))
        form_display.addWidget(self.chk_badges_default_collapsed)

        layout.addWidget(grp_display)

        lbl_info = QLabel(t.get("set_badges_sub", ""))
        lbl_info.setStyleSheet("font-size: 12px; font-weight: 700; margin-top: 4px;")
        layout.addWidget(lbl_info)

        self._badges_loaded = False
        self.badges_scroll = QScrollArea()
        self.badges_scroll.setWidgetResizable(True)
        self.badges_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.badges_scroll.setStyleSheet("background-color: transparent; background: transparent; border: none;")
        if self.badges_scroll.viewport():
            self.badges_scroll.viewport().setStyleSheet("background-color: transparent; background: transparent; border: none;")
        self.badges_scroll_content = QWidget()
        self.badges_scroll_content.setStyleSheet("background-color: transparent; background: transparent; border: none;")
        self.badges_grid = QGridLayout(self.badges_scroll_content)
        self.badges_grid.setSpacing(10)
        self.badges_scroll.setWidget(self.badges_scroll_content)
        layout.addWidget(self.badges_scroll)

        return widget

    def _on_tab_changed(self, index: int):
        if hasattr(self, "tab_badges") and self.tabs.widget(index) == self.tab_badges:
            self._load_badges_if_needed()

    def _load_badges_if_needed(self):
        if getattr(self, "_badges_loaded", False):
            return
        self._badges_loaded = True

        # Compute badges live only when tab is viewed
        cur_lang = self.cfg.get("language", "auto")
        stats = get_stats_data(lang=cur_lang)
        hm_data = get_ankibiotic_heatmap_data()
        badges = compute_badges(stats, total_reviews_ever=hm_data.get("total_reviews", 0), lang=cur_lang)

        pal = get_theme_palette(self.selected_theme)
        card_bg = pal.get("card_bg", "#241a13")
        card_inset = pal.get("card_inset", "#2e2119")
        border = pal.get("border", "#4a3729")
        gold = pal.get("gold", "#f4c06b")
        fg = pal.get("fg", "#faecd0")
        fg_muted = pal.get("fg_muted", "#a89080")

        for idx, b in enumerate(badges):
            b_box = QFrame()
            b_box.setFrameShape(QFrame.Shape.StyledPanel)
            is_unlocked = b["unlocked"]
            border_color = gold if is_unlocked else border
            bg_color = card_bg if is_unlocked else card_inset

            b_box.setStyleSheet(f"""
                QFrame {{
                    background-color: {bg_color};
                    border: 1px solid {border_color};
                    border-radius: 10px;
                    padding: 10px;
                }}
            """)

            if not is_unlocked:
                try:
                    from aqt.qt import QGraphicsOpacityEffect
                    op_effect = QGraphicsOpacityEffect(b_box)
                    op_effect.setOpacity(0.55)
                    b_box.setGraphicsEffect(op_effect)
                except Exception:
                    pass

            b_layout = QVBoxLayout(b_box)
            b_layout.setSpacing(4)

            top_row = QHBoxLayout()
            lbl_icon = QLabel(b["icon"])
            lbl_icon.setStyleSheet("font-size: 22px;")
            top_row.addWidget(lbl_icon)

            status_text = self.t.get("set_badge_unlocked", "✅ Unlocked") if is_unlocked else self.t.get("set_badge_locked", "🔒 In Progress")
            status_color = "#5b8e55" if is_unlocked else fg_muted
            lbl_status = QLabel(status_text)
            lbl_status.setStyleSheet(f"font-size: 10px; font-weight: 800; color: {status_color};")
            top_row.addStretch()
            top_row.addWidget(lbl_status)
            b_layout.addLayout(top_row)

            lbl_title = QLabel(b["title"])
            lbl_title.setStyleSheet(f"font-size: 13px; font-weight: 800; color: {gold if is_unlocked else fg};")
            b_layout.addWidget(lbl_title)

            lbl_desc = QLabel(b["desc"])
            lbl_desc.setWordWrap(True)
            lbl_desc.setStyleSheet(f"font-size: 10px; color: {fg_muted};")
            b_layout.addWidget(lbl_desc)

            lbl_prog = QLabel(self.t.get("set_badge_progress", "Progress: {prog}").format(prog=b["progress_str"]))
            lbl_prog.setStyleSheet(f"font-size: 10px; font-weight: 700; color: {fg}; margin-top: 4px;")
            b_layout.addWidget(lbl_prog)

            row = idx // 2
            col = idx % 2
            self.badges_grid.addWidget(b_box, row, col)

    # ============================================================
    # THEME STYLING
    # ============================================================

    def apply_dialog_theme(self, theme_id: str):
        """Styles the dialog and all its tabs to match the chosen theme palette."""
        pal = get_theme_palette(theme_id)
        bg = pal["bg"]
        card_bg = pal["card_bg"]
        card_inset = pal["card_inset"]
        border = pal["border"]
        fg = pal["fg"]
        fg_muted = pal["fg_muted"]
        accent = pal["accent"]
        accent_hover = pal["accent_hover"]
        gold = pal["gold"]

        qss = f"""
            QDialog {{
                background-color: {bg};
                color: {fg};
                font-family: 'Cairo', 'Segoe UI', Tahoma, sans-serif;
            }}
            QScrollArea, QScrollArea > QWidget, QAbstractScrollArea, QAbstractScrollArea::viewport {{
                background-color: transparent;
                background: transparent;
                border: none;
            }}
            QLabel {{
                color: {fg};
            }}
            QTabWidget::pane {{
                border: 1px solid {border};
                border-radius: 12px;
                background-color: {card_bg};
                padding: 6px;
                top: -1px;
            }}
            QTabBar::tab {{
                background-color: {card_inset};
                color: {fg_muted};
                border: 1px solid {border};
                border-bottom: none;
                border-top-left-radius: 8px;
                border-top-right-radius: 8px;
                padding: 6px 11px;
                font-weight: 700;
                font-size: 11px;
                margin-left: 2px;
            }}
            QTabBar::tab:selected {{
                background-color: {card_bg};
                color: {gold};
                border-bottom: 2px solid {accent};
            }}
            QTabBar::tab:hover:!selected {{
                background-color: {card_bg};
                color: {fg};
            }}
            QGroupBox {{
                background-color: {card_bg};
                border: 1px solid {border};
                border-radius: 10px;
                margin-top: 14px;
                padding-top: 16px;
                font-weight: bold;
                color: {gold};
            }}
            QGroupBox::title {{
                subcontrol-origin: margin;
                subcontrol-position: top right;
                padding: 0 8px;
                color: {gold};
            }}
            QComboBox, QSpinBox, QDoubleSpinBox, QLineEdit {{
                background-color: {card_inset};
                border: 1px solid {border};
                border-radius: 8px;
                padding: 6px 10px;
                color: {fg};
                font-size: 13px;
                selection-background-color: {accent};
            }}
            QComboBox QAbstractItemView {{
                background-color: {card_bg};
                border: 1px solid {border};
                selection-background-color: {accent};
                color: {fg};
            }}
            QCheckBox {{
                color: {fg};
                font-size: 12px;
                spacing: 8px;
            }}
            QCheckBox::indicator {{
                width: 18px;
                height: 18px;
                border-radius: 4px;
                border: 1px solid {border};
                background-color: {card_inset};
            }}
            QCheckBox::indicator:checked {{
                background-color: {accent};
                border-color: {accent};
            }}
            QPushButton {{
                background-color: {card_inset};
                color: {fg};
                border: 1px solid {border};
                border-radius: 8px;
                padding: 7px 14px;
                font-size: 12px;
            }}
            QPushButton:hover {{
                border-color: {accent};
                color: {gold};
            }}
            QPushButton#btn_save {{
                background-color: {accent};
                color: {bg};
                border: none;
                font-weight: 800;
                font-size: 13px;
            }}
            QPushButton#btn_save:hover {{
                background-color: {accent_hover};
            }}
            QPushButton#btn_reset {{
                background-color: transparent;
                border: 1px solid #732d2d;
                color: #e06666;
            }}
            QPushButton#btn_reset:hover {{
                background-color: #4a1e1e;
            }}
            QScrollBar:vertical {{
                border: none;
                background-color: {card_inset};
                width: 6px;
                border-radius: 3px;
                margin: 0px;
            }}
            QScrollBar::handle:vertical {{
                background-color: {border};
                border-radius: 3px;
                min-height: 25px;
            }}
            QScrollBar::handle:vertical:hover {{
                background-color: {accent};
            }}
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
                height: 0px;
            }}
        """
        self.setStyleSheet(qss)
        self._update_theme_cards_state()
        self._update_avatar_buttons_state()
        self._update_mode_buttons_style()
        self._update_category_buttons_style()
        self._update_avatar_preview()
        self._update_custom_path_label()
        if hasattr(self, "scroll_av") and self.scroll_av:
            self.scroll_av.setStyleSheet("background-color: transparent; background: transparent; border: none;")
            if self.scroll_av.viewport():
                self.scroll_av.viewport().setStyleSheet("background-color: transparent; background: transparent; border: none;")

    # ============================================================
    # SAVE & RESET
    # ============================================================
    def reset_defaults(self):
        """Reset configuration to defaults."""
        reply = QMessageBox.question(
            self,
            self.t.get("set_reset_title", "Reset to Defaults"),
            self.t.get("set_reset_msg", "Are you sure you want to restore defaults?"),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            reset_config()
            self.accept()
            if mw and hasattr(mw, "deckBrowser") and mw.deckBrowser:
                mw.deckBrowser.refresh()

    def save(self):
        invalidate_cache()
        self.cfg = load_config()

        # Themes & Appearance
        self.cfg["theme"] = self.selected_theme
        if is_theme_light(self.selected_theme):
            self.cfg["last_light_theme"] = self.selected_theme
        else:
            self.cfg["last_dark_theme"] = self.selected_theme
        self.cfg["card_radius"] = self.spn_radius.value()
        self.cfg["card_opacity"] = self.spn_opacity.value()
        if hasattr(self, "cmb_logo_style"):
            self.cfg["logo_style"] = self.cmb_logo_style.currentData() or "official"

        # Goals, Language & Typography
        self.cfg["lite_mode"] = self.chk_lite_mode.isChecked()
        self.cfg["language"] = self.cmb_language.currentData() or "auto"
        self.cfg["daily_goal_enabled"] = self.chk_goal_enabled.isChecked()
        self.cfg["daily_goal_cards"] = self.spn_goal_cards.value()
        self.cfg["show_eta"] = self.chk_show_eta.isChecked()
        self.cfg["font_family_preset"] = self.cmb_font_family.currentData() or "cairo"
        self.cfg["ui_scale"] = int(self.cmb_ui_scale.currentData() or 100)

        # Profile
        self.cfg["user_name"] = self.txt_username.text().strip() or self.t.get("default_user_name", "Learner")
        self.cfg["profile_subtitle"] = self.txt_subtitle.text().strip() or ""
        self.cfg["avatar_type"] = self.selected_avatar
        self.cfg["custom_avatar_path"] = self.custom_avatar_path
        self.cfg["custom_avatar_emoji"] = getattr(self, "custom_avatar_emoji", "☕")
        self.cfg["custom_avatar_title"] = getattr(self, "custom_avatar_title", "")


        # Heatmap & Stats
        self.cfg["default_heatmap_view"] = self.cmb_hm_default.currentData() or "year"
        self.cfg["start_of_week"] = self.cmb_start_week.currentData() or "sunday"
        self.cfg["show_streak"] = self.chk_streak.isChecked()
        self.cfg["show_stat_studied"] = self.chk_stat_studied.isChecked()
        self.cfg["show_stat_retention"] = self.chk_stat_retention.isChecked()
        self.cfg["show_stat_pace"] = self.chk_stat_pace.isChecked()
        self.cfg["show_stat_time"] = self.chk_stat_time.isChecked()
        if hasattr(self, "chk_stat_forecast"):
            self.cfg["show_forecast"] = self.chk_stat_forecast.isChecked()

        # Layout & Decks & Badges
        self.cfg["decks_default_collapsed"] = self.chk_collapse_decks.isChecked()
        self.cfg["show_quick_nav"] = self.chk_quick_nav.isChecked()
        self.cfg["show_badges"] = self.chk_show_badges.isChecked()
        self.cfg["badges_default_collapsed"] = self.chk_badges_default_collapsed.isChecked()

        # Calendar & Events Settings
        if hasattr(self, "chk_show_important_dates"):
            self.cfg["show_important_dates"] = self.chk_show_important_dates.isChecked()
        if hasattr(self, "chk_event_border"):
            self.cfg["calendar_events_settings"] = {
                "show_border": self.chk_event_border.isChecked(),
                "show_emoji": self.chk_event_emoji.isChecked(),
                "pulse_border": self.chk_event_pulse.isChecked()
            }

        save_config(self.cfg)
        self.accept()

        try:
            from aqt.theme import theme_manager, Theme
            is_light = is_theme_light(self.selected_theme)
            target_mode = Theme.LIGHT if is_light else Theme.DARK
            if hasattr(mw, "pm") and hasattr(mw.pm, "set_theme"):
                cur_pm_theme = mw.pm.theme() if callable(getattr(mw.pm, "theme", None)) else getattr(mw.pm, "theme", None)
                if cur_pm_theme != target_mode:
                    mw.pm.set_theme(target_mode)
                    theme_manager.apply_style()
        except Exception:
            pass

        # Refresh DeckBrowser to immediately show changes
        if mw and hasattr(mw, "deckBrowser") and mw.deckBrowser:
            mw.deckBrowser.refresh()


def open_settings_dialog(tab_name: Optional[str] = None):
    dlg = AnkiBioticSettingsDialog(mw, initial_tab=tab_name)
    dlg.exec()
