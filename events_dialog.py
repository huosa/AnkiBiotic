"""
AnkiBiotic - Events & Categories Dialogs
Interactive Qt management for Exams, Reminders, Notes, and Categories.
Fully localized across all 11 supported languages.
"""

import html as _html
from typing import Optional, Callable, Dict, Any
from aqt.qt import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QComboBox, QDateEdit, QTextEdit, QColorDialog,
    QMessageBox, QFrame, Qt, QDate, QTableWidget, QTableWidgetItem,
    QHeaderView, QWidget, QAbstractItemView, QColor
)
from aqt import mw

from .config import (
    load_config, get_event_categories, get_calendar_events,
    add_calendar_event, update_calendar_event, delete_calendar_event,
    add_event_category, update_event_category, delete_event_category,
    invalidate_cache
)
from .i18n import get_t, resolve_lang


def _localized_cat_name(cat: Dict[str, Any], t: Dict[str, Any], lang: str) -> str:
    cid = cat.get("id", "")
    if f"cat_{cid}" in t:
        return t[f"cat_{cid}"]
    if lang == "ar":
        return cat.get("name", cid)
    return cat.get("name_en") or cat.get("name", cid)


class EventEditDialog(QDialog):
    """Dialog for creating or editing an event/reminder."""

    def __init__(
        self,
        parent=None,
        date_str: Optional[str] = None,
        event_id: Optional[str] = None,
        on_saved: Optional[Callable] = None,
        on_deleted: Optional[Callable] = None
    ):
        super().__init__(parent or mw)
        self.date_str = date_str
        self.event_id = event_id
        self.on_saved = on_saved
        self.on_deleted = on_deleted
        self.existing_event = None

        cfg = load_config()
        self.lang = resolve_lang(cfg.get("language", "auto"))
        self.t = get_t(self.lang)

        if self.event_id:
            events = get_calendar_events()
            for ev in events:
                if ev.get("id") == self.event_id:
                    self.existing_event = ev
                    self.date_str = ev.get("date", self.date_str)
                    break

        self.setWindowTitle(self.t.get("ev_dialog_title", "📅 Manage Event - AnkiBiotic"))
        self.setMinimumWidth(440)
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft if self.t.get("dir") == "rtl" else Qt.LayoutDirection.LeftToRight)
        self._init_ui()

    def _init_ui(self):
        t = self.t
        layout = QVBoxLayout(self)
        layout.setSpacing(14)
        layout.setContentsMargins(18, 18, 18, 18)

        title_text = t.get("ev_edit_head", "✏️ Edit Scheduled Event") if self.existing_event else t.get("ev_add_head", "➕ Add New Event or Reminder")
        lbl_head = QLabel(title_text)
        lbl_head.setStyleSheet("font-size: 15px; font-weight: 800; color: #e9b872;")
        layout.addWidget(lbl_head)

        lbl_sub = QLabel(t.get("ev_sub", ""))
        lbl_sub.setWordWrap(True)
        lbl_sub.setStyleSheet("font-size: 11px; color: #a0a0a0; margin-bottom: 4px;")
        layout.addWidget(lbl_sub)

        # Title Field
        lbl_title = QLabel(t.get("ev_lbl_title", "Title:"))
        lbl_title.setStyleSheet("font-weight: 700; font-size: 12px;")
        self.txt_title = QLineEdit()
        self.txt_title.setPlaceholderText(t.get("ev_ph_title", ""))
        self.txt_title.setStyleSheet("padding: 8px; border-radius: 6px; font-size: 13px;")
        if self.existing_event:
            self.txt_title.setText(self.existing_event.get("title", ""))
        layout.addWidget(lbl_title)
        layout.addWidget(self.txt_title)

        # Date Picker
        lbl_date = QLabel(t.get("ev_lbl_date", "Target Date:"))
        lbl_date.setStyleSheet("font-weight: 700; font-size: 12px;")
        self.date_picker = QDateEdit()
        self.date_picker.setCalendarPopup(True)
        self.date_picker.setDisplayFormat("yyyy-MM-dd")
        self.date_picker.setStyleSheet("padding: 6px; border-radius: 6px; font-size: 13px;")

        if self.date_str:
            try:
                parts = [int(p) for p in self.date_str.split("-")]
                self.date_picker.setDate(QDate(parts[0], parts[1], parts[2]))
            except Exception:
                self.date_picker.setDate(QDate.currentDate())
        else:
            self.date_picker.setDate(QDate.currentDate())

        layout.addWidget(lbl_date)
        layout.addWidget(self.date_picker)

        # Category Selector + Management Button
        lbl_cat = QLabel(t.get("ev_lbl_cat", "Event Category:"))
        lbl_cat.setStyleSheet("font-weight: 700; font-size: 12px;")
        cat_box = QHBoxLayout()
        cat_box.setSpacing(8)

        self.cmb_cat = QComboBox()
        self.cmb_cat.setStyleSheet("padding: 6px; border-radius: 6px; font-size: 13px;")
        self._populate_categories()

        btn_manage_cats = QPushButton(t.get("ev_btn_manage_cats", "⚙️ Manage Categories..."))
        btn_manage_cats.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_manage_cats.setStyleSheet("padding: 6px 12px; font-size: 11px;")
        btn_manage_cats.clicked.connect(self._open_category_manager)

        cat_box.addWidget(self.cmb_cat, 1)
        cat_box.addWidget(btn_manage_cats)

        layout.addWidget(lbl_cat)
        layout.addLayout(cat_box)

        # Notes Field
        lbl_notes = QLabel(t.get("ev_lbl_notes", "Notes:"))
        lbl_notes.setStyleSheet("font-weight: 700; font-size: 12px;")
        self.txt_notes = QTextEdit()
        self.txt_notes.setPlaceholderText(t.get("ev_ph_notes", ""))
        self.txt_notes.setMaximumHeight(70)
        self.txt_notes.setStyleSheet("padding: 6px; border-radius: 6px; font-size: 12px;")
        if self.existing_event:
            self.txt_notes.setText(self.existing_event.get("notes", ""))
        layout.addWidget(lbl_notes)
        layout.addWidget(self.txt_notes)

        # Live Preview Banner
        self.preview_frame = QFrame()
        self.preview_frame.setStyleSheet("""
            QFrame {
                background: rgba(255, 255, 255, 0.04);
                border: 1px dashed rgba(255, 255, 255, 0.2);
                border-radius: 8px;
                padding: 10px;
            }
        """)
        prev_layout = QHBoxLayout(self.preview_frame)
        self.lbl_preview = QLabel()
        self.lbl_preview.setStyleSheet("font-size: 12px; font-weight: 700;")
        prev_layout.addWidget(self.lbl_preview)
        layout.addWidget(self.preview_frame)

        # Wire preview updates
        self.txt_title.textChanged.connect(self._update_preview)
        self.cmb_cat.currentIndexChanged.connect(self._update_preview)
        self.date_picker.dateChanged.connect(self._update_preview)
        self._update_preview()

        # Action Buttons
        btn_box = QHBoxLayout()
        btn_box.setSpacing(10)

        if self.existing_event:
            btn_delete = QPushButton(t.get("ev_btn_delete", "🗑️ Delete"))
            btn_delete.setCursor(Qt.CursorShape.PointingHandCursor)
            btn_delete.setStyleSheet("color: #ef4444; font-weight: bold; padding: 8px 14px;")
            btn_delete.clicked.connect(self._delete_event)
            btn_box.addWidget(btn_delete)

        btn_box.addStretch()

        btn_cancel = QPushButton(t.get("btn_cancel", "Cancel"))
        btn_cancel.clicked.connect(self.reject)
        btn_box.addWidget(btn_cancel)

        btn_save = QPushButton(t.get("ev_btn_save", "💾 Save Event"))
        btn_save.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_save.setStyleSheet("background-color: #e9b872; color: #1c1410; font-weight: 800; padding: 8px 20px; border-radius: 6px;")
        btn_save.clicked.connect(self._save_event)
        btn_box.addWidget(btn_save)

        layout.addLayout(btn_box)

    def _populate_categories(self):
        self.cmb_cat.clear()
        categories = get_event_categories()
        selected_idx = 0
        current_cat_id = self.existing_event.get("category_id") if self.existing_event else "exam"

        for idx, cat in enumerate(categories):
            cid = cat.get("id")
            emoji = cat.get("emoji", "📌")
            name = _localized_cat_name(cat, self.t, self.lang)
            self.cmb_cat.addItem(f"{emoji}  {name}", cid)
            if cid == current_cat_id:
                selected_idx = idx

        self.cmb_cat.setCurrentIndex(selected_idx)

    def _update_preview(self):
        title = _html.escape(self.txt_title.text().strip() or self.t.get("ev_new_default", "New Event"))
        cat_id = self.cmb_cat.currentData()
        dt = self.date_picker.date().toString("yyyy-MM-dd")

        cats = {c["id"]: c for c in get_event_categories()}
        cat = cats.get(cat_id, {"emoji": "📌", "name": self.t.get("cat_general", "General"), "color": "#e9b872"})

        color = cat.get("color", "#e9b872")
        emoji = cat.get("emoji", "📌")
        cat_name = _html.escape(_localized_cat_name(cat, self.t, self.lang))
        prev_lbl = _html.escape(self.t.get("ev_preview_lbl", "Preview:"))

        preview_html = (
            f"<span>{prev_lbl} </span>"
            f"<span style='background-color:{color}; color:#fff; padding:2px 8px; border-radius:12px; font-weight:bold;'>"
            f"{emoji} {cat_name}</span> "
            f"<strong>{title}</strong> "
            f"<span style='color:#a0a0a0;'>({dt})</span>"
        )
        self.lbl_preview.setText(preview_html)

    def _open_category_manager(self):
        dlg = CategoryManagerDialog(self, on_changed=self._populate_categories)
        dlg.exec()

    def _save_event(self):
        title = self.txt_title.text().strip()
        if not title:
            QMessageBox.warning(self, self.t.get("ev_warn_title", "Notice"), self.t.get("ev_warn_no_title", "Please enter a title."))
            self.txt_title.setFocus()
            return

        date_str = self.date_picker.date().toString("yyyy-MM-dd")
        cat_id = self.cmb_cat.currentData()
        notes = self.txt_notes.toPlainText().strip()

        if self.existing_event:
            update_calendar_event(self.existing_event["id"], date_str, title, cat_id, notes)
        else:
            add_calendar_event(date_str, title, cat_id, notes)

        invalidate_cache()
        if self.on_saved:
            self.on_saved()

        if mw and hasattr(mw, "deckBrowser") and mw.deckBrowser:
            mw.deckBrowser.refresh()
        if mw and hasattr(mw, "overview") and mw.overview and getattr(mw, "state", "") == "overview":
            mw.overview.refresh()

        self.accept()

    def _delete_event(self):
        if not self.existing_event:
            return

        reply = QMessageBox.question(
            self,
            self.t.get("confirm_delete_title", "Confirm Deletion"),
            self.t.get("ev_confirm_del_msg", "Delete event '{title}'?").format(title=self.existing_event.get("title", "")),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            delete_calendar_event(self.existing_event["id"])
            invalidate_cache()
            if self.on_deleted:
                self.on_deleted()

            if mw and hasattr(mw, "deckBrowser") and mw.deckBrowser:
                mw.deckBrowser.refresh()
            if mw and hasattr(mw, "overview") and mw.overview and getattr(mw, "state", "") == "overview":
                mw.overview.refresh()

            self.accept()


class CategoryEditDialog(QDialog):
    """Dialog for creating or editing a category."""

    def __init__(self, parent=None, cat_data: Optional[Dict[str, Any]] = None, on_saved: Optional[Callable] = None):
        super().__init__(parent)
        self.cat_data = cat_data
        self.on_saved = on_saved
        self.selected_color = cat_data.get("color", "#3b82f6") if cat_data else "#ef4444"

        cfg = load_config()
        self.lang = resolve_lang(cfg.get("language", "auto"))
        self.t = get_t(self.lang)

        self.setWindowTitle(self.t.get("cat_dialog_edit_title", "Edit Category") if self.cat_data else self.t.get("cat_dialog_add_title", "Add New Category"))
        self.setMinimumWidth(380)
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft if self.t.get("dir") == "rtl" else Qt.LayoutDirection.LeftToRight)
        self._init_ui()

    def _init_ui(self):
        t = self.t
        layout = QVBoxLayout(self)
        layout.setSpacing(12)
        layout.setContentsMargins(16, 16, 16, 16)

        lbl_name = QLabel(t.get("cat_lbl_name", "Category Name:"))
        lbl_name.setStyleSheet("font-weight: 700;")
        self.txt_name = QLineEdit()
        self.txt_name.setPlaceholderText(t.get("cat_ph_name", ""))
        if self.cat_data:
            self.txt_name.setText(_localized_cat_name(self.cat_data, t, self.lang))
        layout.addWidget(lbl_name)
        layout.addWidget(self.txt_name)

        lbl_emoji = QLabel(t.get("cat_lbl_emoji", "Emoji:"))
        lbl_emoji.setStyleSheet("font-weight: 700;")
        self.txt_emoji = QLineEdit()
        self.txt_emoji.setMaxLength(6)
        self.txt_emoji.setFixedWidth(70)
        self.txt_emoji.setStyleSheet("font-size: 18px; text-align: center; padding: 4px;")
        self.txt_emoji.setText(self.cat_data.get("emoji", "📝") if self.cat_data else "📝")

        emoji_box = QHBoxLayout()
        emoji_box.addWidget(self.txt_emoji)
        emoji_box.addSpacing(10)

        quick_emojis = ["📝", "📑", "✍️", "💡", "⏰", "🎯", "📌", "🩺", "🔬", "💊", "📚", "🏆", "⭐", "🫀", "🧬"]
        for em in quick_emojis:
            btn_em = QPushButton(em)
            btn_em.setFixedSize(28, 28)
            btn_em.setStyleSheet("font-size: 14px; padding: 0;")
            btn_em.setCursor(Qt.CursorShape.PointingHandCursor)
            btn_em.clicked.connect(lambda _, e=em: self.txt_emoji.setText(e))
            emoji_box.addWidget(btn_em)
        emoji_box.addStretch()

        layout.addWidget(lbl_emoji)
        layout.addLayout(emoji_box)

        lbl_color = QLabel(t.get("cat_lbl_color", "Category Color:"))
        lbl_color.setStyleSheet("font-weight: 700;")
        layout.addWidget(lbl_color)

        color_box = QHBoxLayout()
        color_box.setSpacing(6)

        self.color_preview = QFrame()
        self.color_preview.setFixedSize(30, 30)
        self._update_color_preview()
        color_box.addWidget(self.color_preview)

        swatches = ["#ef4444", "#f97316", "#eab308", "#10b981", "#06b6d4", "#3b82f6", "#8b5cf6", "#ec4899", "#e9b872"]
        for sc in swatches:
            btn_sc = QPushButton()
            btn_sc.setFixedSize(26, 26)
            btn_sc.setCursor(Qt.CursorShape.PointingHandCursor)
            btn_sc.setStyleSheet(f"background-color: {sc}; border-radius: 13px; border: 1px solid rgba(255,255,255,0.3);")
            btn_sc.clicked.connect(lambda _, c=sc: self._set_color(c))
            color_box.addWidget(btn_sc)

        btn_custom_col = QPushButton(t.get("cat_btn_custom_color", "Custom..."))
        btn_custom_col.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_custom_col.clicked.connect(self._choose_custom_color)
        color_box.addWidget(btn_custom_col)
        color_box.addStretch()

        layout.addLayout(color_box)

        btn_box = QHBoxLayout()
        btn_cancel = QPushButton(t.get("btn_cancel", "Cancel"))
        btn_cancel.clicked.connect(self.reject)
        btn_box.addWidget(btn_cancel)

        btn_save = QPushButton(t.get("cat_btn_save", "💾 Save Category"))
        btn_save.setStyleSheet("background-color: #e9b872; color: #1c1410; font-weight: bold; padding: 6px 16px;")
        btn_save.clicked.connect(self._save_category)
        btn_box.addWidget(btn_save)

        layout.addSpacing(10)
        layout.addLayout(btn_box)

    def _set_color(self, hex_color: str):
        self.selected_color = hex_color
        self._update_color_preview()

    def _choose_custom_color(self):
        col = QColorDialog.getColor(QColor(self.selected_color), self, self.t.get("cat_pick_color_title", "Pick Color"))
        if col.isValid():
            self._set_color(col.name())

    def _update_color_preview(self):
        self.color_preview.setStyleSheet(
            f"background-color: {self.selected_color}; border-radius: 15px; border: 2px solid #ffffff;"
        )

    def _save_category(self):
        name = self.txt_name.text().strip()
        if not name:
            QMessageBox.warning(self, self.t.get("ev_warn_title", "Notice"), self.t.get("cat_warn_no_name", "Please enter a category name."))
            return

        emoji = self.txt_emoji.text().strip() or "📌"

        if self.cat_data:
            update_event_category(self.cat_data["id"], name, self.selected_color, emoji)
        else:
            add_event_category(name, self.selected_color, emoji)

        invalidate_cache()
        if self.on_saved:
            self.on_saved()
        self.accept()


