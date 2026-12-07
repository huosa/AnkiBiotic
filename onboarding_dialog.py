"""
AnkiBiotic - First-Run Onboarding & Welcome Setup Wizard
Allows first-time users to personalize their Name, Avatar, Daily Goal, Theme, and Language
in a single welcome dialog on their very first launch.
Supports all 11 languages + Auto-detect matching Anki's active UI language.
"""

from typing import Optional
from aqt.qt import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QComboBox, QSpinBox, QFrame, Qt, QWidget,
    QScrollArea, QGridLayout, QSizePolicy, QLocale
)
from aqt import mw

from .config import (
    load_config, save_config, invalidate_cache,
    is_theme_light
)
from .i18n import get_t, resolve_lang, get_supported_languages


class AnkiBioticOnboardingDialog(QDialog):
    """First-run setup wizard dialog shown exclusively on first launch."""

    def __init__(self, parent=None):
        super().__init__(parent or mw)
        self.cfg = load_config()

        # Initial choices
        self.selected_theme = self.cfg.get("theme", "sapphire_platinum")
        self.selected_avatar = self.cfg.get("avatar_type", "custom_emoji")
        self.selected_emoji = self.cfg.get("custom_avatar_emoji", "🩺")
        self._active_av_btn_id = "med_stetho"
        self.selected_goal = int(self.cfg.get("daily_goal_cards", 100))
        self.selected_lang = self.cfg.get("language", "auto")
        self.t = get_t(self.selected_lang)

        self.setMinimumWidth(620)
        self.setMinimumHeight(680)
        self.resize(650, 720)

        self._init_ui()
        self._apply_styling()
        self._apply_translations()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setSpacing(14)
        main_layout.setContentsMargins(20, 20, 20, 20)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setStyleSheet("background: transparent;")
        if scroll.viewport():
            scroll.viewport().setStyleSheet("background: transparent;")

        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setSpacing(16)
        layout.setContentsMargins(4, 4, 4, 4)

        # 1. Hero Welcome Header
        hero_box = QFrame()
        hero_box.setObjectName("heroBox")
        hero_row = QHBoxLayout(hero_box)
        hero_row.setSpacing(14)
        hero_row.setContentsMargins(18, 16, 18, 16)

        import os
        from aqt.qt import QPixmap
        icon_path = os.path.join(os.path.dirname(__file__), "web", "ankibiotic_icon.png")
        if os.path.exists(icon_path):
            lbl_logo = QLabel()
            lbl_logo.setFixedSize(56, 56)
            lbl_logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
            pix = QPixmap(icon_path)
            if not pix.isNull():
                lbl_logo.setPixmap(pix.scaled(52, 52, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
            hero_row.addWidget(lbl_logo, 0, Qt.AlignmentFlag.AlignVCenter)

        hero_layout = QVBoxLayout()
        hero_layout.setSpacing(6)
        hero_layout.setContentsMargins(0, 0, 0, 0)

        self.lbl_welcome_badge = QLabel()
        self.lbl_welcome_badge.setStyleSheet("font-size: 11px; font-weight: 800; color: #dce6f5; letter-spacing: 0.5px;")
        hero_layout.addWidget(self.lbl_welcome_badge)

        self.lbl_hero_title = QLabel()
        self.lbl_hero_title.setStyleSheet("font-size: 20px; font-weight: 900; color: #f5efe6;")
        hero_layout.addWidget(self.lbl_hero_title)

        self.lbl_hero_sub = QLabel()
        self.lbl_hero_sub.setWordWrap(True)
        self.lbl_hero_sub.setStyleSheet("font-size: 12px; color: #98a7bc; line-height: 1.4;")
        hero_layout.addWidget(self.lbl_hero_sub)
        hero_row.addLayout(hero_layout, 1)
        layout.addWidget(hero_box)

        # 2. Name & Title Section
        card_profile = QFrame()
        card_profile.setObjectName("sectionCard")
        profile_layout = QVBoxLayout(card_profile)
        profile_layout.setSpacing(10)
        profile_layout.setContentsMargins(16, 14, 16, 14)

        self.lbl_sec1 = QLabel()
        self.lbl_sec1.setStyleSheet("font-size: 13px; font-weight: 800; color: #f4c06b;")
        profile_layout.addWidget(self.lbl_sec1)

        row_name = QHBoxLayout()
        row_name.setSpacing(12)

        col_name = QVBoxLayout()
        self.lbl_name = QLabel()
        self.lbl_name.setStyleSheet("font-size: 11px; font-weight: 700; color: #e0d0c0;")
        self.txt_name = QLineEdit()
        current_name = self.cfg.get("user_name", "")
        if current_name in ("المستخدم", "User", "Learner"):
            current_name = ""
        self.txt_name.setText(current_name)
        self.txt_name.setStyleSheet("padding: 8px 10px; border-radius: 8px; font-size: 12px;")
        self.txt_name.textChanged.connect(self._update_live_preview)
        col_name.addWidget(self.lbl_name)
        col_name.addWidget(self.txt_name)
        row_name.addLayout(col_name, 1)

        col_sub = QVBoxLayout()
        self.lbl_sub = QLabel()
        self.lbl_sub.setStyleSheet("font-size: 11px; font-weight: 700; color: #e0d0c0;")
        self.txt_subtitle = QLineEdit()
        current_sub = self.cfg.get("profile_subtitle", "")
        if current_sub in ("طالب علم ومراجع متميز", "Avid Scholar & Continuous Learner"):
            current_sub = ""
        self.txt_subtitle.setText(current_sub)
        self.txt_subtitle.setStyleSheet("padding: 8px 10px; border-radius: 8px; font-size: 12px;")
        self.txt_subtitle.textChanged.connect(self._update_live_preview)
        col_sub.addWidget(self.lbl_sub)
        col_sub.addWidget(self.txt_subtitle)
        row_name.addLayout(col_sub, 1)
        profile_layout.addLayout(row_name)

        self.lbl_chips_hint = QLabel()
        self.lbl_chips_hint.setStyleSheet("font-size: 11px; color: #a09080; margin-top: 2px;")
        profile_layout.addWidget(self.lbl_chips_hint)

        chips_row = QHBoxLayout()
        chips_row.setSpacing(6)
        self.chip_buttons = []
        for idx in range(1, 6):
            chip_btn = QPushButton()
            chip_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            chip_btn.setStyleSheet("""
                QPushButton {
                    background: rgba(255, 255, 255, 0.05);
                    border: 1px solid rgba(244, 192, 107, 0.25);
                    border-radius: 12px;
                    padding: 4px 10px;
                    font-size: 11px;
                    color: #d8c8b8;
                }
                QPushButton:hover {
                    background: rgba(244, 192, 107, 0.15);
                    border-color: #f4c06b;
                    color: #ffffff;
                }
            """)
            chip_btn.clicked.connect(lambda checked, i=idx: self._apply_preset_title(i))
            self.chip_buttons.append((idx, chip_btn))
            chips_row.addWidget(chip_btn)
        chips_row.addStretch()
        profile_layout.addLayout(chips_row)
        layout.addWidget(card_profile)

        # 3. Avatar Picker & Live Profile Preview Section
        card_avatar = QFrame()
        card_avatar.setObjectName("sectionCard")
        av_layout = QVBoxLayout(card_avatar)
        av_layout.setSpacing(12)
        av_layout.setContentsMargins(16, 14, 16, 14)

        self.lbl_sec2 = QLabel()
        self.lbl_sec2.setStyleSheet("font-size: 13px; font-weight: 800; color: #f4c06b;")
        av_layout.addWidget(self.lbl_sec2)

        self.lbl_av_sub = QLabel()
        self.lbl_av_sub.setStyleSheet("font-size: 11px; color: #a09080;")
        av_layout.addWidget(self.lbl_av_sub)

        # Live Profile Preview Banner
        prev_card = QFrame()
        prev_card.setStyleSheet("""
            QFrame {
                background: rgba(255, 255, 255, 0.04);
                border: 1px solid rgba(244, 192, 107, 0.35);
                border-radius: 12px;
                padding: 10px 14px;
            }
        """)
        prev_layout = QHBoxLayout(prev_card)
        prev_layout.setSpacing(12)
        prev_layout.setContentsMargins(10, 8, 10, 8)

        self.lbl_prev_avatar = QLabel(self.selected_emoji)
        self.lbl_prev_avatar.setFixedSize(52, 52)
        self.lbl_prev_avatar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_prev_avatar.setStyleSheet("""
            background: #2a1c14;
            border: 2px solid #f4c06b;
            border-radius: 26px;
            font-size: 26px;
        """)

        prev_info = QVBoxLayout()
        prev_info.setSpacing(3)
        prev_info.setAlignment(Qt.AlignmentFlag.AlignVCenter)
        self.lbl_prev_name = QLabel()
        self.lbl_prev_name.setStyleSheet("font-size: 14px; font-weight: 800; color: #ffffff;")
        self.lbl_prev_sub = QLabel()
        self.lbl_prev_sub.setStyleSheet("font-size: 11px; color: #f4c06b; font-weight: 600;")
        prev_info.addWidget(self.lbl_prev_name)
        prev_info.addWidget(self.lbl_prev_sub)

        self.prev_badge = QLabel()
        self.prev_badge.setStyleSheet("font-size: 10px; color: #a09080; background: rgba(255,255,255,0.05); padding: 5px 10px; border-radius: 10px;")

        prev_layout.addWidget(self.lbl_prev_avatar)
        prev_layout.addLayout(prev_info, 1)
        prev_layout.addWidget(self.prev_badge)
        av_layout.addWidget(prev_card)

        av_grid = QGridLayout()
        av_grid.setSpacing(10)

        self.av_buttons = {}
        self.av_meta = [
            ("med_stetho", "🩺", "onb_av_stetho"),
            ("med_doc", "👨‍⚕️", "onb_av_doc_m"),
            ("med_doc_f", "👩‍⚕️", "onb_av_doc_f"),
            ("med_micro", "🔬", "onb_av_micro"),
            ("med_brain", "🧠", "onb_av_brain"),
            ("med_dna", "🧬", "onb_av_dna"),
            ("academic_grad", "🎓", "onb_av_grad"),
            ("coffee", "☕", "onb_av_coffee")
        ]

        for idx, (av_id, emoji_char, _key) in enumerate(self.av_meta):
            btn = QPushButton()
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setMinimumHeight(46)
            btn.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            btn.clicked.connect(lambda checked, aid=av_id, em=emoji_char: self._select_avatar(aid, em))
            self.av_buttons[av_id] = btn
            av_grid.addWidget(btn, idx // 4, idx % 4)

        av_layout.addLayout(av_grid)

        custom_em_row = QHBoxLayout()
        custom_em_row.setSpacing(8)
        self.lbl_cust_em = QLabel()
        self.lbl_cust_em.setStyleSheet("font-size: 11px; color: #a09080;")
        self.txt_custom_emoji = QLineEdit()
        self.txt_custom_emoji.setMaxLength(4)
        self.txt_custom_emoji.setStyleSheet("padding: 5px 8px; border-radius: 6px; font-size: 13px; max-width: 140px;")
        self.txt_custom_emoji.textChanged.connect(self._on_custom_emoji_typed)
        custom_em_row.addWidget(self.lbl_cust_em)
        custom_em_row.addWidget(self.txt_custom_emoji)
        custom_em_row.addStretch()
        av_layout.addLayout(custom_em_row)

        layout.addWidget(card_avatar)

        # 4. Daily Goal Section
        card_goal = QFrame()
        card_goal.setObjectName("sectionCard")
        goal_layout = QVBoxLayout(card_goal)
        goal_layout.setSpacing(10)
        goal_layout.setContentsMargins(16, 14, 16, 14)

        self.lbl_sec3 = QLabel()
        self.lbl_sec3.setStyleSheet("font-size: 13px; font-weight: 800; color: #f4c06b;")
        goal_layout.addWidget(self.lbl_sec3)

        self.lbl_goal_sub = QLabel()
        self.lbl_goal_sub.setStyleSheet("font-size: 11px; color: #a09080;")
        goal_layout.addWidget(self.lbl_goal_sub)

        goal_pills_row = QHBoxLayout()
        goal_pills_row.setSpacing(8)
        self.goal_buttons = {}
        self.goal_keys = [(30, "onb_goal_30"), (50, "onb_goal_50"), (100, "onb_goal_100"), (200, "onb_goal_200")]

        for val, _gkey in self.goal_keys:
            btn = QPushButton()
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setMinimumHeight(44)
            btn.clicked.connect(lambda checked, v=val: self._select_goal(v))
            self.goal_buttons[val] = btn
            goal_pills_row.addWidget(btn)

        goal_layout.addLayout(goal_pills_row)

        row_custom_goal = QHBoxLayout()
        self.lbl_cg = QLabel()
        self.lbl_cg.setStyleSheet("font-size: 11px; color: #c0b0a0;")
        self.spn_custom_goal = QSpinBox()
        self.spn_custom_goal.setRange(5, 2000)
        self.spn_custom_goal.setValue(self.selected_goal)
        self.spn_custom_goal.setStyleSheet("padding: 4px 8px; border-radius: 6px; font-size: 12px;")
        self.spn_custom_goal.valueChanged.connect(self._on_custom_goal_changed)
        row_custom_goal.addWidget(self.lbl_cg)
        row_custom_goal.addWidget(self.spn_custom_goal)
        row_custom_goal.addStretch()
        goal_layout.addLayout(row_custom_goal)

        layout.addWidget(card_goal)

        # 5. Theme & Appearance Mode
        card_theme = QFrame()
        card_theme.setObjectName("sectionCard")
        theme_layout = QVBoxLayout(card_theme)
        theme_layout.setSpacing(10)
        theme_layout.setContentsMargins(16, 14, 16, 14)

        self.lbl_sec4 = QLabel()
        self.lbl_sec4.setStyleSheet("font-size: 13px; font-weight: 800; color: #f4c06b;")
        theme_layout.addWidget(self.lbl_sec4)

        theme_modes_row = QHBoxLayout()
        theme_modes_row.setSpacing(10)

        self.btn_mode_dark = QPushButton()
        self.btn_mode_dark.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_mode_dark.clicked.connect(lambda: self._select_theme_mode("dark"))

        self.btn_mode_light = QPushButton()
        self.btn_mode_light.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_mode_light.clicked.connect(lambda: self._select_theme_mode("light"))

        theme_modes_row.addWidget(self.btn_mode_dark, 1)
        theme_modes_row.addWidget(self.btn_mode_light, 1)
        theme_layout.addLayout(theme_modes_row)
        layout.addWidget(card_theme)

        # 6. Language Selection (Auto + 11 Languages)
        card_lang = QFrame()
        card_lang.setObjectName("sectionCard")
        lang_layout = QHBoxLayout(card_lang)
        lang_layout.setSpacing(10)
        lang_layout.setContentsMargins(16, 12, 16, 12)

        self.lbl_sec5 = QLabel()
        self.lbl_sec5.setStyleSheet("font-size: 12px; font-weight: 700; color: #f4c06b;")
        self.cmb_lang = QComboBox()
        self.cmb_lang.addItem(self.t.get("set_lang_auto", "🌐 Auto (Match Anki)"), "auto")
        for l_code, l_name in get_supported_languages():
            self.cmb_lang.addItem(l_name, l_code)
        idx_l = self.cmb_lang.findData(self.selected_lang)
        if idx_l >= 0:
            self.cmb_lang.setCurrentIndex(idx_l)
        self.cmb_lang.setStyleSheet("padding: 4px 10px; border-radius: 6px; font-size: 12px;")
        self.cmb_lang.currentIndexChanged.connect(self._on_lang_changed)

        lang_layout.addWidget(self.lbl_sec5)
        lang_layout.addWidget(self.cmb_lang)
        lang_layout.addStretch()
        layout.addWidget(card_lang)

        scroll.setWidget(container)
        main_layout.addWidget(scroll, 1)

        # Bottom Action Controls
        btn_bar = QHBoxLayout()
        btn_bar.setSpacing(12)

        self.btn_skip = QPushButton()
        self.btn_skip.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_skip.setStyleSheet("""
            QPushButton {
                background: transparent;
                border: 1px solid rgba(255, 255, 255, 0.15);
                border-radius: 8px;
                color: #a09080;
                padding: 10px 16px;
                font-size: 12px;
            }
            QPushButton:hover {
                border-color: #d0c0b0;
                color: #ffffff;
            }
        """)
        self.btn_skip.clicked.connect(self._skip_and_close)

        self.btn_finish = QPushButton()
        self.btn_finish.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_finish.setObjectName("btnFinish")
        self.btn_finish.setStyleSheet("""
            QPushButton#btnFinish {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #f4c06b, stop:1 #e09b3d);
                border: none;
                border-radius: 8px;
                color: #1a120e;
                font-weight: 900;
                font-size: 14px;
                padding: 12px 28px;
            }
            QPushButton#btnFinish:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #ffd485, stop:1 #f0aa4c);
            }
        """)
        self.btn_finish.clicked.connect(self._save_and_start)

        btn_bar.addWidget(self.btn_skip)
        btn_bar.addStretch()
        btn_bar.addWidget(self.btn_finish)
        main_layout.addLayout(btn_bar)

        self._update_avatar_ui()
        self._update_goal_ui()
        self._update_theme_ui()

    def _apply_translations(self):
        self.t = get_t(self.selected_lang)
        t = self.t
        is_rtl = (t.get("dir") == "rtl")
        target_dir = Qt.LayoutDirection.RightToLeft if is_rtl else Qt.LayoutDirection.LeftToRight
        target_loc = QLocale(QLocale.Language.Arabic, QLocale.Country.Egypt) if is_rtl else QLocale.c()

        def _qb(txt: str) -> str:
            s = (txt or "").replace("&", "&&")
            return s if is_rtl else ("\u200e" + s if s else "")

        def _ql(txt: str) -> str:
            s = txt or ""
            return s if is_rtl else ("\u200e" + s if s else "")

        self.setWindowTitle(_ql(t.get("onb_window_title", "✨ Welcome to AnkiBiotic")))
        self.setLayoutDirection(target_dir)
        self.setLocale(target_loc)
        if hasattr(self, "spn_custom_goal"):
            self.spn_custom_goal.setLocale(target_loc)
            self.spn_custom_goal.setLayoutDirection(target_dir)

        self.lbl_welcome_badge.setText(_ql(t.get("onb_badge", "🚀 First-Time Setup")))
        self.lbl_hero_title.setText(_ql(t.get("onb_hero_title", "✨ Welcome to AnkiBiotic!")))
        self.lbl_hero_sub.setText(_ql(t.get("onb_hero_sub", "")))

        self.lbl_sec1.setText(_ql(t.get("onb_sec1", "")))
        self.lbl_name.setText(_ql(t.get("onb_lbl_name", "")))
        self.txt_name.setPlaceholderText(_ql(t.get("onb_name_placeholder", "Dr.xxxx")))
        self.lbl_sub.setText(_ql(t.get("onb_lbl_sub", "")))
        self.txt_subtitle.setPlaceholderText(_ql(t.get("onb_sub_placeholder", "")))
        self.lbl_chips_hint.setText(_ql(t.get("onb_quick_titles", "")))

        for idx, btn in self.chip_buttons:
            btn.setLayoutDirection(target_dir)
            btn.setText(_qb(t.get(f"onb_title_preset_{idx}", "")))

        self.lbl_sec2.setText(_ql(t.get("onb_sec2", "")))
        self.lbl_av_sub.setText(_ql(t.get("onb_sec2_sub", "")))
        self.prev_badge.setText(_ql(t.get("onb_preview_caption", "")))
        self.lbl_cust_em.setText(_ql(t.get("onb_custom_emoji_lbl", "")))
        self.txt_custom_emoji.setPlaceholderText(_ql(t.get("onb_custom_emoji_ph", "")))

        for av_id, emoji_char, key in self.av_meta:
            if av_id in self.av_buttons:
                self.av_buttons[av_id].setLayoutDirection(target_dir)
                self.av_buttons[av_id].setText(_qb(f"{emoji_char}  {t.get(key, '')}"))

        self.lbl_sec3.setText(_ql(t.get("onb_sec3", "")))
        self.lbl_goal_sub.setText(_ql(t.get("onb_sec3_sub", "")))
        for val, gkey in self.goal_keys:
            if val in self.goal_buttons:
                self.goal_buttons[val].setLayoutDirection(target_dir)
                self.goal_buttons[val].setText(_qb(t.get(gkey, str(val))))
        self.lbl_cg.setText(_ql(t.get("onb_custom_goal_lbl", "")))

        self.lbl_sec4.setText(_ql(t.get("onb_sec4", "")))
        self.btn_mode_dark.setLayoutDirection(target_dir)
        self.btn_mode_dark.setText(_qb(t.get("onb_mode_dark", "Dark Mode")))
        self.btn_mode_light.setLayoutDirection(target_dir)
        self.btn_mode_light.setText(_qb(t.get("onb_mode_light", "Day Mode")))

        self.lbl_sec5.setText(_ql(t.get("onb_lbl_lang", "🌐 Language:")))
        self.cmb_lang.setItemText(0, _ql(t.get("set_lang_auto", "🌐 Auto (Match Anki)")))

        self.btn_skip.setLayoutDirection(target_dir)
        self.btn_skip.setText(_qb(t.get("onb_btn_skip", "Skip")))
        self.btn_finish.setLayoutDirection(target_dir)
        self.btn_finish.setText(_qb(t.get("onb_btn_save", "Save & Start")))

        self._update_live_preview()

    def _apply_preset_title(self, idx: int):
        val = self.t.get(f"onb_title_preset_{idx}_val", "")
        if val:
            self.txt_subtitle.setText(val)
            self._update_live_preview()

    def _select_avatar(self, aid: str, em: str):
        self.selected_avatar = "custom_emoji"
        self.selected_emoji = em
        self._active_av_btn_id = aid
        if hasattr(self, "txt_custom_emoji"):
            self.txt_custom_emoji.blockSignals(True)
            self.txt_custom_emoji.clear()
            self.txt_custom_emoji.blockSignals(False)
        self._update_avatar_ui()
        self._update_live_preview()

    def _on_custom_emoji_typed(self, text: str):
        em = text.strip()
        if em:
            self.selected_avatar = "custom_emoji"
            self.selected_emoji = em
            self._active_av_btn_id = None
            self._update_avatar_ui()
            self._update_live_preview()

    def _update_live_preview(self):
        if not hasattr(self, "lbl_prev_avatar"):
            return
        self.lbl_prev_avatar.setText(self.selected_emoji)
        name_val = self.txt_name.text().strip() or "Dr.xxxx"
        sub_val = self.txt_subtitle.text().strip() or self.t.get("onb_title_preset_1_val", "Future Doctor 🩺")
        self.lbl_prev_name.setText(name_val)
        self.lbl_prev_sub.setText(sub_val)

    def _update_avatar_ui(self):
        active_id = getattr(self, "_active_av_btn_id", "med_stetho")
        for aid, btn in self.av_buttons.items():
            if aid == active_id:
                btn.setStyleSheet("""
                    QPushButton {
                        background: rgba(244, 192, 107, 0.22);
                        border: 2px solid #f4c06b;
                        border-radius: 10px;
                        font-weight: 800;
                        color: #f4c06b;
                        font-size: 12px;
                        padding: 8px 10px;
                    }
                """)
            else:
                btn.setStyleSheet("""
                    QPushButton {
                        background: rgba(255, 255, 255, 0.04);
                        border: 1px solid rgba(255, 255, 255, 0.12);
                        border-radius: 10px;
                        color: #c0b0a0;
                        font-size: 12px;
                        font-weight: 600;
                        padding: 8px 10px;
                    }
                    QPushButton:hover {
                        border-color: #f4c06b;
                        color: #ffffff;
                        background: rgba(244, 192, 107, 0.1);
                    }
                """)

    def _select_goal(self, goal: int):
        self.selected_goal = goal
        self.spn_custom_goal.blockSignals(True)
        self.spn_custom_goal.setValue(goal)
        self.spn_custom_goal.blockSignals(False)
        self._update_goal_ui()

    def _on_custom_goal_changed(self, val: int):
        self.selected_goal = val
        self._update_goal_ui()

    def _update_goal_ui(self):
        for val, btn in self.goal_buttons.items():
            if val == self.selected_goal:
                btn.setStyleSheet("""
                    QPushButton {
                        background: rgba(244, 192, 107, 0.22);
                        border: 2px solid #f4c06b;
                        border-radius: 8px;
                        font-weight: 800;
                        color: #f4c06b;
                        padding: 8px;
                        font-size: 11px;
                    }
                """)
            else:
                btn.setStyleSheet("""
                    QPushButton {
                        background: rgba(255, 255, 255, 0.04);
                        border: 1px solid rgba(255, 255, 255, 0.12);
                        border-radius: 8px;
                        color: #b0a090;
                        padding: 8px;
                        font-size: 11px;
                    }
                    QPushButton:hover {
                        border-color: #f4c06b;
                        color: #ffffff;
                    }
                """)

    def _select_theme_mode(self, mode: str):
        if mode == "light":
            self.selected_theme = "surgical_blue"
        else:
            self.selected_theme = "sapphire_platinum"
        self._update_theme_ui()

    def _update_theme_ui(self):
        is_light = is_theme_light(self.selected_theme)
        if is_light:
            self.btn_mode_light.setStyleSheet("""
                QPushButton {
                    background: rgba(59, 130, 246, 0.2);
                    border: 2px solid #3b82f6;
                    border-radius: 10px;
                    font-weight: 800;
                    color: #60a5fa;
                    padding: 12px;
                    font-size: 12px;
                }
            """)
            self.btn_mode_dark.setStyleSheet("""
                QPushButton {
                    background: rgba(255, 255, 255, 0.04);
                    border: 1px solid rgba(255, 255, 255, 0.12);
                    border-radius: 10px;
                    color: #a09080;
                    padding: 12px;
                    font-size: 12px;
                }
            """)
        else:
            self.btn_mode_dark.setStyleSheet("""
                QPushButton {
                    background: rgba(59, 111, 212, 0.24);
                    border: 2px solid #6094f5;
                    border-radius: 10px;
                    font-weight: 800;
                    color: #dce6f5;
                    padding: 12px;
                    font-size: 12px;
                }
            """)
            self.btn_mode_light.setStyleSheet("""
                QPushButton {
                    background: rgba(255, 255, 255, 0.04);
                    border: 1px solid rgba(255, 255, 255, 0.12);
                    border-radius: 10px;
                    color: #a09080;
                    padding: 12px;
                    font-size: 12px;
                }
            """)

    def _on_lang_changed(self):
        self.selected_lang = self.cmb_lang.currentData() or "auto"
        self._apply_translations()

    def _apply_styling(self):
        self.setStyleSheet("""
            QDialog {
                background-color: #050b1a;
                color: #f5efe6;
            }
            QFrame#heroBox {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #0b162e, stop:1 #13254d);
                border: 1px solid rgba(220, 230, 245, 0.28);
                border-radius: 12px;
            }
            QFrame#sectionCard {
                background-color: #0b1324;
                border: 1px solid #253656;
                border-radius: 10px;
            }
            QLineEdit, QSpinBox, QComboBox {
                background-color: #131b2e;
                border: 1px solid #253656;
                color: #f5efe6;
            }
            QLineEdit:focus, QSpinBox:focus, QComboBox:focus {
                border-color: #6094f5;
            }
        """)

    def _save_and_start(self):
        invalidate_cache()
        cfg = load_config()
        t = get_t(self.selected_lang)

        name = self.txt_name.text().strip() or t.get("default_user_name", "Learner")
        sub = self.txt_subtitle.text().strip() or t.get("default_profile_subtitle", "Medical Student")

        cfg["user_name"] = name
        cfg["profile_subtitle"] = sub
        cfg["avatar_type"] = self.selected_avatar
        cfg["custom_avatar_emoji"] = self.selected_emoji
        cfg["daily_goal_cards"] = self.selected_goal
        cfg["theme"] = self.selected_theme
        cfg["language"] = self.selected_lang
        cfg["onboarding_completed"] = True

        save_config(cfg)

        try:
            from . import sync_anki_night_mode, apply_theme_quick
            sync_anki_night_mode(is_theme_light(self.selected_theme))
            apply_theme_quick(self.selected_theme, persist=True)
        except Exception:
            try:
                from aqt.theme import theme_manager, Theme
                is_light = is_theme_light(self.selected_theme)
                target = Theme.LIGHT if is_light else Theme.DARK
                if hasattr(mw, "pm") and hasattr(mw.pm, "set_theme"):
                    mw.pm.set_theme(target)
                    theme_manager.apply_style()
            except Exception:
                pass

        if mw and hasattr(mw, "deckBrowser") and mw.deckBrowser:
            mw.deckBrowser.refresh()

        self.accept()

    def _skip_and_close(self):
        invalidate_cache()
        cfg = load_config()
        cfg["onboarding_completed"] = True
        save_config(cfg)
        self.accept()


def open_onboarding_dialog():
    """Opens the first-run onboarding setup dialog."""
    dlg = AnkiBioticOnboardingDialog(mw)
    dlg.exec()