class CategoryManagerDialog(QDialog):
    """Dialog for listing, adding, editing, and deleting categories."""

    def __init__(self, parent=None, on_changed: Optional[Callable] = None):
        super().__init__(parent)
        self.on_changed = on_changed
        cfg = load_config()
        self.lang = resolve_lang(cfg.get("language", "auto"))
        self.t = get_t(self.lang)

        self.setWindowTitle(self.t.get("cat_mgr_title", "🏷️ Manage Categories"))
        self.setMinimumSize(480, 360)
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft if self.t.get("dir") == "rtl" else Qt.LayoutDirection.LeftToRight)
        self._init_ui()

    def _init_ui(self):
        t = self.t
        layout = QVBoxLayout(self)
        layout.setSpacing(12)
        layout.setContentsMargins(16, 16, 16, 16)

        lbl_head = QLabel(t.get("cat_mgr_head", "Available Categories:"))
        lbl_head.setStyleSheet("font-size: 14px; font-weight: 800; color: #e9b872;")
        layout.addWidget(lbl_head)

        lbl_sub = QLabel(t.get("cat_mgr_sub", ""))
        lbl_sub.setStyleSheet("font-size: 11px; color: #a0a0a0;")
        layout.addWidget(lbl_sub)

        self.table = QTableWidget()
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels([
            t.get("cat_col_emoji", "Icon"),
            t.get("cat_col_name", "Name"),
            t.get("cat_col_color", "Color"),
            t.get("cat_col_actions", "Actions")
        ])
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setStyleSheet("QTableWidget { border-radius: 6px; }")
        layout.addWidget(self.table)

        self._refresh_table()

        btn_box = QHBoxLayout()
        btn_add = QPushButton(t.get("cat_btn_add", "➕ Add Category"))
        btn_add.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_add.setStyleSheet("background-color: #e9b872; color: #1c1410; font-weight: bold; padding: 6px 14px;")
        btn_add.clicked.connect(self._add_category)
        btn_box.addWidget(btn_add)

        btn_box.addStretch()

        btn_close = QPushButton(t.get("cat_btn_close", "Close"))
        btn_close.clicked.connect(self.accept)
        btn_box.addWidget(btn_close)

        layout.addLayout(btn_box)

    def _refresh_table(self):
        categories = get_event_categories()
        self.table.setRowCount(len(categories))

        for row, cat in enumerate(categories):
            cid = cat.get("id")
            emoji = cat.get("emoji", "📌")
            name = _localized_cat_name(cat, self.t, self.lang)
            color = cat.get("color", "#3b82f6")

            item_emoji = QTableWidgetItem(emoji)
            item_emoji.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.table.setItem(row, 0, item_emoji)

            item_name = QTableWidgetItem(name)
            self.table.setItem(row, 1, item_name)

            pill_widget = QWidget()
            pill_layout = QHBoxLayout(pill_widget)
            pill_layout.setContentsMargins(4, 4, 4, 4)
            color_dot = QFrame()
            color_dot.setFixedSize(18, 18)
            color_dot.setStyleSheet(f"background-color: {color}; border-radius: 9px; border: 1px solid #ffffff;")
            pill_layout.addWidget(color_dot)
            pill_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.table.setCellWidget(row, 2, pill_widget)

            actions_widget = QWidget()
            actions_layout = QHBoxLayout(actions_widget)
            actions_layout.setContentsMargins(2, 2, 2, 2)
            actions_layout.setSpacing(6)

            btn_edit = QPushButton("✏️")
            btn_edit.setFixedSize(28, 26)
            btn_edit.setToolTip(self.t.get("edit", "Edit"))
            btn_edit.clicked.connect(lambda _, c=cat: self._edit_category(c))
            actions_layout.addWidget(btn_edit)

            btn_del = QPushButton("🗑️")
            btn_del.setFixedSize(28, 26)
            btn_del.setToolTip(self.t.get("delete", "Delete"))
            btn_del.clicked.connect(lambda _, c=cat: self._delete_category(c))
            actions_layout.addWidget(btn_del)

            self.table.setCellWidget(row, 3, actions_widget)

    def _add_category(self):
        dlg = CategoryEditDialog(self, on_saved=self._on_cat_updated)
        dlg.exec()

    def _edit_category(self, cat_data: Dict[str, Any]):
        dlg = CategoryEditDialog(self, cat_data=cat_data, on_saved=self._on_cat_updated)
        dlg.exec()

    def _delete_category(self, cat_data: Dict[str, Any]):
        cid = cat_data.get("id")
        name = _localized_cat_name(cat_data, self.t, self.lang)
        reply = QMessageBox.question(
            self,
            self.t.get("cat_confirm_del_title", "Confirm Deletion"),
            self.t.get("cat_confirm_del_msg", "Delete category '{name}'?").format(name=name),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            delete_event_category(cid)
            self._on_cat_updated()

    def _on_cat_updated(self):
        self._refresh_table()
        if self.on_changed:
            self.on_changed()
        if mw and hasattr(mw, "deckBrowser") and mw.deckBrowser:
            mw.deckBrowser.refresh()
