"""Laid-back Checker v0.1.3 — lightweight, offline-first camping toolkit."""
import sys
import json
import re
import math
import shutil
from pathlib import Path
from datetime import datetime
from PySide6.QtCore import Qt, QPropertyAnimation, QEasingCurve, Property, QStandardPaths, Signal, QPoint, QPointF, QSize
from PySide6.QtGui import QPainter, QColor, QFont, QDesktopServices, QIcon, QPixmap, QImage, QPen, QPolygonF, QLinearGradient
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QFrame, QLabel, QPushButton, QToolButton,
    QVBoxLayout, QHBoxLayout, QGridLayout, QStackedWidget, QSizePolicy,
    QDialog, QLineEdit, QComboBox, QDoubleSpinBox, QTextEdit, QFormLayout,
    QCheckBox, QMessageBox, QFileDialog, QScrollArea, QSplitter, QTableWidget,
    QCalendarWidget, QAbstractSpinBox,
    QTableWidgetItem, QHeaderView, QDialogButtonBox, QInputDialog, QDateEdit, QLayout
)
from PySide6.QtCore import QUrl, QDate, QRectF

# SWP v1 is the default evaluator; CE v1 remains available for historical comparison.
import swp_v1_engine  # noqa: F401
import swp_personal_calibration

APP_NAME = "Laid-back Checker"
VERSION = "v0.1.3"

def resource_path(relative_path):
    """Return an asset path that works both from source and PyInstaller one-file builds."""
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return base / relative_path


def app_icon():
    return QIcon(str(resource_path("assets/app_icon.png")))


class VerticalArrowDoubleSpinBox(QDoubleSpinBox):
    """Numeric input with explicit vertical increment/decrement controls."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setButtonSymbols(QAbstractSpinBox.ButtonSymbols.UpDownArrows)
        self.setAccelerated(True)
        self.setKeyboardTracking(False)
        self.setMinimumHeight(36)


def clean_gear_note(value):
    """Remove obsolete instructional defaults while preserving user-written notes."""
    note = str(value or "").strip()
    legacy_defaults = {
        "기본 스펙을 적어주세요",
        "기본 스펙을 입력해 주세요",
        "기본 항목입니다. 실제 제품명·무게·계절을 입력해 주세요.",
        "기본 항목입니다. 실제 제품명과 Comfort / Limit / Extreme 온도를 입력해 주세요.",
        "기본 항목입니다. 실제 제품명과 R-value를 입력해 주세요.",
        "기본 항목입니다. 실제 제품명과 용량을 입력해 주세요.",
    }
    if note in legacy_defaults or note.startswith("기본 항목입니다."):
        return ""
    return note


def normalize_result_text(value):
    """Render escaped newline sequences as actual line breaks in result labels."""
    return str(value or "").replace("\\r\\n", "\n").replace("\\n", "\n").replace("\\r", "\n")


class MountainBackground(QWidget):
    """Lightweight vector mountain backdrop for the home screen."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        gradient = QLinearGradient(0, 0, 0, self.height())
        gradient.setColorAt(0, QColor("#202520"))
        gradient.setColorAt(1, QColor("#111411"))
        painter.fillRect(self.rect(), gradient)
        w, h = self.width(), self.height()
        back = QPolygonF([
            QPointF(w * .34, h * .55), QPointF(w * .48, h * .27),
            QPointF(w * .58, h * .46), QPointF(w * .70, h * .18),
            QPointF(w * .91, h * .55), QPointF(w, h * .68),
            QPointF(w, h), QPointF(0, h), QPointF(0, h * .73)
        ])
        painter.setBrush(QColor("#293329"))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawPolygon(back)
        front = QPolygonF([
            QPointF(0, h * .78), QPointF(w * .22, h * .53),
            QPointF(w * .37, h * .69), QPointF(w * .55, h * .48),
            QPointF(w * .74, h * .72), QPointF(w, h * .56),
            QPointF(w, h), QPointF(0, h)
        ])
        painter.setBrush(QColor("#1d261e"))
        painter.drawPolygon(front)
        painter.end()


class WholeFieldDateEdit(QDateEdit):
    """Date field that opens its calendar when any part of the field is clicked."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setCalendarPopup(False)
        self.setButtonSymbols(QAbstractSpinBox.ButtonSymbols.NoButtons)
        self.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        self._calendar_popup = None
        self.lineEdit().setReadOnly(True)
        self.lineEdit().installEventFilter(self)

    def eventFilter(self, obj, event):
        if obj is self.lineEdit() and event.type() == event.Type.MouseButtonPress:
            self.open_calendar()
            return True
        return super().eventFilter(obj, event)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.open_calendar()
            event.accept()
            return
        super().mousePressEvent(event)

    def open_calendar(self):
        if self._calendar_popup is not None:
            if self._calendar_popup.isVisible():
                self._calendar_popup.close()
                return
            self._calendar_popup.deleteLater()
            self._calendar_popup = None

        popup = QDialog(self, Qt.WindowType.Popup | Qt.WindowType.FramelessWindowHint)
        popup.setObjectName("dateCalendarPopup")
        popup.setStyleSheet("""
            QDialog#dateCalendarPopup { background:#1e251f; border:1px solid #465044; border-radius:10px; }
            QCalendarWidget QWidget { background:#1e251f; color:#e8e9e1; }
            QCalendarWidget QToolButton {
                color:#e8e9e1; background:#283229; border:0;
                min-width:30px; min-height:26px; padding:3px 5px;
            }
            QCalendarWidget QAbstractItemView {
                background:#171b17; color:#e8e9e1; font-size:12px;
                selection-background-color:#71845a; selection-color:#ffffff;
            }
            QCalendarWidget QAbstractItemView::item { padding:2px; }
        """)
        layout = QVBoxLayout(popup)
        layout.setContentsMargins(6, 6, 6, 6)
        calendar = QCalendarWidget(popup)
        # Keep two-digit dates from being elided in the compact calendar popup.
        calendar.setMinimumSize(336, 270)
        calendar.setGridVisible(False)
        calendar.setNavigationBarVisible(True)
        calendar.setMinimumDate(self.minimumDate())
        calendar.setMaximumDate(self.maximumDate())
        calendar.setSelectedDate(self.date())
        calendar.clicked.connect(self._select_date)
        layout.addWidget(calendar)
        self._calendar_popup = popup
        popup.adjustSize()
        popup.move(self.mapToGlobal(QPoint(0, self.height() + 3)))
        popup.show()

    def _select_date(self, selected_date):
        self.setDate(selected_date)
        if self._calendar_popup is not None:
            self._calendar_popup.close()


# Navigation is grouped by use. Home is intentionally accessed only by the logo.
NAV_GROUPS = [
    [
        ("nav_weather.png", "날씨 교차분석", 1),
        ("nav_gear.png", "장비 관리", 2),
        ("nav_cold.png", "혹한기 시뮬레이터", 3),
    ],
    [
        ("nav_condensation.png", "결로 계산기", 4),
        ("nav_map.png", "야영 제한 지도", 5),
        ("nav_guide.png", "캠핑 가이드", 6),
    ],
]
SETTINGS_NAV = ("nav_settings.png", "설정", 7)


class NavButton(QPushButton):
    """Consistent icon/text navigation button with a stable icon column."""
    def __init__(self, icon_file, label, index, callback, compact=False):
        super().__init__()
        self.label_text = label
        self.icon_file = icon_file
        self.index = index
        self.expanded = False
        self.compact = compact
        self.setIcon(QIcon(str(resource_path(f"assets/{icon_file}"))))
        self.setIconSize(QSize(22 if not compact else 19, 22 if not compact else 19))
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedHeight(44 if compact else 54)
        self.setObjectName("navButton")
        self.setProperty("expanded", False)
        self.setProperty("compact", compact)
        self.setToolTip(label)
        self.clicked.connect(lambda: callback(index))

    def set_expanded(self, expanded):
        self.expanded = expanded
        self.setText(self.label_text if expanded else "")
        self.setProperty("expanded", expanded)
        self.setToolTip("" if expanded else self.label_text)
        self.style().unpolish(self)
        self.style().polish(self)



class GearDialog(QDialog):
    """Compact, progressive-disclosure editor for gear metadata."""
    PACK_KEYS = ("pack_shape", "pack_length_cm", "pack_width_cm", "pack_height_cm")
    DETAIL_DEFS = {
        "텐트": [("season", "사용 계절", ["3계절", "4계절"])],
        "매트": [("r_value", "R-value (US/ASTM 표기)", None)],
        "침낭": [
            ("comfort_c", "Comfort 온도", None),
            ("limit_c", "Limit 온도", None),
            ("extreme_c", "Extreme 온도", None),
        ],
        "배낭": [("capacity_l", "용량", None)],
        "기타": [],
    }

    def __init__(self, item=None, parent=None):
        super().__init__(parent)
        self.setWindowTitle("장비 정보")
        self.setMinimumSize(500, 540)
        self.resize(600, 680)
        self.item = dict(item or {})
        self.field_values = dict(self.item)
        self.detail_fields = {}
        self.pack_fields = {}

        outer = QVBoxLayout(self)
        outer.setContentsMargins(22, 20, 22, 18)
        outer.setSpacing(12)

        heading = QLabel("장비 정보")
        heading.setObjectName("dialogTitle")
        subtitle = QLabel("필요한 정보만 입력하고, 상세 항목은 필요할 때 펼쳐보세요.")
        subtitle.setObjectName("mutedLabel")
        subtitle.setWordWrap(True)
        outer.addWidget(heading)
        outer.addWidget(subtitle)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        scroll.setMinimumHeight(300)
        content = QWidget()
        content.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Minimum)
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(2, 2, 8, 8)
        content_layout.setSpacing(12)
        content_layout.setSizeConstraint(QLayout.SizeConstraint.SetMinimumSize)
        scroll.setWidget(content)
        self.scroll_area = scroll
        self.scroll_content = content
        self.content_layout = content_layout
        outer.addWidget(scroll, 1)

        basic = QFrame()
        basic.setObjectName("dialogSection")
        basic_layout = QVBoxLayout(basic)
        basic_layout.setContentsMargins(14, 14, 14, 14)
        basic_layout.setSpacing(9)

        basic_title = QLabel("기본 정보")
        basic_title.setObjectName("panelTitle")
        basic_layout.addWidget(basic_title)

        self.name = QLineEdit(self.item.get("name", ""))
        self.name.setPlaceholderText("예: Naturehike Cloud Up 2")
        self.category = QComboBox()
        self.category.addItems(["텐트", "매트", "침낭", "배낭", "기타"])
        if self.item.get("category"):
            idx = self.category.findText(self.item["category"])
            if idx >= 0:
                self.category.setCurrentIndex(idx)

        self.weight = VerticalArrowDoubleSpinBox()
        self.weight.setRange(0, 50000)
        self.weight.setDecimals(0)
        self.weight.setSuffix(" g")
        self.weight.setValue(float(self.item.get("weight_g", 0) or 0))

        self.spec = QLineEdit(self.item.get("spec", ""))
        self.spec.setPlaceholderText("브랜드, 소재, 모델명 등 (선택)")

        self.note = QTextEdit(clean_gear_note(self.item.get("note", "")))
        self.note.setPlaceholderText("")
        self.note.setFixedHeight(72)

        self._add_labeled_field(basic_layout, "장비 이름", self.name)
        grid = QGridLayout()
        grid.setHorizontalSpacing(10)
        grid.setVerticalSpacing(8)
        self._add_grid_field(grid, 0, 0, "카테고리", self.category)
        self._add_grid_field(grid, 0, 1, "무게", self.weight)
        basic_layout.addLayout(grid)
        self._add_labeled_field(basic_layout, "추가 스펙", self.spec)
        self._add_labeled_field(basic_layout, "메모", self.note)
        content_layout.addWidget(basic)

        self.detail_toggle = QToolButton()
        self.detail_toggle.setObjectName("sectionToggle")
        self.detail_toggle.setText("상세 사양")
        self.detail_toggle.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.detail_toggle.setArrowType(Qt.ArrowType.DownArrow)
        self.detail_toggle.setCheckable(True)
        # Show useful category-specific specs (capacity, R-value, bag ratings) by default.
        self.detail_toggle.setChecked(True)
        self.detail_toggle.setArrowType(Qt.ArrowType.DownArrow)
        self.detail_body = QFrame()
        self.detail_body.setObjectName("dialogSection")
        self.detail_body_layout = QVBoxLayout(self.detail_body)
        self.detail_body_layout.setContentsMargins(14, 12, 14, 14)
        self.detail_body_layout.setSpacing(9)
        content_layout.addWidget(self.detail_toggle)
        content_layout.addWidget(self.detail_body)
        self.detail_body.setVisible(True)
        self.detail_toggle.toggled.connect(self._toggle_detail)

        self.pack_toggle = QToolButton()
        self.pack_toggle.setObjectName("sectionToggle")
        self.pack_toggle.setText("패킹 크기 및 예상 부피")
        self.pack_toggle.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.pack_toggle.setArrowType(Qt.ArrowType.DownArrow)
        self.pack_toggle.setCheckable(True)
        pack_values_present = any(
            float(self.item.get(key) or 0) > 0
            for key in ("pack_length_cm", "pack_width_cm", "pack_height_cm")
        )
        self.pack_toggle.setChecked(pack_values_present)
        self.pack_toggle.setArrowType(
            Qt.ArrowType.DownArrow if pack_values_present else Qt.ArrowType.RightArrow
        )
        self.pack_body = QFrame()
        self.pack_body.setObjectName("dialogSection")
        pack_layout = QVBoxLayout(self.pack_body)
        pack_layout.setContentsMargins(14, 12, 14, 14)
        pack_layout.setSpacing(9)

        self.pack_shape = QComboBox()
        self.pack_shape.addItems(["원통형", "직육면체"])
        saved_shape = self.item.get("pack_shape", "원통형")
        if saved_shape in ("원통형", "직육면체"):
            self.pack_shape.setCurrentText(saved_shape)
        self._add_labeled_field(pack_layout, "패킹 형태", self.pack_shape)

        self.pack_grid = QGridLayout()
        self.pack_grid.setHorizontalSpacing(10)
        self.pack_grid.setVerticalSpacing(8)
        pack_layout.addLayout(self.pack_grid)
        self.pack_widgets = {}
        for key, label in (
            ("pack_length_cm", "길이"),
            ("pack_width_cm", "지름 / 폭"),
            ("pack_height_cm", "높이 / 두께"),
        ):
            spin = VerticalArrowDoubleSpinBox()
            spin.setRange(0, 300)
            spin.setDecimals(1)
            spin.setSuffix(" cm")
            spin.setSpecialValueText("미입력")
            spin.setValue(float(self.item.get(key, 0) or 0))
            lab = QLabel(label)
            lab.setObjectName("fieldLabel")
            self.pack_widgets[key] = (lab, spin)
            spin.valueChanged.connect(self.update_volume_preview)

        self.volume_preview = QLabel("치수를 입력하면 예상 부피가 표시됩니다.")
        self.volume_preview.setObjectName("volumePreview")
        self.volume_preview.setWordWrap(True)
        pack_layout.addWidget(self.volume_preview)
        content_layout.addWidget(self.pack_toggle)
        content_layout.addWidget(self.pack_body)
        self.pack_body.setVisible(pack_values_present)
        self.pack_toggle.toggled.connect(self._toggle_pack)
        self.pack_shape.currentTextChanged.connect(self.update_pack_dimensions)
        self.update_pack_dimensions()
        self.update_volume_preview()

        self.category.currentTextChanged.connect(self.rebuild_fields)
        self.rebuild_fields(self.category.currentText())

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.button(QDialogButtonBox.StandardButton.Save).setText("저장")
        buttons.button(QDialogButtonBox.StandardButton.Save).setObjectName("primaryButton")
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("취소")
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        outer.addWidget(buttons)

    @staticmethod
    def _add_labeled_field(layout, label_text, widget):
        label = QLabel(label_text)
        label.setObjectName("fieldLabel")
        layout.addWidget(label)
        layout.addWidget(widget)

    @classmethod
    def _add_grid_field(cls, grid, row, column, label_text, widget):
        label = QLabel(label_text)
        label.setObjectName("fieldLabel")
        grid.addWidget(label, row * 2, column)
        grid.addWidget(widget, row * 2 + 1, column)

    def _refresh_scroll_extent(self):
        # Recalculate the scrollable content after disclosure sections expand/collapse.
        self.content_layout.activate()
        self.scroll_content.adjustSize()
        self.scroll_content.updateGeometry()
        self.scroll_area.widget().updateGeometry()
        self.scroll_area.verticalScrollBar().setValue(
            min(self.scroll_area.verticalScrollBar().value(),
                self.scroll_area.verticalScrollBar().maximum())
        )

    def _toggle_detail(self, checked):
        self.detail_body.setVisible(checked)
        self.detail_toggle.setArrowType(Qt.ArrowType.DownArrow if checked else Qt.ArrowType.RightArrow)
        self._refresh_scroll_extent()

    def _toggle_pack(self, checked):
        self.pack_body.setVisible(checked)
        self.pack_toggle.setArrowType(Qt.ArrowType.DownArrow if checked else Qt.ArrowType.RightArrow)
        self._refresh_scroll_extent()

    def rebuild_fields(self, category):
        for key, widget in self.detail_fields.items():
            self.field_values[key] = (
                widget.currentText() if isinstance(widget, QComboBox) else widget.value()
            )
        while self.detail_body_layout.count():
            child = self.detail_body_layout.takeAt(0)
            widget = child.widget()
            if widget:
                widget.deleteLater()
        self.detail_fields = {}
        defs = self.DETAIL_DEFS.get(category, [])
        if not defs:
            empty = QLabel("이 카테고리에는 별도 사양 항목이 없습니다.")
            empty.setObjectName("mutedLabel")
            self.detail_body_layout.addWidget(empty)
        else:
            grid = QGridLayout()
            grid.setHorizontalSpacing(10)
            grid.setVerticalSpacing(8)
            for index, (key, label_text, options) in enumerate(defs):
                if options:
                    widget = QComboBox()
                    widget.addItems(options)
                    value = self.field_values.get(key)
                    if value:
                        idx = widget.findText(str(value))
                        if idx >= 0:
                            widget.setCurrentIndex(idx)
                else:
                    widget = VerticalArrowDoubleSpinBox()
                    # Reserve the minimum value as an explicit "not entered" sentinel.
                    # R=0 remains a valid numeric entry above the -0.1 sentinel.
                    minimum = -80.0 if key.endswith("_c") else (-0.1 if key == "r_value" else 0.0)
                    widget.setRange(minimum, 100.0)
                    widget.setDecimals(1)
                    widget.setSpecialValueText("미입력")
                    if key == "r_value":
                        widget.setToolTip(
                            "제조사 제품의 US/ASTM식 R-value 숫자를 입력하세요. "
                            "SWP v1 기준선: R4.0 미만=동계 기준선 미달, R4.0~5.4=동계 기본선, R5.5 이상=혹한기 권장선. "
                            "RSI(m²·K/W) 값은 그대로 입력하지 마세요."
                        )
                    saved_value = self.field_values.get(key)
                    if saved_value is not None:
                        widget.setValue(float(saved_value))
                    else:
                        widget.setValue(minimum)
                self.detail_fields[key] = widget
                self._add_grid_field(grid, index // 2, index % 2, label_text, widget)
            self.detail_body_layout.addLayout(grid)
        self.detail_toggle.setVisible(bool(defs))
        self.detail_body.setVisible(bool(defs) and self.detail_toggle.isChecked())
        self.updateGeometry()
        self._refresh_scroll_extent()

    def update_pack_dimensions(self, *_):
        shape = self.pack_shape.currentText()
        if shape == "원통형":
            positions = {
                "pack_length_cm": (0, 0),
                "pack_width_cm": (0, 1),
            }
            self.pack_widgets["pack_width_cm"][0].setText("지름")
            self.pack_widgets["pack_height_cm"][0].setVisible(False)
            self.pack_widgets["pack_height_cm"][1].setVisible(False)
        else:
            positions = {
                "pack_length_cm": (0, 0),
                "pack_width_cm": (0, 1),
                "pack_height_cm": (1, 0),
            }
            self.pack_widgets["pack_width_cm"][0].setText("폭")
            self.pack_widgets["pack_height_cm"][0].setVisible(True)
            self.pack_widgets["pack_height_cm"][1].setVisible(True)
        for key, (label, widget) in self.pack_widgets.items():
            self.pack_grid.removeWidget(label)
            self.pack_grid.removeWidget(widget)
            if key in positions:
                row, col = positions[key]
                self.pack_grid.addWidget(label, row * 2, col)
                self.pack_grid.addWidget(widget, row * 2 + 1, col)
                label.setVisible(True)
                widget.setVisible(True)
            else:
                label.setVisible(False)
                widget.setVisible(False)
        self.update_volume_preview()
        if hasattr(self, "scroll_content"):
            self._refresh_scroll_extent()

    def update_volume_preview(self, *_):
        length = self.pack_widgets["pack_length_cm"][1].value()
        width = self.pack_widgets["pack_width_cm"][1].value()
        height = self.pack_widgets["pack_height_cm"][1].value()
        if self.pack_shape.currentText() == "원통형" and length > 0 and width > 0:
            volume_l = math.pi * (width / 2.0) ** 2 * length / 1000.0
            self.volume_preview.setText(f"예상 부피  ·  약 {volume_l:.2f} L")
        elif self.pack_shape.currentText() == "직육면체" and length > 0 and width > 0 and height > 0:
            volume_l = length * width * height / 1000.0
            self.volume_preview.setText(f"예상 부피  ·  약 {volume_l:.2f} L")
        else:
            self.volume_preview.setText("치수를 입력하면 예상 부피가 표시됩니다.")

    def result(self):
        data = {
            "name": self.name.text().strip(),
            "category": self.category.currentText(),
            "weight_g": self.weight.value(),
            "spec": self.spec.text().strip(),
            "note": self.note.toPlainText().strip(),
        }
        for key, widget in self.detail_fields.items():
            if isinstance(widget, QComboBox):
                data[key] = widget.currentText()
            else:
                value = widget.value()
                # Do not serialize the display-only minimum sentinel as a real
                # temperature (e.g. -80 C) or pad R-value.
                if widget.specialValueText() and abs(value - widget.minimum()) < 1e-9:
                    data[key] = None
                else:
                    data[key] = value
        data["pack_shape"] = self.pack_shape.currentText()
        for key, (_, widget) in self.pack_widgets.items():
            data[key] = widget.value()
        return data


class GearManager(QWidget):
    """Local-only gear list with packing checks and selected-weight total."""
    def __init__(self, save_path, parent=None):
        super().__init__(parent)
        self.save_path = Path(save_path)
        self.items = []
        self.selected_index = None
        self.row_widgets = []
        self.load_data()

        outer = QVBoxLayout(self)
        outer.setContentsMargins(26, 28, 28, 24)
        outer.setSpacing(18)

        header = QHBoxLayout()
        titles = QVBoxLayout()
        eyebrow = QLabel("LAID-BACK CHECKER  /  MODULE")
        eyebrow.setObjectName("eyebrow")
        title = QLabel("GEAR MANAGER")
        title.setObjectName("moduleTitle")
        subtitle = QLabel("장비를 등록하고 이번 캠핑에 가져갈 장비를 체크하세요.")
        subtitle.setObjectName("moduleDesc")
        titles.addWidget(eyebrow); titles.addWidget(title); titles.addWidget(subtitle)
        header.addLayout(titles); header.addStretch(1)
        self.save_set_btn = QPushButton("세트 저장")
        self.load_set_btn = QPushButton("세트 불러오기")
        self.delete_set_btn = QPushButton("세트 삭제")
        self.delete_set_btn.setObjectName("dangerButton")
        self.save_set_btn.clicked.connect(self.save_gear_set)
        self.load_set_btn.clicked.connect(self.load_gear_set)
        self.delete_set_btn.clicked.connect(self.delete_gear_set)
        add_btn = QPushButton("+ 장비 추가")
        add_btn.setObjectName("primaryButton")
        add_btn.clicked.connect(self.add_item)
        header.addWidget(self.save_set_btn, alignment=Qt.AlignmentFlag.AlignBottom)
        header.addWidget(self.load_set_btn, alignment=Qt.AlignmentFlag.AlignBottom)
        header.addWidget(self.delete_set_btn, alignment=Qt.AlignmentFlag.AlignBottom)
        header.addWidget(add_btn, alignment=Qt.AlignmentFlag.AlignBottom)
        outer.addLayout(header)

        split = QSplitter(Qt.Orientation.Horizontal)
        split.setChildrenCollapsible(False)

        left = QFrame()
        left.setObjectName("gearPanel")
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(16, 16, 16, 14)
        left_layout.setSpacing(10)
        list_head = QHBoxLayout()
        list_label = QLabel("내 장비")
        list_label.setObjectName("panelTitle")
        self.count_label = QLabel("")
        self.count_label.setObjectName("mutedLabel")
        list_head.addWidget(list_label); list_head.addStretch(1); list_head.addWidget(self.count_label)
        left_layout.addLayout(list_head)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.list_host = QWidget()
        self.list_layout = QVBoxLayout(self.list_host)
        self.list_layout.setContentsMargins(0, 0, 0, 0)
        self.list_layout.setSpacing(6)
        self.scroll.setWidget(self.list_host)
        left_layout.addWidget(self.scroll, 1)

        total_box = QFrame()
        total_box.setObjectName("totalBox")
        total_layout = QHBoxLayout(total_box)
        total_layout.setContentsMargins(12, 10, 12, 10)
        total_name = QLabel("이번 캠핑 총 무게")
        total_name.setObjectName("mutedLabel")
        self.total_value = QLabel("0 g")
        self.total_value.setObjectName("totalValue")
        total_layout.addWidget(total_name); total_layout.addStretch(1); total_layout.addWidget(self.total_value)
        left_layout.addWidget(total_box)

        right = QFrame()
        right.setObjectName("gearPanel")
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(20, 18, 20, 18)
        right_layout.setSpacing(12)
        detail_title = QLabel("장비 상세 정보")
        detail_title.setObjectName("panelTitle")
        right_layout.addWidget(detail_title)
        self.detail_name = QLabel("장비를 선택하세요")
        self.detail_name.setObjectName("detailTitle")
        self.detail_category = QLabel("왼쪽 목록에서 장비를 누르면 상세 정보가 표시됩니다.")
        self.detail_category.setObjectName("mutedLabel")
        self.detail_weight = QLabel("")
        self.detail_weight.setObjectName("detailValue")
        self.detail_spec = QLabel("")
        self.detail_spec.setWordWrap(True)
        self.detail_note = QLabel("")
        self.detail_note.setWordWrap(True)
        self.detail_note.setObjectName("mutedLabel")
        right_layout.addWidget(self.detail_name)
        right_layout.addWidget(self.detail_category)
        right_layout.addWidget(self.detail_weight)
        right_layout.addWidget(self.detail_spec)
        right_layout.addWidget(self.detail_note)
        right_layout.addStretch(1)
        actions = QHBoxLayout()
        self.edit_btn = QPushButton("수정")
        self.delete_btn = QPushButton("삭제")
        self.edit_btn.clicked.connect(self.edit_item)
        self.delete_btn.clicked.connect(self.delete_item)
        self.edit_btn.setEnabled(False); self.delete_btn.setEnabled(False)
        actions.addStretch(1); actions.addWidget(self.edit_btn); actions.addWidget(self.delete_btn)
        right_layout.addLayout(actions)

        split.addWidget(left); split.addWidget(right)
        split.setSizes([590, 430])
        outer.addWidget(split, 1)
        self.refresh_list()

    def load_data(self):
        try:
            if not self.save_path.exists():
                self.items = self.default_gear_items()
                self.save_data()
                return
            if self.save_path.exists():
                data = json.loads(self.save_path.read_text(encoding="utf-8"))
                if isinstance(data, dict) and isinstance(data.get("gear_items", []), list):
                    self.items = [item for item in data.get("gear_items", [])
                                  if isinstance(item, dict)]
                    notes_cleaned = False
                    for gear_item in self.items:
                        cleaned_note = clean_gear_note(gear_item.get("note", ""))
                        if cleaned_note != gear_item.get("note", ""):
                            gear_item["note"] = cleaned_note
                            notes_cleaned = True
                    if notes_cleaned:
                        self.save_data()
                    if not self.items and not data.get("gear_items"):
                        self.items = self.default_gear_items()
                        data["gear_items"] = self.items
                        self.save_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
                else:
                    self.items = self.default_gear_items()
        except Exception:
            self.items = self.default_gear_items()

    @staticmethod
    def default_gear_items():
        return [
            {"name":"텐트 (스펙 입력)","category":"텐트","weight_g":0,"spec":"","note":"","packed":False,"season":"3계절"},
            {"name":"침낭 (스펙 입력)","category":"침낭","weight_g":0,"spec":"","note":"","packed":False},
            {"name":"매트 (스펙 입력)","category":"매트","weight_g":0,"spec":"","note":"","packed":False},
            {"name":"배낭 (스펙 입력)","category":"배낭","weight_g":0,"spec":"","note":"","packed":False},
        ]

    def save_data(self):
        self.save_path.parent.mkdir(parents=True, exist_ok=True)
        data = {}
        if self.save_path.exists():
            try:
                data = json.loads(self.save_path.read_text(encoding="utf-8"))
            except Exception:
                data = {}
        if not isinstance(data, dict):
            data = {}
        data["gear_items"] = self.items
        temp_path = self.save_path.with_suffix(self.save_path.suffix + ".tmp")
        temp_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        temp_path.replace(self.save_path)

    def refresh_list(self):
        self.row_widgets = []
        while self.list_layout.count():
            child = self.list_layout.takeAt(0)
            widget = child.widget()
            if widget:
                widget.deleteLater()
        checked_total = 0.0
        for i, item in enumerate(self.items):
            row = QFrame()
            row.setObjectName("gearRow")
            row.setProperty("selected", i == self.selected_index)
            row_layout = QHBoxLayout(row)
            row_layout.setContentsMargins(8, 5, 8, 5)
            check = QCheckBox()
            check.setFixedSize(24, 24)
            check.setStyleSheet("QCheckBox { spacing: 0; padding: 0; margin: 0; }")
            check.setChecked(bool(item.get("packed", False)))
            check.stateChanged.connect(lambda state, idx=i: self.toggle_packed(idx, state))
            row_layout.addWidget(
                check, 0, Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft
            )
            name_btn = QPushButton(item.get("name", "이름 없는 장비"))
            name_btn.setObjectName("gearNameButton")
            name_btn.setToolTip("상세 정보 보기")
            name_btn.clicked.connect(lambda checked=False, idx=i: self.select_item(idx))
            row_layout.addWidget(name_btn, 1)
            category_tag = QLabel(item.get("category", "기타"))
            category_tag.setObjectName("categoryTag")
            row_layout.addWidget(category_tag)
            try:
                weight_g = max(0.0, float(item.get("weight_g", 0) or 0))
            except (TypeError, ValueError):
                weight_g = 0.0
            weight = QLabel(f'{weight_g:g} g')
            weight.setObjectName("mutedLabel")
            row_layout.addWidget(weight)
            self.list_layout.addWidget(row)
            self.row_widgets.append(row)
            if item.get("packed"):
                checked_total += weight_g
        self.list_layout.addStretch(1)
        self.count_label.setText(f"{len(self.items)}개 등록")
        self.total_value.setText(f"{checked_total:,.0f} g  /  {checked_total/1000:.2f} kg")
        if self.selected_index is not None and self.selected_index < len(self.items):
            self.show_detail(self.selected_index)

    def toggle_packed(self, index, state):
        self.items[index]["packed"] = state == Qt.CheckState.Checked.value
        self.save_data()
        checked_total = 0.0
        for item in self.items:
            if item.get("packed"):
                try:
                    checked_total += max(0.0, float(item.get("weight_g", 0) or 0))
                except (TypeError, ValueError):
                    continue
        self.total_value.setText(f"{checked_total:,.0f} g  /  {checked_total / 1000:.2f} kg")

    def gear_sets_dir(self):
        folder = self.save_path.parent / "gear_sets"
        folder.mkdir(parents=True, exist_ok=True)
        return folder

    def save_gear_set(self):
        name, ok = QInputDialog.getText(self, "장비 세트 저장", "저장할 이름을 입력하세요:")
        if not ok:
            return
        name = name.strip()
        if not name:
            QMessageBox.information(self, "이름 필요", "장비 세트 이름을 입력해 주세요.")
            return
        safe_name = re.sub(r'[\\\\/:*?"<>|]', "_", name).strip(" .")
        if not safe_name:
            QMessageBox.information(self, "이름 확인", "파일 이름으로 사용할 수 없는 이름입니다.")
            return
        target = self.gear_sets_dir() / f"{safe_name}.json"
        if target.exists():
            answer = QMessageBox.question(self, "덮어쓰기 확인",
                f'"{name}" 세트가 이미 있습니다. 덮어쓸까요?',
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No)
            if answer != QMessageBox.StandardButton.Yes:
                return
        try:
            payload = {"name": name, "saved_at": datetime.now().isoformat(timespec="seconds"),
                       "gear_items": self.items}
            target.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
            QMessageBox.information(self, "저장 완료", f'"{name}" 장비 세트를 저장했습니다.')
        except Exception as e:
            QMessageBox.critical(self, "저장 실패", str(e))

    def delete_gear_set(self):
        folder = self.gear_sets_dir()
        files = sorted(folder.glob("*.json"), key=lambda x: x.stat().st_mtime, reverse=True)
        if not files:
            QMessageBox.information(self, "삭제할 세트 없음", "저장된 장비 세트가 없습니다.")
            return

        names = []
        mapping = {}
        for file in files:
            try:
                payload = json.loads(file.read_text(encoding="utf-8"))
                name = str(payload.get("name") or file.stem)
            except Exception:
                name = file.stem
            display = name
            suffix = 2
            while display in mapping:
                display = f"{name} ({suffix})"
                suffix += 1
            names.append(display)
            mapping[display] = file

        selected, ok = QInputDialog.getItem(
            self, "장비 세트 삭제", "삭제할 세트를 선택하세요:", names, 0, False
        )
        if not ok or not selected:
            return

        answer = QMessageBox.question(
            self, "세트 삭제 확인",
            f'"{selected}" 세트를 삭제할까요?\\n현재 장비 목록은 변경되지 않습니다.',
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        try:
            mapping[selected].unlink()
            QMessageBox.information(self, "삭제 완료", f'"{selected}" 세트를 삭제했습니다.')
        except Exception as e:
            QMessageBox.critical(self, "삭제 실패", str(e))

    def load_gear_set(self):
        folder = self.gear_sets_dir()
        files = sorted(folder.glob("*.json"), key=lambda x: x.stat().st_mtime, reverse=True)
        if not files:
            QMessageBox.information(self, "저장된 세트 없음", "먼저 장비 관리에서 세트를 저장해 주세요.")
            return
        names = []
        mapping = {}
        for file in files:
            try:
                payload = json.loads(file.read_text(encoding="utf-8"))
                name = str(payload.get("name") or file.stem)
            except Exception:
                name = file.stem
            display = name
            suffix = 2
            while display in mapping:
                display = f"{name} ({suffix})"
                suffix += 1
            names.append(display)
            mapping[display] = file
        selected, ok = QInputDialog.getItem(self, "장비 세트 불러오기",
                                             "적용할 세트를 선택하세요:", names, 0, False)
        if not ok or not selected:
            return
        try:
            payload = json.loads(mapping[selected].read_text(encoding="utf-8"))
            items = payload.get("gear_items")
            if not isinstance(items, list) or not all(isinstance(x, dict) for x in items):
                raise ValueError("장비 세트 파일 형식이 올바르지 않습니다.")
            answer = QMessageBox.question(self, "현재 장비 목록 교체",
                "선택한 세트로 현재 장비 목록을 교체할까요?\\n현재 목록은 자동 저장되어 덮어써집니다.",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No)
            if answer != QMessageBox.StandardButton.Yes:
                return
            self.items = items
            self.selected_index = 0 if self.items else None
            self.save_data()
            self.refresh_list()
            if self.selected_index is None:
                self.detail_name.setText("장비를 선택하세요")
                self.detail_category.setText("왼쪽 목록에서 장비를 누르면 상세 정보가 표시됩니다.")
                self.detail_weight.setText(""); self.detail_spec.setText(""); self.detail_note.setText("")
                self.edit_btn.setEnabled(False); self.delete_btn.setEnabled(False)
            QMessageBox.information(self, "불러오기 완료",
                                    f'"{selected}" 장비 세트를 적용했습니다.')
        except Exception as e:
            QMessageBox.critical(self, "불러오기 실패", str(e))

    def add_item(self):
        dialog = GearDialog(parent=self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            item = dialog.result()
            if not item["name"]:
                QMessageBox.information(self, "이름 필요", "장비 이름을 입력해 주세요.")
                return
            self.items.append(item)
            self.selected_index = len(self.items) - 1
            self.save_data()
            self.refresh_list()

    def select_item(self, index):
        self.selected_index = index
        for row_index, row in enumerate(self.row_widgets):
            row.setProperty("selected", row_index == index)
            row.style().unpolish(row)
            row.style().polish(row)
        self.show_detail(index)

    def show_detail(self, index):
        item = self.items[index]
        self.detail_name.setText(item.get("name", "이름 없는 장비"))
        self.detail_category.setText(item.get("category", "기타"))
        try:
            detail_weight = max(0.0, float(item.get("weight_g", 0) or 0))
        except (TypeError, ValueError):
            detail_weight = 0.0
        self.detail_weight.setText(f'{detail_weight:g} g')
        structured = []
        for key, label, suffix in (
            ("season", "계절", ""), ("r_value", "R-value", ""),
            ("comfort_c", "Comfort", " °C"), ("limit_c", "Limit", " °C"),
            ("extreme_c", "Extreme", " °C"), ("capacity_l", "용량", " L"),
            ("pack_length_cm", "패킹 길이", " cm"),
            ("pack_width_cm", "패킹 지름/폭", " cm"),
            ("pack_height_cm", "패킹 높이/두께", " cm")
        ):
            value = item.get(key)
            if value not in (None, "", 0, 0.0):
                if key == "pack_height_cm" and item.get("pack_shape", "원통형") == "원통형":
                    continue
                structured.append(f"{label}: {value}{suffix}")
        spec_lines = [item.get("spec", "").strip()] if item.get("spec", "").strip() else []
        spec_lines.extend(structured)
        if item.get("pack_shape"):
            spec_lines.append(f"패킹 형태: {item.get('pack_shape')}")
        try:
            length = float(item.get("pack_length_cm") or 0)
            width = float(item.get("pack_width_cm") or 0)
            height = float(item.get("pack_height_cm") or 0)
            if item.get("pack_shape") == "직육면체" and length > 0 and width > 0 and height > 0:
                volume_l = length * width * height / 1000.0
                method = "직육면체 근사"
                spec_lines.append(f"패킹 부피: 약 {volume_l:.2f} L ({method})")
            elif item.get("pack_shape", "원통형") == "원통형" and length > 0 and width > 0:
                volume_l = math.pi * (width / 2.0) ** 2 * length / 1000.0
                spec_lines.append(f"패킹 부피: 약 {volume_l:.2f} L (원통형 근사, 폭=지름)")
        except (TypeError, ValueError):
            pass
        self.detail_spec.setText("\\n".join(spec_lines) if spec_lines else "주요 스펙 미입력")
        self.detail_note.setText(item.get("note", "메모 없음"))
        self.edit_btn.setEnabled(True); self.delete_btn.setEnabled(True)

    def edit_item(self):
        if self.selected_index is None: return
        dialog = GearDialog(self.items[self.selected_index], self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            updated = dialog.result()
            updated["packed"] = bool(self.items[self.selected_index].get("packed", False))
            if not updated["name"]:
                QMessageBox.information(self, "이름 필요", "장비 이름을 입력해 주세요.")
                return
            self.items[self.selected_index] = updated
            self.save_data(); self.refresh_list()

    def delete_item(self):
        if self.selected_index is None: return
        item = self.items[self.selected_index]
        answer = QMessageBox.question(self, "장비 삭제", f'"{item.get("name")}" 장비를 삭제할까요?')
        if answer == QMessageBox.StandardButton.Yes:
            self.items.pop(self.selected_index)
            self.selected_index = None
            self.detail_name.setText("장비를 선택하세요")
            self.detail_category.setText("왼쪽 목록에서 장비를 누르면 상세 정보가 표시됩니다.")
            self.detail_weight.setText(""); self.detail_spec.setText(""); self.detail_note.setText("")
            self.edit_btn.setEnabled(False); self.delete_btn.setEnabled(False)
            self.save_data(); self.refresh_list()



class ColdSimulator(QWidget):
    """Conservative reference checker; not a physiological temperature predictor."""
    SENS = ["안 탐", "조금 탐", "보통", "많이 탐", "엄청 탐"]

    def __init__(self, save_path, parent=None):
        super().__init__(parent)
        self.save_path = Path(save_path)
        self.records = []
        self.current_model = "swp_v1"  # SWP v1 is now the default evaluator.
        self.load_records()
        self.migration_summary = self.migrate_legacy_records_to_swp()

        outer = QVBoxLayout(self)
        outer.setContentsMargins(26, 26, 28, 24)
        outer.setSpacing(12)
        eyebrow = QLabel("LAID-BACK CHECKER  /  COLD SIMULATOR")
        eyebrow.setObjectName("eyebrow")
        title = QLabel("COLD SIMULATOR")
        title.setObjectName("moduleTitle")
        desc = QLabel("사용 장비와 야영 조건을 바탕으로 보온 적합성을 참고합니다.")
        desc.setObjectName("moduleDesc")
        outer.addWidget(eyebrow)
        outer.addWidget(title)
        outer.addWidget(desc)

        # SWP v1 is the default; CE v1 remains selectable for historical comparison.
        model_bar = QFrame()
        model_bar.setObjectName("modelPicker")
        model_row = QHBoxLayout(model_bar)
        model_row.setContentsMargins(12, 8, 12, 8)
        model_row.setSpacing(8)
        model_label = QLabel("예측 모델")
        model_label.setObjectName("mutedLabel")
        model_row.addWidget(model_label)
        self.legacy_model_btn = QPushButton("CE v1 (이전 모델)")
        self.legacy_model_btn.setCheckable(True)
        self.legacy_model_btn.setMinimumHeight(32)
        self.legacy_model_btn.clicked.connect(lambda: self.set_model_mode("legacy"))
        self.swp_model_btn = QPushButton("SWP v1")
        self.swp_model_btn.setCheckable(True)
        self.swp_model_btn.setMinimumHeight(32)
        self.swp_model_btn.clicked.connect(lambda: self.set_model_mode("swp_v1"))
        model_row.addWidget(self.legacy_model_btn)
        model_row.addWidget(self.swp_model_btn)
        model_row.addStretch(1)
        self.model_info_btn = QPushButton("모델 안내")
        self.model_info_btn.setMinimumHeight(30)
        self.model_info_btn.clicked.connect(self.show_model_guide)
        model_row.addWidget(self.model_info_btn)
        model_bar.setStyleSheet("""
            QFrame#modelPicker { background: #1d241e; border: 1px solid #343f35; border-radius: 10px; }
            QPushButton { padding: 5px 14px; border-radius: 7px; }
            QPushButton:checked { background: #71805e; color: #f3f2e9; border: 1px solid #8e9c77; }
        """)
        outer.addWidget(model_bar)
        self.migration_notice_label = QLabel()
        self.migration_notice_label.setObjectName("moduleDesc")
        self.migration_notice_label.setWordWrap(True)
        self.migration_notice_label.hide()
        outer.addWidget(self.migration_notice_label)
        self.update_migration_notice(self.migration_summary)
        self.set_model_mode("swp_v1")

        split = QSplitter(Qt.Orientation.Horizontal)
        split.setChildrenCollapsible(False)
        split.setHandleWidth(8)

        left = QFrame()
        left.setObjectName("gearPanel")
        ll = QVBoxLayout(left)
        ll.setContentsMargins(16, 16, 16, 14)
        ll.setSpacing(10)
        lh = QLabel("사용자 및 장비")
        lh.setObjectName("panelTitle")
        ll.addWidget(lh)

        form1 = QFormLayout()
        form1.setHorizontalSpacing(12)
        form1.setVerticalSpacing(10)
        self.height = VerticalArrowDoubleSpinBox()
        self.height.setRange(100, 230)
        self.height.setValue(168)
        self.height.setSuffix(" cm")
        self.body_weight = VerticalArrowDoubleSpinBox()
        self.body_weight.setRange(30, 250)
        self.body_weight.setValue(70)
        self.body_weight.setSuffix(" kg")
        self.sensitivity = QComboBox()
        self.sensitivity.addItems(self.SENS)
        self.sensitivity.setCurrentText("보통")
        self.bag = QComboBox()
        self.mat = QComboBox()
        form1.addRow("키", self.height)
        form1.addRow("몸무게", self.body_weight)
        form1.addRow("추위 민감도", self.sensitivity)
        form1.addRow("침낭", self.bag)
        form1.addRow("매트", self.mat)
        ll.addLayout(form1)
        self.refresh_gear_choices()

        privacy = QLabel(
            "신체 정보와 민감도는 참고용 보정에 사용됩니다. 실제 체온이나 저체온 위험을 예측하지 않습니다."
        )
        privacy.setObjectName("mutedLabel")
        privacy.setWordWrap(True)
        ll.addWidget(privacy)
        ll.addStretch(1)

        right = QFrame()
        right.setObjectName("gearPanel")
        rl = QVBoxLayout(right)
        rl.setContentsMargins(16, 16, 16, 14)
        rl.setSpacing(10)
        rh = QLabel("야영 환경")
        rh.setObjectName("panelTitle")
        rl.addWidget(rh)

        self.min_temp = VerticalArrowDoubleSpinBox()
        self.min_temp.setRange(-60, 40)
        self.min_temp.setValue(-10)
        self.min_temp.setSuffix(" °C")
        self.avg_temp = VerticalArrowDoubleSpinBox()
        self.avg_temp.setRange(-60, 40)
        self.avg_temp.setValue(-5)
        self.avg_temp.setSuffix(" °C")
        self.wind = VerticalArrowDoubleSpinBox()
        self.wind.setRange(0, 150)
        self.wind.setValue(5)
        self.wind.setSuffix(" m/s")
        basic_env = QFormLayout()
        basic_env.setHorizontalSpacing(12)
        basic_env.setVerticalSpacing(10)
        basic_env.addRow("예상 최저 기온", self.min_temp)
        basic_env.addRow("예상 평균 기온", self.avg_temp)
        basic_env.addRow("평균 풍속", self.wind)
        rl.addLayout(basic_env)

        self.gust = VerticalArrowDoubleSpinBox()
        self.gust.setRange(0, 200)
        self.gust.setValue(10)
        self.gust.setSuffix(" m/s")
        self.humidity = VerticalArrowDoubleSpinBox()
        self.humidity.setRange(0, 100)
        self.humidity.setValue(60)
        self.humidity.setSuffix(" %")
        self.precip = QComboBox()
        self.precip.addItems(["없음", "비", "눈"])
        self.ground = QComboBox()
        self.ground.addItems(["건조", "습윤", "적설", "결빙"])
        self.shelter = QComboBox()
        self.shelter.addItems(["일반", "바람 노출", "바람 차단"])
        self.vent = QComboBox()
        self.vent.addItems(["보통", "환기 불량", "환기 양호"])

        self.environment_toggle = QToolButton()
        self.environment_toggle.setObjectName("sectionToggle")
        self.environment_toggle.setText("상세 환경 조건")
        self.environment_toggle.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.environment_toggle.setArrowType(Qt.ArrowType.RightArrow)
        self.environment_toggle.setCheckable(True)
        rl.addWidget(self.environment_toggle)

        self.environment_details = QFrame()
        self.environment_details.setObjectName("subtleSection")
        detail_layout = QVBoxLayout(self.environment_details)
        detail_layout.setContentsMargins(12, 10, 12, 10)
        detail_layout.setSpacing(8)
        detail_form = QFormLayout()
        detail_form.setHorizontalSpacing(10)
        detail_form.setVerticalSpacing(8)
        detail_form.addRow("순간 최대 풍속", self.gust)
        detail_form.addRow("습도", self.humidity)
        detail_form.addRow("강수·적설", self.precip)
        detail_form.addRow("지면 상태", self.ground)
        detail_form.addRow("설영 환경", self.shelter)
        detail_form.addRow("텐트 환기", self.vent)
        detail_layout.addLayout(detail_form)
        self.environment_details.setVisible(False)
        self.environment_toggle.toggled.connect(
            lambda checked: (
                self.environment_details.setVisible(checked),
                self.environment_toggle.setArrowType(
                    Qt.ArrowType.DownArrow if checked else Qt.ArrowType.RightArrow
                )
            )
        )
        rl.addWidget(self.environment_details)
        rl.addStretch(1)

        split.addWidget(left)
        split.addWidget(right)
        split.setSizes([1, 1])
        outer.addWidget(split, 1)

        bottom = QHBoxLayout()
        self.records_btn = QPushButton("개인 기록")
        self.records_btn.clicked.connect(self.show_records)
        bottom.addWidget(self.records_btn)
        bottom.addStretch(1)
        self.analyze = QPushButton("분석하기")
        self.analyze.setObjectName("primaryButton")
        self.analyze.clicked.connect(self.analyze_conditions)
        bottom.addWidget(self.analyze)
        outer.addLayout(bottom)
        self.set_model_mode(self.current_model)

    def set_model_mode(self, model_id):
        """Select SWP v1 or the retained CE v1 evaluator."""
        self.current_model = "swp_v1" if model_id == "swp_v1" else "legacy"
        self.legacy_model_btn.setChecked(self.current_model == "legacy")
        self.swp_model_btn.setChecked(self.current_model == "swp_v1")
        if hasattr(self, "analyze"):
            self.analyze.setText("분석하기 · SWP v1" if self.current_model == "swp_v1" else "분석하기 · CE v1")

    def show_model_guide(self):
        dlg = QDialog(self)
        dlg.setWindowTitle("예측 모델 안내")
        dlg.resize(620, 520)
        dlg.setStyleSheet("""
            QDialog { background: #171c18; color: #e8e9df; }
            QFrame#guideCard { background: #222a23; border: 1px solid #39443a; border-radius: 10px; }
            QLabel#guideTitle { color: #f1f1e8; font-size: 15px; font-weight: 700; }
            QLabel#guideText { color: #cbd1c4; font-size: 12px; }
            QPushButton { min-height: 34px; padding: 4px 14px; }
        """)
        root = QVBoxLayout(dlg)
        root.setContentsMargins(18, 18, 18, 16)
        root.setSpacing(10)
        intro = QLabel(
            "SWP v1은 기본 평가 모델이며, CE v1은 과거 판정 결과를 확인하기 위한 이전 모델입니다. "
            "두 모델의 판정과 개인 보정 데이터는 서로 분리됩니다."
        )
        intro.setWordWrap(True)
        intro.setObjectName("guideText")
        root.addWidget(intro)

        swp_card = QFrame()
        swp_card.setObjectName("guideCard")
        swp_layout = QVBoxLayout(swp_card)
        swp_layout.setContentsMargins(14, 12, 14, 12)
        swp_title = QLabel("SWP v1 · Severe Cold Weather Prediction Model · 기본 모델")
        swp_title.setObjectName("guideTitle")
        swp_body = QLabel(
            "침낭 온도 등급과 매트 R-value를 별도로 평가하고, 환경 위험은 경고로 표시합니다. "
            "매트 제품 표기의 US R-value 기준으로 R4.0 미만은 동계 기본선 미달, R4.0~5.4는 동계 기본선, "
            "R5.5 이상은 혹한기 권장 범주로 표시합니다. 이 구간은 장비 참고 기준이며 안전 보증이 아닙니다. "
            "R-value를 ℃로 환산하지 않습니다. 실제 체감 기록이 최소 20개 이상이고 입력 조건과 실제 체감 점수에 충분한 변화가 있을 때 "
            "SWP 전용 Ridge 보정 추정치를 별도 표시합니다. 학습 기록 범위 밖 조건에는 추정치를 표시하지 않으며, "
            "기본 장비 판정을 덮어쓰지 않습니다."
        )
        swp_body.setObjectName("guideText")
        swp_body.setWordWrap(True)
        swp_layout.addWidget(swp_title)
        swp_layout.addWidget(swp_body)
        root.addWidget(swp_card)

        ce_card = QFrame()
        ce_card.setObjectName("guideCard")
        ce_layout = QVBoxLayout(ce_card)
        ce_layout.setContentsMargins(14, 12, 14, 12)
        ce_title = QLabel("CE v1 · Cold Engine · 이전 모델")
        ce_title.setObjectName("guideTitle")
        ce_body = QLabel(
            "침낭 Comfort·Limit·Extreme과 예상 최저기온을 비교하는 기존 판정 방식입니다. "
            "과거 결과와 개인 보정 기록을 보존하며, 필요한 경우 비교용으로 선택할 수 있습니다."
        )
        ce_body.setObjectName("guideText")
        ce_body.setWordWrap(True)
        ce_layout.addWidget(ce_title)
        ce_layout.addWidget(ce_body)
        root.addWidget(ce_card)

        caution = QLabel(
            "두 모델 모두 실제 체온·저체온증 발생 여부를 예측하거나 야영 안전을 보장하지 않습니다. "
            "SWP 개인 보정은 실제 체감 추위(0~4)를 추정하는 통계적 참고치이며 기본 판정을 변경하지 않습니다."
        )
        caution.setObjectName("guideText")
        caution.setWordWrap(True)
        root.addWidget(caution)
        root.addStretch(1)
        close = QPushButton("닫기")
        close.setObjectName("primaryButton")
        close.clicked.connect(dlg.accept)
        row = QHBoxLayout()
        row.addStretch(1)
        row.addWidget(close)
        root.addLayout(row)
        dlg.exec()

    def update_migration_notice(self, summary):
        if not hasattr(self, "migration_notice_label") or not isinstance(summary, dict):
            return
        created = int(summary.get("created", 0) or 0)
        if created <= 0:
            return
        self.migration_notice_label.setText(
            f"CE v1 과거 기록 {created}개를 SWP v1 방식으로 별도 재평가했습니다. "
            f"원본은 보존되며, {int(summary.get('eligible', 0) or 0)}개가 개인 보정 후보입니다."
        )
        self.migration_notice_label.show()

    def showEvent(self, event):
        super().showEvent(event)
        # Re-scan idempotently so CE records created later in this session are
        # also copied when the user returns to the Cold Simulator.
        latest_migration = self.migrate_legacy_records_to_swp()
        if latest_migration.get("created", 0):
            self.migration_summary = latest_migration
            self.update_migration_notice(latest_migration)
        self.refresh_gear_choices()

    def refresh_gear_choices(self):
        current_bag = self.bag.currentData() if hasattr(self, "bag") else None
        current_mat = self.mat.currentData() if hasattr(self, "mat") else None
        self.bag.clear(); self.mat.clear()
        items=[]
        try:
            if self.save_path.exists():
                saved=json.loads(self.save_path.read_text(encoding="utf-8"))
                items=saved.get("gear_items",[]) if isinstance(saved,dict) else []
                if not isinstance(items,list):
                    items=[]
                items=[x for x in items if isinstance(x,dict)]
        except Exception:
            items=[]
        bags=[x for x in items if x.get("category")=="침낭"]
        mats=[x for x in items if x.get("category")=="매트"]
        self.bag.addItem("등록 장비 선택", None)
        for x in bags: self.bag.addItem(x.get("name","침낭"),x)
        self.mat.addItem("등록 장비 선택", None)
        for x in mats: self.mat.addItem(x.get("name","매트"),x)
        if current_bag:
            ix = next((i for i in range(1,self.bag.count())
                       if self.bag.itemData(i) and self.bag.itemData(i).get("name")==current_bag.get("name")), -1)
            if ix >= 0: self.bag.setCurrentIndex(ix)
        if current_mat:
            ix = next((i for i in range(1,self.mat.count())
                       if self.mat.itemData(i) and self.mat.itemData(i).get("name")==current_mat.get("name")), -1)
            if ix >= 0: self.mat.setCurrentIndex(ix)

    def analyze_conditions(self):
        bag=self.bag.currentData()
        mat=self.mat.currentData()
        selected_model = self.current_model
        if not bag:
            QMessageBox.information(self,"침낭 선택","장비 관리에서 침낭을 등록하거나 선택해 주세요.")
            return

        spec=str(bag.get("spec",""))
        def find_temp(label):
            m=re.search(label+r"\s*[:=]?\s*(-?\d+(?:\.\d+)?)",spec,re.I)
            return float(m.group(1)) if m else None

        comfort=bag.get("comfort_c")
        limit=bag.get("limit_c")
        extreme=bag.get("extreme_c")
        if comfort is None: comfort=find_temp(r"comfort")
        if limit is None: limit=find_temp(r"limit")
        if extreme is None: extreme=find_temp(r"extreme")
        if comfort is None:
            QMessageBox.information(self,"온도 정보 필요","침낭의 Comfort 온도를 입력해 주세요.")
            return

        # Laid-back Cold Index: provisional structure from the user's supplied equations.
        # R_ref and body reference are explicit model assumptions, not validated constants.
        h=self.height.value()
        w=self.body_weight.value()
        t=self.min_temp.value()
        d_t=max(0.0, comfort-t)

        mat_spec=str(mat.get("spec","")) if mat else ""
        rm=re.search(r"R[\s-]?value\s*[:=]?\s*(\d+(?:\.\d+)?)",mat_spec,re.I)
        structured_r = mat.get("r_value") if mat else None
        r_mat = float(structured_r) if structured_r is not None else (float(rm.group(1)) if rm else None)
        r_ref=4.0
        d_r=max(0.0,(r_ref-r_mat)/r_ref) if r_mat is not None else None

        # Gehan–George body surface area estimate (height cm, weight kg).
        area=0.02350*(h**0.42246)*(w**0.51456)
        b=area/w
        ref_area=0.02350*(170.0**0.42246)*(70.0**0.51456)
        b_ref=ref_area/70.0
        b_n=(b/b_ref)-1.0
        sensitivity=self.sensitivity.currentIndex()  # S = 0..4

        # Coefficients are deliberately provisional and equal until calibrated field data exists.
        # Do not interpret I as a probability, temperature, or medically validated risk score.
        w_t=w_r=w_b=w_s=1.0
        d_r_for_index=d_r if d_r is not None else 0.0
        index=w_t*(d_t/10.0)+w_r*d_r_for_index+w_b*b_n+w_s*sensitivity

        # Comfort temperature is an inclusive threshold: ambient == Comfort is "적합".
        # A warmer ambient temperature does not increase the bag's certified rating;
        # "매우 편안" is only a UI guidance band, not a guarantee.
        comfort_margin = t - comfort
        if extreme is not None and t <= extreme:
            verdict = "부적합"
            explanation = "예상 최저 기온이 침낭 Extreme 등급 이하입니다. 이 조건에서 사용을 권장하지 않습니다. 더 안전한 보온 장비와 실내 대피 계획을 마련하세요."
        elif comfort_margin >= 5.0:
            verdict = "매우 편안"
            explanation = "예상 최저 기온이 침낭 Comfort 기준보다 5°C 이상 높습니다. 침낭 온도 등급상 여유가 있는 조건이지만 실제 수면의 편안함을 보장하지는 않습니다."
        elif comfort_margin >= 0:
            verdict = "적합"
            explanation = f"예상 최저 기온({t:g}°C)이 침낭 Comfort({comfort:g}°C)와 같거나 더 높습니다. Comfort와 정확히 같은 온도도 '적합'으로 표시합니다. 개인차와 매트·의류·바람·습도에 따라 체감은 달라집니다."
        elif limit is not None and t >= limit:
            verdict = "주의 필요"
            explanation = "예상 최저 기온이 Comfort보다 낮지만 Limit 이상입니다. Limit는 편안한 수면 기준이 아니므로 보온 여유를 확보하고 대체 대피 계획을 준비하세요."
        else:
            verdict = "부적합"
            explanation = "예상 최저 기온이 입력한 Limit보다 낮거나 Limit 정보가 없습니다. 현재 장비 조합은 권장하기 어렵습니다. 더 따뜻한 장비와 대체 대피 계획을 마련하세요."

        cautions=[]
        if sensitivity>=3: cautions.append("추위 민감도 높음")
        if self.ground.currentText() in ["습윤","적설","결빙"]: cautions.append("습윤·눈·얼음 지면은 단열 저하 가능")
        if self.shelter.currentText()=="바람 노출" or self.wind.value()>=8 or self.gust.value()>=15: cautions.append("바람 노출 및 텐트 열손실 가능")
        if self.precip.currentText()!="없음": cautions.append("강수·적설로 인한 젖음 위험")
        if self.vent.currentText()=="환기 불량": cautions.append("환기 불량은 결로·습기 축적 가능")

        swp_assessment = None
        if selected_model == "swp_v1":
            try:
                swp_assessment = swp_v1_engine.evaluate_swp_v1(
                    ambient_min_c=t,
                    comfort_c=comfort,
                    limit_c=limit,
                    extreme_c=extreme,
                    pad_r_value=r_mat,
                    wind_m_s=self.wind.value(),
                    gust_m_s=self.gust.value(),
                    humidity_pct=self.humidity.value(),
                    precipitation=self.precip.currentText(),
                    ground=self.ground.currentText(),
                    shelter=self.shelter.currentText(),
                    ventilation=self.vent.currentText(),
                    sensitivity_index=self.sensitivity.currentIndex(),
                )
            except (TypeError, ValueError, OverflowError) as exc:
                QMessageBox.warning(self, "입력값 확인", f"SWP v1 분석을 진행할 수 없습니다. 침낭 온도 등급과 매트 R-value를 확인해 주세요.\n{exc}")
                return
            verdict = swp_assessment.verdict
            explanation = swp_assessment.summary + "\\n\\n" + explanation
            cautions = list(swp_assessment.warnings)

        mat_text=(f"{mat.get('name')} / R-value {r_mat:g}" if mat and r_mat is not None
                  else (f"{mat.get('name')} / R-value 미입력" if mat else "미선택"))
        if d_r is None:
            r_explain="매트 R-value가 없어 매트 단열 부족도 D_R은 지수에서 0으로 처리했으며, 결과 신뢰도가 낮습니다."
        else:
            r_explain=f"매트 단열 부족도 D_R = max(0, (4.0 - {r_mat:g}) / 4.0) = {d_r:.3f} (R_ref=4.0 가정)"
        if selected_model == "swp_v1" and swp_assessment is not None:
            pad_detail = (
                f"매트 R-value: {swp_assessment.pad_r_value:g} / {swp_assessment.pad_status}"
                if swp_assessment.pad_r_value is not None
                else "매트 R-value: 미입력 / 단열 상태 미평가"
            )
            downgrade_detail = (
                f"매트 제한조건 적용: 기본 판정 {swp_assessment.base_verdict} → 최종 판정 {swp_assessment.verdict}"
                if swp_assessment.pad_downgraded
                else f"매트 제한조건 적용: 판정 하향 없음 (기본 판정 {swp_assessment.base_verdict})"
            )
            details = (
                f"Comfort 여유: {swp_assessment.comfort_margin_c:+.1f} °C\\n"
                f"{pad_detail}\\n"
                f"{downgrade_detail}\\n"
                "바람·강수·습기·환기·개인 민감도는 현재 수치 페널티로 환산하지 않고 경고로 표시합니다.\\n"
                + swp_assessment.model_note
            )
        else:
            details = (
                "CE v1의 최종 판정은 예상 최저기온과 침낭 Comfort·Limit·Extreme 등급을 비교해 결정합니다.\\n"
                f"침낭 Comfort 여유: {comfort_margin:+.1f} °C\\n"
                f"매트: {mat_text}\\n"
                "매트 R-value와 신체 조건은 화면의 참고 정보이며, CE v1의 최종 등급을 직접 변경하지 않습니다. 환경 조건은 별도 주의 문구로 표시합니다."
            )
        if cautions:
            explanation += "\n\n환경 주의: " + ", ".join(cautions) + "."
        if selected_model == "swp_v1":
            model, calibration_note = self.swp_personal_calibration()
            current_features, feature_note = self.current_swp_features(bag, mat, comfort)
            if model is not None and current_features is not None:
                try:
                    predicted = model.predict(current_features)
                    personal_text = (
                        f"개인 보정 추정 체감 추위: {predicted:.2f} / 4\n"
                        f"SWP v1 실제 체감 기록 {model.sample_count}개로 계산한 Ridge 회귀 참고치입니다.\n"
                        "이 값은 주관적 체감 추위 점수의 통계적 추정이며, SWP 기본 판정·경고를 변경하지 않습니다.\n"
                        + calibration_note
                    )
                except ValueError as exc:
                    personal_text = "현재 분석 조건은 개인 보정 학습 기록의 범위를 벗어나 추정치를 표시하지 않습니다. " + str(exc)
            elif model is not None:
                personal_text = "개인 보정 모델은 준비됐지만 현재 분석 조건의 입력이 부족합니다. " + feature_note
            else:
                personal_text = calibration_note + "\n" + feature_note
        else:
            coefficients, calibration_note = self.personal_calibration()
            personal_text = "개인 보정 결과: 아직 표시할 수 없습니다. " + calibration_note
            if coefficients is not None:
                features = self.current_model_features(bag, mat)
                predicted = coefficients[0] + sum(coefficients[i+1] * features[i] for i in range(4))
                predicted = max(0.0, min(4.0, predicted))
                personal_text = (
                    f"개인 보정 추정 체감 추위: {predicted:.2f} / 4\\n"
                    f"기본 침낭 등급 판정: {verdict}\\n"
                    f"보정식 계수(절편, D_T, D_R, B_n, S): "
                    + ", ".join(f"{c:.3f}" for c in coefficients)
                    + "\\n" + calibration_note
                )
        personal_title = QLabel("개인 기록 기반 보정")
        personal_title.setObjectName("panelTitle")
        personal_label = QLabel(personal_text)
        personal_label.setWordWrap(True)
        personal_label.setObjectName("moduleDesc")

        if selected_model == "swp_v1" and swp_assessment is not None:
            warning = (
                "SWP v1은 참고용 규칙 모델입니다. 제품 표기 R-value가 4.0 미만이면 동계 기준선 미달로 "
                "한 단계 보수적으로 조정합니다. R4.0~5.4는 동계 기본선, R5.5 이상은 혹한기 권장선입니다. "
                "이 기준선은 장비 평가 기준이며 야영 안전을 보장하지 않습니다. R-value를 ℃로 환산하지 않습니다. "
                "바람·강수·습기·환기·개인 민감도는 "
                "현재 수치화하지 않고 경고로 표시합니다. 실제 체온이나 저체온 위험을 예측하지 않습니다."
            )
        else:
            warning = (
                "CE v1은 침낭 온도 등급과 예상 최저기온을 비교하는 참고 판정입니다. "
                "매트 R-value, 신체 조건, 개인 민감도는 최종 등급을 직접 변경하지 않습니다. "
                "실제 체온이나 저체온 위험을 예측하지 않으며, 방한 의류와 장비를 건조한 상태로 정상 사용한다는 전제의 참고값입니다."
            )

        explanation = normalize_result_text(explanation)
        details = normalize_result_text(details)
        personal_text = normalize_result_text(personal_text)
        warning = normalize_result_text(warning)

        dlg = QDialog(self)
        dlg.setWindowTitle("혹한기 분석 결과 · SWP v1" if selected_model == "swp_v1" else "혹한기 분석 결과 · CE v1")
        dlg.setMinimumSize(760, 650)
        dlg.resize(820, 760)
        dlg.setStyleSheet("""
            QDialog { background: #171c18; color: #e8e9df; }
            QFrame#resultCard { background: #222a23; border: 1px solid #39443a; border-radius: 12px; }
            QLabel#resultEyebrow { color: #aab69b; font-size: 10px; letter-spacing: 2px; }
            QLabel#resultTitle { color: #f1f1e8; font-size: 27px; font-weight: 700; }
            QLabel#resultBody { color: #d0d4c9; font-size: 13px; }
            QLabel#metricLabel { color: #aab69b; font-size: 11px; }
            QLabel#metricValue { color: #f1f1e8; font-size: 19px; font-weight: 700; }
            QLabel#sectionTitle { color: #e6e9dd; font-size: 15px; font-weight: 700; }
            QLabel#finePrint { color: #aeb5a8; font-size: 11px; }
            QPushButton { min-height: 34px; padding: 4px 12px; }
        """)
        root = QVBoxLayout(dlg)
        root.setContentsMargins(18, 18, 18, 18)
        root.setSpacing(12)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        content = QWidget()
        body = QVBoxLayout(content)
        body.setContentsMargins(2, 2, 8, 2)
        body.setSpacing(12)

        hero = QFrame()
        hero.setObjectName("resultCard")
        hl = QVBoxLayout(hero)
        hl.setContentsMargins(20, 18, 20, 18)
        hl.setSpacing(9)
        tag = QLabel("LAID-BACK CHECKER  /  COLD SIMULATOR  /  SWP v1" if selected_model == "swp_v1" else "LAID-BACK CHECKER  /  COLD SIMULATOR  /  CE v1")
        tag.setObjectName("resultEyebrow")
        v = QLabel(verdict)
        v.setObjectName("resultTitle")
        msg = QLabel(explanation)
        msg.setObjectName("resultBody")
        msg.setWordWrap(True)
        hl.addWidget(tag)
        hl.addWidget(v)
        hl.addWidget(msg)
        body.addWidget(hero)

        model_card = QFrame()
        model_card.setObjectName("resultCard")
        model_layout = QVBoxLayout(model_card)
        model_layout.setContentsMargins(18, 12, 18, 12)
        model_layout.setSpacing(5)
        model_heading = QLabel(
            "적용 모델 · SWP v1" if selected_model == "swp_v1" else "적용 모델 · CE v1 (이전 모델)"
        )
        model_heading.setObjectName("sectionTitle")
        model_explanation = QLabel(
            (
                "침낭 등급으로 기본 판정을 한 뒤 매트 R-value를 독립 기준선으로 평가합니다. "
                "R4.0 미만은 동계 기준선 미달로 한 단계 보수적으로 조정하고, R4.0~5.4는 동계 기본선, "
                "R5.5 이상은 혹한기 권장선으로 표시합니다. 기준선 충족만으로 전체 수면 시스템의 적합성을 보장하지 않습니다. "
                "키·체중은 아직 수치 보정에 사용하지 않고, 환경·민감도는 경고로 표시합니다."
            )
            if selected_model == "swp_v1"
            else (
                "침낭 Comfort·Limit·Extreme과 예상 최저기온을 비교하는 기존 판정 방식입니다. "
                "매트·신체 정보는 최종 등급을 직접 바꾸지 않으며, 환경 주의사항은 별도로 안내합니다."
            )
        )
        model_explanation.setObjectName("resultBody")
        model_explanation.setWordWrap(True)
        model_layout.addWidget(model_heading)
        model_layout.addWidget(model_explanation)
        body.addWidget(model_card)

        metrics = QFrame()
        metrics.setObjectName("resultCard")
        ml = QHBoxLayout(metrics)
        ml.setContentsMargins(16, 14, 16, 14)
        ml.setSpacing(12)
        def add_metric(label_text, value_text):
            cell = QFrame()
            cell_l = QVBoxLayout(cell)
            cell_l.setContentsMargins(4, 2, 4, 2)
            cell_l.setSpacing(5)
            label = QLabel(label_text); label.setObjectName("metricLabel")
            value = QLabel(value_text); value.setObjectName("metricValue")
            cell_l.addWidget(label); cell_l.addWidget(value)
            ml.addWidget(cell, 1)
        add_metric("예상 최저 기온", f"{t:g} °C")
        add_metric("침낭 Comfort", f"{comfort:g} °C")
        add_metric("Comfort 여유", f"{comfort_margin:+.1f} °C")
        body.addWidget(metrics)

        equipment = QFrame()
        equipment.setObjectName("resultCard")
        el = QVBoxLayout(equipment)
        el.setContentsMargins(18, 14, 18, 14)
        el.setSpacing(7)
        et = QLabel("사용 장비 및 온도 등급"); et.setObjectName("sectionTitle")
        ed = QLabel(
            f"침낭  {bag.get('name')}\n"
            f"Comfort  {comfort:g} °C     ·     Limit  {limit if limit is not None else '미입력'} °C     ·     Extreme  {extreme if extreme is not None else '미입력'} °C\n"
            f"매트  {mat_text}"
        )
        ed.setObjectName("resultBody"); ed.setWordWrap(True)
        el.addWidget(et); el.addWidget(ed)
        body.addWidget(equipment)

        if cautions:
            caution_card = QFrame(); caution_card.setObjectName("resultCard")
            cl = QVBoxLayout(caution_card); cl.setContentsMargins(18, 13, 18, 13)
            ct = QLabel("현장 조건 확인"); ct.setObjectName("sectionTitle")
            cv = QLabel(" · ".join(cautions)); cv.setObjectName("resultBody"); cv.setWordWrap(True)
            cl.addWidget(ct); cl.addWidget(cv)
            body.addWidget(caution_card)

        personal_card = QFrame(); personal_card.setObjectName("resultCard")
        pl = QVBoxLayout(personal_card); pl.setContentsMargins(18, 13, 18, 13); pl.setSpacing(7)
        pt = QLabel("개인 기록 기반 보정"); pt.setObjectName("sectionTitle")
        pv = QLabel(personal_text); pv.setObjectName("finePrint"); pv.setWordWrap(True)
        pl.addWidget(pt); pl.addWidget(pv)
        body.addWidget(personal_card)

        details_card = QFrame(); details_card.setObjectName("resultCard")
        dl = QVBoxLayout(details_card); dl.setContentsMargins(18, 13, 18, 13); dl.setSpacing(7)
        dt = QLabel("SWP v1 평가 내역" if selected_model == "swp_v1" else "CE v1 판정 기준"); dt.setObjectName("sectionTitle")
        dv = QLabel(details); dv.setObjectName("finePrint"); dv.setWordWrap(True)
        dl.addWidget(dt); dl.addWidget(dv)
        body.addWidget(details_card)

        note_card = QFrame(); note_card.setObjectName("resultCard")
        nl = QVBoxLayout(note_card); nl.setContentsMargins(18, 13, 18, 13); nl.setSpacing(6)
        nt = QLabel("판정 전제 및 주의사항"); nt.setObjectName("sectionTitle")
        nv = QLabel(
            "개인 보정 점수는 실제 체감 추위에 대한 통계적 참고치이며 실제 체온이나 저체온 위험을 예측하지 않습니다.\n"
            "이 판정은 베이스레이어 등 방한 의류를 갖춰 입고, 옷과 침낭이 마르며, 침낭·매트를 정상적으로 사용한다는 가정의 참고값입니다.\n"
            + warning
        )
        nv.setObjectName("finePrint"); nv.setWordWrap(True)
        nl.addWidget(nt); nl.addWidget(nv)
        body.addWidget(note_card)

        scroll.setWidget(content)
        root.addWidget(scroll, 1)

        actions = QHBoxLayout()
        save = QPushButton("실제 캠핑 후 체감 기록하기")
        save.setObjectName("primaryButton")
        def save_and_close():
            before = len(self.records)
            self.save_record(bag, mat, verdict, selected_model)
            if len(self.records) > before:
                dlg.accept()
        save.clicked.connect(save_and_close)
        close = QPushButton("닫기")
        close.clicked.connect(dlg.reject)
        actions.addWidget(save); actions.addWidget(close)
        root.addLayout(actions)
        dlg.exec()

    def migrate_legacy_records_to_swp(self):
        """Append SWP v1 reassessment copies while preserving CE v1 source records."""
        if not self.save_path.exists():
            return {"created": 0, "reassessed": 0, "eligible": 0}
        try:
            raw_text = self.save_path.read_text(encoding="utf-8")
            data = json.loads(raw_text)
        except Exception:
            # Never replace a corrupt or unreadable user data file during migration.
            return {"created": 0, "reassessed": 0, "eligible": 0}
        if not isinstance(data, dict):
            return {"created": 0, "reassessed": 0, "eligible": 0}
        records = data.get("cold_records", [])
        if not isinstance(records, list):
            return {"created": 0, "reassessed": 0, "eligible": 0}
        migrated, summary = swp_personal_calibration.migrate_ce_records_to_swp(records)
        if not summary.get("created"):
            return summary
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
            backup = self.save_path.with_name(self.save_path.name + f".before_swp_migration_{timestamp}.bak")
            if not backup.exists():
                shutil.copy2(self.save_path, backup)
            data["cold_records"] = migrated
            migrations = data.setdefault("model_migrations", {})
            if not isinstance(migrations, dict):
                migrations = {}
                data["model_migrations"] = migrations
            migrations["ce_v1_to_swp_v1"] = {
                "last_run": datetime.now().isoformat(timespec="seconds"),
                "created": int(summary.get("created", 0)),
                "reassessed": int(summary.get("reassessed", 0)),
                "calibration_candidates": int(summary.get("eligible", 0)),
                "source_records_preserved": True,
            }
            temp_path = self.save_path.with_suffix(self.save_path.suffix + ".tmp")
            temp_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
            temp_path.replace(self.save_path)
            self.records = [r for r in migrated if isinstance(r, dict)]
            return summary
        except Exception:
            # Leave the original file untouched if atomic migration could not complete.
            try:
                temp_path = self.save_path.with_suffix(self.save_path.suffix + ".tmp")
                if temp_path.exists():
                    temp_path.unlink()
            except Exception:
                pass
            return {"created": 0, "reassessed": 0, "eligible": 0}

    def load_records(self):
        try:
            if self.save_path.exists():
                data=json.loads(self.save_path.read_text(encoding="utf-8"))
                records=data.get("cold_records",[]) if isinstance(data,dict) else []
                self.records=[r for r in records if isinstance(r,dict)] if isinstance(records,list) else []
        except Exception: self.records=[]

    def current_model_features(self,bag,mat):
        h=self.height.value(); w=self.body_weight.value(); t=self.min_temp.value()
        spec=str(bag.get("spec",""))
        def temp(label):
            m=re.search(label+r"\s*[:=]?\s*(-?\d+(?:\.\d+)?)",spec,re.I)
            return float(m.group(1)) if m else None
        comfort=bag.get("comfort_c")
        if comfort is None: comfort=temp("comfort")
        dt=max(0.0, (comfort if comfort is not None else t)-t)/10.0
        ms=str(mat.get("spec","")) if mat else ""
        rm=re.search(r"R[\s-]?value\s*[:=]?\s*(\d+(?:\.\d+)?)",ms,re.I)
        structured_r = mat.get("r_value") if mat else None
        rmat = float(structured_r) if structured_r is not None else (float(rm.group(1)) if rm else None)
        dr=max(0.0,(4.0-rmat)/4.0) if rmat is not None else 0.0
        area=0.02350*(h**0.42246)*(w**0.51456)
        b=area/w
        bref=(0.02350*(170.0**0.42246)*(70.0**0.51456))/70.0
        bn=b/bref-1.0
        return [dt,dr,bn,float(self.sensitivity.currentIndex())]

    def current_swp_features(self, bag, mat, comfort=None):
        """Build the same SWP empirical feature schema used for migrated records."""
        mat_spec = str(mat.get("spec", "")) if mat else ""
        r_match = re.search(r"R[\s-]?value\s*[:=]?\s*(\d+(?:\.\d+)?)", mat_spec, re.I)
        structured_r = mat.get("r_value") if mat else None
        pad_r = structured_r if structured_r is not None else (float(r_match.group(1)) if r_match else None)
        record = {
            "bag_comfort_c": comfort if comfort is not None else bag.get("comfort_c"),
            "bag_spec": bag.get("spec", ""),
            "min_temp_c": self.min_temp.value(),
            "mat_r_value": pad_r,
            "wind_m_s": self.wind.value(),
            "gust_m_s": self.gust.value(),
            "sensitivity": self.sensitivity.currentText(),
        }
        return swp_personal_calibration.build_swp_features(record)

    def swp_personal_calibration(self):
        """Fit a Ridge model using only SWP v1 records and SWP feature schema."""
        self.load_records()
        return swp_personal_calibration.fit_swp_ridge(self.records)

    def save_record(self,bag,mat,verdict,model_id="legacy"):
        rating,ok=QInputDialog.getInt(
            self,"실제 캠핑 후 체감 기록",
            "실제 야외 취침 후 추위를 얼마나 느꼈나요?\\n0=전혀 춥지 않음, 1=약간, 2=보통, 3=많이 추움, 4=매우 추움",
            2,0,4,1)
        if not ok:
            return
        data={}
        try:
            if self.save_path.exists(): data=json.loads(self.save_path.read_text(encoding="utf-8"))
        except Exception: data={}
        rec={"saved_at":datetime.now().isoformat(timespec="minutes"),
             "height_cm":self.height.value(),"weight_kg":self.body_weight.value(),
             "sensitivity":self.sensitivity.currentText(),"min_temp_c":self.min_temp.value(),
             "avg_temp_c":self.avg_temp.value(),"wind_m_s":self.wind.value(),
             "gust_m_s":self.gust.value(),"humidity_pct":self.humidity.value(),
             "precipitation":self.precip.currentText(),"ground":self.ground.currentText(),
             "shelter":self.shelter.currentText(),"ventilation":self.vent.currentText(),
             "bag":bag.get("name"),"bag_spec":bag.get("spec",""),
             "bag_comfort_c":bag.get("comfort_c"),"bag_limit_c":bag.get("limit_c"),
             "bag_extreme_c":bag.get("extreme_c"),
             "mat":mat.get("name") if mat else None,"mat_spec":mat.get("spec","") if mat else "",
             "mat_r_value":mat.get("r_value") if mat else None,
             "verdict":verdict,
             "prediction_model":model_id,
             "prediction_model_label":"SWP v1" if model_id=="swp_v1" else "CE v1",
             "observed_cold_rating":rating,
             "model_note":(
                 "SWP v1 실제 체감 기록. SWP 전용 Ridge 보정 데이터로만 사용."
                 if model_id=="swp_v1" else
                 "CE v1의 실제 체감 기록."
             )}
        if model_id == "swp_v1":
            swp_features, swp_feature_note = self.current_swp_features(bag, mat, bag.get("comfort_c"))
            if swp_features is not None:
                rec[swp_personal_calibration.FEATURE_SCHEMA] = swp_features
                rec["swp_calibration_eligible"] = True
                rec["swp_calibration_note"] = "SWP v1 기능 입력값과 실제 체감 점수가 저장되었습니다."
            else:
                rec["swp_calibration_eligible"] = False
                rec["swp_calibration_note"] = swp_feature_note
        else:
            rec["features"] = self.current_model_features(bag, mat)
        if not isinstance(data,dict):
            data={}
        if not isinstance(data.get("cold_records"),list):
            data["cold_records"]=[]
        data["cold_records"].append(rec)
        try:
            self.save_path.parent.mkdir(parents=True,exist_ok=True)
            temp_path=self.save_path.with_suffix(self.save_path.suffix + ".tmp")
            temp_path.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf-8")
            temp_path.replace(self.save_path)
            self.records=data["cold_records"]
            QMessageBox.information(self,"기록 저장","실제 캠핑 체감 기록을 저장했습니다.")
        except Exception as e:
            QMessageBox.critical(self,"기록 저장 실패",f"개인 기록을 저장하지 못했습니다. 저장 공간과 파일 권한을 확인해 주세요.\n{e}")

    def personal_calibration(self):
        """Ridge regression trained only on explicit post-trip user ratings."""
        self.load_records()
        rows=[]
        for r in self.records:
            features=r.get("features")
            target=r.get("observed_cold_rating")
            # Historical records without a model field belong to CE v1.
            # SWP v1 uses swp_personal_calibration.fit_swp_ridge() exclusively.
            record_model = r.get("prediction_model", "legacy")
            if record_model in ("legacy", "ce_v1") and isinstance(features,list) and len(features)==4 and isinstance(target,(int,float)):
                rows.append(([1.0]+[float(x) for x in features],float(target)))
        if len(rows)<8:
            return None, f"실제 캠핑 후 체감 기록이 {len(rows)}개입니다. 개인 가중치 보정은 최소 8개부터 표시합니다."
        # Require meaningful variation; repeated identical simulations cannot calibrate weights.
        if any(max(x[j] for x,_ in rows)-min(x[j] for x,_ in rows)<1e-8 for j in range(1,5)):
            return None, "기록의 입력 조건 변화가 부족합니다. 서로 다른 기온·매트·신체·민감도 조건의 실제 기록이 더 필요합니다."
        n=5
        a=[[0.0]*n for _ in range(n)]
        b=[0.0]*n
        ridge=0.25
        for x,y in rows:
            for i in range(n):
                b[i]+=x[i]*y
                for j in range(n):
                    a[i][j]+=x[i]*x[j]
        for i in range(1,n):
            a[i][i]+=ridge
        # Gaussian elimination with partial pivoting.
        for col in range(n):
            pivot=max(range(col,n),key=lambda rr:abs(a[rr][col]))
            if abs(a[pivot][col])<1e-10:
                return None,"기록 조건이 충분히 다양하지 않아 보정식을 계산하지 못했습니다."
            a[col],a[pivot]=a[pivot],a[col]
            b[col],b[pivot]=b[pivot],b[col]
            div=a[col][col]
            for j in range(col,n): a[col][j]/=div
            b[col]/=div
            for rr in range(n):
                if rr==col: continue
                factor=a[rr][col]
                for j in range(col,n): a[rr][j]-=factor*a[col][j]
                b[rr]-=factor*b[col]
        return b, f"실제 캠핑 후 체감 기록 {len(rows)}개로 개인 보정식을 계산했습니다. Ridge 정규화 0.25 적용."

    def show_records(self):
        self.load_records()
        dlg=QDialog(self)
        dlg.setWindowTitle("개인 보정 기록 관리")
        dlg.resize(720, 520)
        lay=QVBoxLayout(dlg)
        note=QLabel("실제 체감 추위 기록을 선택해 삭제할 수 있습니다. 삭제한 기록은 개인 보정 계산에서 제외됩니다.")
        note.setWordWrap(True); note.setObjectName("mutedLabel"); lay.addWidget(note)

        table=QTableWidget(0, 6)
        table.setHorizontalHeaderLabels(["선택", "날짜", "장비", "판정 결과", "체감 추위", "예측 모델"])
        table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        table.horizontalHeader().setSectionResizeMode(5, QHeaderView.ResizeMode.ResizeToContents)
        table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        lay.addWidget(table, 1)

        status=QLabel()
        status.setObjectName("mutedLabel")
        lay.addWidget(status)
        calibration=QLabel()
        calibration.setWordWrap(True)
        calibration.setObjectName("mutedLabel")
        lay.addWidget(calibration)

        def refresh():
            self.load_records()
            table.setRowCount(len(self.records))
            for row, (original_index, record) in enumerate(reversed(list(enumerate(self.records)))):
                check=QTableWidgetItem()
                check.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsUserCheckable)
                check.setCheckState(Qt.CheckState.Unchecked)
                check.setData(Qt.ItemDataRole.UserRole, original_index)
                table.setItem(row,0,check)
                saved=str(record.get("saved_at","날짜 정보 없음")).replace("T"," ")
                table.setItem(row,1,QTableWidgetItem(saved))
                table.setItem(row,2,QTableWidgetItem(str(record.get("bag") or "개인 기록")))
                table.setItem(row,3,QTableWidgetItem(str(record.get("verdict") or "미기록")))
                rating=record.get("observed_cold_rating","미기록")
                table.setItem(row,4,QTableWidgetItem(f"{rating} / 4"))
                record_model = record.get("prediction_model", "legacy")
                if record_model == "swp_v1":
                    model_label = "SWP v1 (CE 재평가)" if record.get("migrated_from_model") else "SWP v1"
                else:
                    model_label = "CE v1"
                table.setItem(row,5,QTableWidgetItem(model_label))
            status.setText(f"저장된 개인 보정 기록 {len(self.records)}개")
            _, ce_note = self.personal_calibration()
            _, swp_note = self.swp_personal_calibration()
            calibration.setText("CE v1 개인 보정: " + ce_note + "\nSWP v1 개인 보정: " + swp_note)

        def select_all(checked):
            state=Qt.CheckState.Checked if checked else Qt.CheckState.Unchecked
            for row in range(table.rowCount()):
                table.item(row,0).setCheckState(state)

        def write_records():
            data={}
            try:
                if self.save_path.exists():
                    data=json.loads(self.save_path.read_text(encoding="utf-8"))
            except Exception:
                data={}
            if not isinstance(data,dict):
                data={}
            data["cold_records"]=self.records
            self.save_path.parent.mkdir(parents=True,exist_ok=True)
            temp=self.save_path.with_suffix(self.save_path.suffix+".tmp")
            temp.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf-8")
            temp.replace(self.save_path)

        def delete_selected():
            indexes=[]
            for row in range(table.rowCount()):
                item=table.item(row,0)
                if item and item.checkState()==Qt.CheckState.Checked:
                    indexes.append(item.data(Qt.ItemDataRole.UserRole))
            indexes=[i for i in indexes if isinstance(i,int)]
            if not indexes:
                QMessageBox.information(dlg,"선택된 기록 없음","삭제할 기록을 먼저 체크해 주세요.")
                return
            answer=QMessageBox.question(
                dlg,"선택 기록 삭제",
                f"선택한 {len(indexes)}개의 개인 보정 기록을 삭제할까요?\\n일반 캠핑 기록과 장비 목록은 삭제되지 않습니다.",
                QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No)
            if answer!=QMessageBox.StandardButton.Yes:
                return
            self.records=[r for i,r in enumerate(self.records) if i not in set(indexes)]
            try:
                write_records()
                refresh()
                QMessageBox.information(dlg,"삭제 완료","선택한 기록을 삭제하고 개인 보정 데이터를 다시 계산했습니다.")
            except Exception as e:
                QMessageBox.critical(dlg,"삭제 실패",f"기록을 저장하지 못했습니다.\\n{e}")
                self.load_records()

        def delete_all():
            if not self.records:
                return
            answer=QMessageBox.question(
                dlg,"개인 보정 기록 전체 삭제",
                "개인 보정에 사용되는 실제 체감 기록을 모두 삭제할까요?\\n일반 캠핑 기록과 장비 목록은 유지됩니다.",
                QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No)
            if answer!=QMessageBox.StandardButton.Yes:
                return
            old=self.records
            self.records=[]
            try:
                write_records()
                refresh()
                QMessageBox.information(dlg,"삭제 완료","개인 보정 기록을 모두 삭제했습니다.")
            except Exception as e:
                self.records=old
                QMessageBox.critical(dlg,"삭제 실패",f"기록을 저장하지 못했습니다.\\n{e}")

        controls=QHBoxLayout()
        all_btn=QPushButton("전체 선택")
        none_btn=QPushButton("선택 해제")
        delete_btn=QPushButton("선택 삭제")
        delete_all_btn=QPushButton("전체 삭제")
        delete_btn.setObjectName("dangerButton")
        delete_all_btn.setObjectName("dangerButton")
        all_btn.clicked.connect(lambda: select_all(True))
        none_btn.clicked.connect(lambda: select_all(False))
        delete_btn.clicked.connect(delete_selected)
        delete_all_btn.clicked.connect(delete_all)
        controls.addWidget(all_btn); controls.addWidget(none_btn)
        controls.addStretch(1); controls.addWidget(delete_btn); controls.addWidget(delete_all_btn)
        lay.addLayout(controls)
        close=QPushButton("닫기")
        close.clicked.connect(dlg.accept)
        lay.addWidget(close)
        refresh()
        dlg.exec()



class CondensationChecker(QWidget):
    """Dew-point based condensation risk reference tool."""
    def __init__(self, parent=None):
        super().__init__(parent)
        outer=QVBoxLayout(self)
        outer.setContentsMargins(26, 26, 28, 24)
        outer.setSpacing(14)

        eyebrow=QLabel("LAID-BACK CHECKER  /  MODULE"); eyebrow.setObjectName("eyebrow")
        title=QLabel("CONDENSATION CHECKER"); title.setObjectName("moduleTitle")
        desc=QLabel("현장에서 측정한 온습도와 텐트 조건으로 결로 위험을 참고합니다.")
        desc.setObjectName("moduleDesc")
        outer.addWidget(eyebrow); outer.addWidget(title); outer.addWidget(desc)

        split=QSplitter(Qt.Orientation.Horizontal)
        left=QFrame(); left.setObjectName("gearPanel")
        ll=QVBoxLayout(left); ll.setContentsMargins(16,14,16,14); ll.setSpacing(10)
        ltitle=QLabel("온습도 측정값"); ltitle.setObjectName("panelTitle"); ll.addWidget(ltitle)
        f1=QFormLayout()
        self.out_temp=self.make_spin(-60,50,-8," °C")
        self.out_hum=self.make_spin(0,100,70," %")
        self.in_temp=self.make_spin(-40,50,2," °C")
        self.in_hum=self.make_spin(0,100,65," %")
        f1.addRow("외부 온도",self.out_temp)
        f1.addRow("외부 습도",self.out_hum)
        f1.addRow("내부 온도 (실측)",self.in_temp)
        f1.addRow("내부 습도 (실측)",self.in_hum)
        ll.addLayout(f1)
        info=QLabel("온습도계로 측정한 값을 입력하세요. 측정 위치와 시점에 따라 결과가 달라질 수 있습니다.")
        info.setObjectName("mutedLabel"); info.setWordWrap(True); ll.addWidget(info)

        right=QFrame(); right.setObjectName("gearPanel")
        rl=QVBoxLayout(right); rl.setContentsMargins(16,14,16,14); rl.setSpacing(10)
        rtitle=QLabel("텐트 및 사용 조건"); rtitle.setObjectName("panelTitle"); rl.addWidget(rtitle)
        f2=QFormLayout()
        self.people=QComboBox(); self.people.addItems([str(i) for i in range(1,9)])
        self.people.setCurrentText("1")
        self.tent=QComboBox(); self.tent.addItems(["더블월","싱글월"])
        self.ventilation=QComboBox(); self.ventilation.addItems(["환기 불량","보통","양호"])
        f2.addRow("사용 인원",self.people)
        f2.addRow("텐트 형태",self.tent)
        f2.addRow("환기 정도",self.ventilation)
        rl.addLayout(f2)
        note=QLabel("환기 상태는 사용자가 판단한 전체적인 공기 흐름 기준입니다.")
        note.setObjectName("mutedLabel"); note.setWordWrap(True); rl.addWidget(note)
        rl.addStretch(1)

        split.addWidget(left); split.addWidget(right); split.setSizes([1,1])
        outer.addWidget(split,1)
        bottom=QHBoxLayout(); bottom.addStretch(1)
        self.run_btn=QPushButton("결로 위험 분석하기"); self.run_btn.setObjectName("primaryButton")
        self.run_btn.clicked.connect(self.analyze)
        bottom.addWidget(self.run_btn); outer.addLayout(bottom)

    def make_spin(self,lo,hi,val,suffix):
        w=VerticalArrowDoubleSpinBox(); w.setRange(lo,hi); w.setDecimals(1); w.setValue(val); w.setSuffix(suffix)
        return w

    @staticmethod
    def dew_point(temp, humidity):
        # Magnus approximation over liquid water; reference calculation only.
        if humidity <= 0:
            return None
        a,b=17.62,243.12
        gamma=math.log(humidity/100.0)+(a*temp)/(b+temp)
        return (b*gamma)/(a-gamma)

    def analyze(self):
        ti=self.in_temp.value(); hi=self.in_hum.value()
        to=self.out_temp.value(); ho=self.out_hum.value()
        if hi <= 0 or ho <= 0:
            QMessageBox.information(self,"습도값 확인","습도는 0%보다 크게 입력해 주세요.")
            return
        inside_dp=self.dew_point(ti,hi)
        outside_dp=self.dew_point(to,ho)
        people=int(self.people.currentText())
        vent=self.ventilation.currentText()
        tent=self.tent.currentText()

        # Transparent heuristic, not a physical prediction of fabric surface temperature.
        risk=0
        reasons=[]
        if inside_dp >= to: risk += 2; reasons.append("내부 이슬점이 외부 기온보다 높음")
        if hi >= 75: risk += 2; reasons.append("내부 습도가 높음")
        elif hi >= 60: risk += 1; reasons.append("내부 습도가 다소 높음")
        if people >= 2: risk += min(2, people-1); reasons.append(f"사용 인원 {people}명에 따른 수증기 발생")
        if tent=="싱글월": risk += 1; reasons.append("싱글월 텐트 구조")
        if vent=="환기 불량": risk += 2; reasons.append("환기 불량")
        elif vent=="보통": risk += 1; reasons.append("환기 상태 보통")
        if risk >= 5: level="높음"
        elif risk >= 3: level="중간"
        else: level="낮음"
        if not reasons: reasons=["입력 조건에서 상대적으로 큰 위험 요인이 적음"]

        dlg=QDialog(self); dlg.setWindowTitle("결로 분석 결과"); dlg.setMinimumWidth(540)
        lay=QVBoxLayout(dlg)
        tag=QLabel("CONDENSATION CHECK"); tag.setObjectName("eyebrow")
        heading=QLabel(f"결로 위험도: {level}"); heading.setObjectName("detailTitle")
        summary=QLabel("입력한 조건을 바탕으로 한 참고 판정입니다. 실제 결로 발생 여부를 확정하지 않습니다.")
        summary.setObjectName("moduleDesc"); summary.setWordWrap(True)
        values=QLabel(
            f"내부 이슬점: {inside_dp:.1f} °C\n"
            f"외부 이슬점: {outside_dp:.1f} °C\n"
            f"내부 측정값: {ti:.1f} °C / {hi:.0f}%\n"
            f"외부 측정값: {to:.1f} °C / {ho:.0f}%\n"
            f"텐트: {tent} · 인원: {people}명 · 환기: {vent}"
        )
        values.setObjectName("detailValue")
        reason_title=QLabel("위험 요인"); reason_title.setObjectName("panelTitle")
        reason_text=QLabel(" · ".join(reasons)); reason_text.setWordWrap(True)
        tips=[]
        if vent!="양호": tips.append("가능한 범위에서 환기구를 열어 공기 흐름을 확보하세요.")
        tips.append("젖은 의류와 장비는 침실 공간과 분리하세요.")
        tips.append("텐트 내벽에 맺힌 물기는 침낭과 장비에 닿지 않도록 닦아내세요.")
        if people>=2: tips.append("인원이 많을수록 수증기 발생이 늘 수 있으니 환기에 더 신경 쓰세요.")
        tips_title=QLabel("결로 예방 팁"); tips_title.setObjectName("panelTitle")
        tips_text=QLabel(" · ".join(tips)); tips_text.setWordWrap(True)
        limitation=QLabel(
            "참고: 이슬점은 Magnus 근사식으로 계산했습니다. 텐트 원단의 실제 표면 온도, "
            "열교, 공기 흐름, 원단 코팅과 외부 복사냉각은 계산하지 않으므로 이 결과는 "
            "결로 발생을 보장하거나 배제하지 않습니다."
        )
        limitation.setObjectName("mutedLabel"); limitation.setWordWrap(True)
        close=QPushButton("닫기"); close.clicked.connect(dlg.accept)
        lay.addWidget(tag); lay.addWidget(heading); lay.addWidget(summary)
        lay.addWidget(values); lay.addWidget(reason_title); lay.addWidget(reason_text)
        lay.addWidget(tips_title); lay.addWidget(tips_text); lay.addWidget(limitation); lay.addWidget(close)
        dlg.exec()



class WeatherCrosscheck(QWidget):
    """Hourly triple-check comparison across ECMWF, NOAA and DWD forecast models."""
    LOCATIONS = [
        ("선자령",37.721,128.735,1157,"백패킹 야영지"),
        ("육백마지기",37.458,128.469,1200,"백패킹 야영지"),
        ("굴업도",37.190,125.980,50,"백패킹 야영지"),
        ("비양도",33.405,126.230,100,"백패킹 야영지"),
        ("황매산",35.483,127.975,1100,"백패킹 야영지"),
        ("민주지산",36.050,127.850,1241,"백패킹 야영지"),
        ("태백산",37.096,128.915,1567,"백패킹 야영지"),
        ("대관령",37.677,128.718,832,"백패킹 야영지"),
        ("명지산",37.941,127.494,1267,"백패킹 야영지"),
        ("한라산 어리목",33.393,126.496,970,"백패킹 야영지"),
        ("난지캠핑장",37.571,126.876,20,"캠핑장"),
        ("노을캠핑장",37.572,126.874,80,"캠핑장"),
        ("중랑캠핑숲",37.606,127.109,40,"캠핑장"),
        ("자라섬 캠핑장",37.819,127.522,60,"캠핑장"),
        ("연곡해변 캠핑장",37.864,128.850,10,"캠핑장"),
        ("망상오토캠핑장",37.590,129.090,10,"캠핑장"),
        ("학암포 오토캠핑장",36.899,126.190,10,"캠핑장"),
        ("대천해수욕장 캠핑장",36.310,126.510,10,"캠핑장"),
        ("월악산 닷돈재 야영장",36.850,128.090,300,"캠핑장"),
        ("지리산 달궁 야영장",35.350,127.570,600,"캠핑장"),
    ]
    MODELS = [
        ("ECMWF IFS", "ecmwf_ifs025"),
        ("NOAA GFS", "gfs_seamless"),
        ("DWD ICON", "icon_seamless"),
    ]

    def __init__(self, save_path=None, parent=None):
        super().__init__(parent)
        self.save_path = Path(save_path) if save_path else None
        self.favorites = set()
        self.worker = None
        self.load_favorites()
        outer=QVBoxLayout(self); outer.setContentsMargins(26,26,28,24); outer.setSpacing(10)
        head=QHBoxLayout()
        titles=QVBoxLayout()
        eyebrow=QLabel("LAID-BACK CHECKER  /  MODULE"); eyebrow.setObjectName("eyebrow")
        title=QLabel("WEATHER CROSSCHECK"); title.setObjectName("moduleTitle")
        desc=QLabel("선택한 장소의 시간별 수치예보 모델을 비교합니다.")
        desc.setObjectName("moduleDesc")
        titles.addWidget(eyebrow); titles.addWidget(title); titles.addWidget(desc)
        head.addLayout(titles); head.addStretch(1)
        outer.addLayout(head)

        controls = QFrame()
        controls.setObjectName("gearPanel")
        control_layout = QVBoxLayout(controls)
        control_layout.setContentsMargins(14, 12, 14, 12)
        control_layout.setSpacing(9)

        self.place = QComboBox()
        for name, lat, lon, alt, kind in self.LOCATIONS:
            self.place.addItem(f"{name} · {kind}", (name, lat, lon, alt, kind))
        self.place.setMinimumWidth(180)
        self.date_pick = WholeFieldDateEdit()
        self.date_pick.setDisplayFormat("yyyy-MM-dd")
        today = QDate.currentDate()
        self.date_pick.setDate(today)
        self.date_pick.setMinimumDate(today)
        self.date_pick.setMaximumDate(today.addDays(15))
        self.date_pick.setToolTip("오늘부터 15일 이내의 예보 날짜를 선택할 수 있습니다.")
        self.date_pick.setMinimumWidth(126)
        self.fav = QPushButton("☆ 즐겨찾기")
        self.fav.setObjectName("secondaryButton")

        self.model_pick = QComboBox()
        self.model_pick.addItem("유럽 · ECMWF", "ECMWF IFS")
        self.model_pick.addItem("미국 · NOAA", "NOAA GFS")
        self.model_pick.addItem("독일 · DWD", "DWD ICON")
        self.model_pick.setMinimumWidth(150)
        self.model_pick.setToolTip("기본 예보 화면에 표시할 모델을 선택합니다.")
        self.model_pick.currentIndexChanged.connect(self.render_cached_forecast)

        self.triple_btn = QPushButton("트리플 체킹")
        self.triple_btn.setObjectName("secondaryButton")
        self.triple_btn.setCheckable(True)
        self.triple_btn.setToolTip("불러온 3개 모델 자료를 간소 비교 화면으로 전환합니다. 추가 API를 호출하지 않습니다.")
        self.triple_mode = False
        self.cached_results = None
        self.cached_indexes = None
        self.cached_times = None
        self.cached_requested_name = ""
        self.cached_start = None
        self.cached_end = None
        self.triple_btn.toggled.connect(self.set_triple_mode)
        self.fetch = QPushButton("예보 불러오기")
        self.fetch.setObjectName("primaryButton")
        self.fetch.clicked.connect(self.load_forecast)

        row1 = QHBoxLayout()
        row1.setSpacing(8)
        row1.addWidget(QLabel("장소"))
        row1.addWidget(self.place, 1)
        row1.addWidget(QLabel("날짜"))
        row1.addWidget(self.date_pick)
        row1.addWidget(self.fav)
        control_layout.addLayout(row1)

        row2 = QHBoxLayout()
        row2.setSpacing(8)
        row2.addWidget(QLabel("표시 모델"))
        row2.addWidget(self.model_pick)
        row2.addWidget(self.triple_btn)
        row2.addStretch(1)
        row2.addWidget(self.fetch)
        control_layout.addLayout(row2)
        outer.addWidget(controls)

        self.status=QLabel("장소를 선택하고 예보 불러오기를 눌러주세요.")
        self.status.setObjectName("mutedLabel"); outer.addWidget(self.status)
        self.table=QTableWidget(0,9)
        self.table.setHorizontalHeaderLabels(["시간","날씨","기온","풍속","돌풍","강수확률","강수량","습도","적설"])
        header_view = self.table.horizontalHeader()
        header_view.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        header_view.setDefaultSectionSize(112)
        header_view.setMinimumSectionSize(96)
        header_view.setStretchLastSection(False)
        self.table.setColumnWidth(0, 132)
        self.table.setColumnWidth(1, 124)
        self.table.verticalHeader().setDefaultSectionSize(38)
        self.table.setHorizontalScrollMode(QTableWidget.ScrollMode.ScrollPerPixel)
        self.table.setVerticalScrollMode(QTableWidget.ScrollMode.ScrollPerPixel)
        self.table.setAlternatingRowColors(True)
        self.table.setWordWrap(False)
        self.table.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.table.setTextElideMode(Qt.TextElideMode.ElideNone)
        self.table.setObjectName("weatherTable")
        self.table.setStyleSheet("QTableWidget#weatherTable { gridline-color: #343b34; } QHeaderView::section { padding: 7px 5px; font-size: 10px; font-weight: 600; } QTableWidget::item { padding: 4px 5px; }")
        outer.addWidget(self.table,1)

        self.source=QLabel("자료 출처: Open-Meteo · ECMWF / NOAA / DWD 모델별 자료. CC BY 4.0.")
        self.source.setObjectName("mutedLabel"); outer.addWidget(self.source)
        self.place.currentIndexChanged.connect(self.update_favorite_button)
        self.fav.clicked.connect(self.toggle_favorite)
        self.update_favorite_button()

    def set_triple_mode(self, enabled):
        # View-only toggle: never starts a worker or makes a network request.
        if enabled and (not self.cached_results or not self.cached_times):
            self.triple_btn.blockSignals(True)
            self.triple_btn.setChecked(False)
            self.triple_btn.blockSignals(False)
            self.status.setText("먼저 '예보 불러오기'를 눌러 3개 모델의 자료를 받아주세요.")
            return
        self.triple_mode = bool(enabled)
        self.triple_btn.setText("기본 보기" if self.triple_mode else "트리플 체킹")
        self.model_pick.setEnabled(not self.triple_mode)
        self.render_cached_forecast()

    def load_favorites(self):
        if not self.save_path:
            return
        try:
            data=json.loads(self.save_path.read_text(encoding="utf-8")) if self.save_path.exists() else {}
            favorites=data.get("weather_favorites", []) if isinstance(data,dict) else []
            self.favorites={x for x in favorites if isinstance(x,str)} if isinstance(favorites,list) else set()
        except Exception:
            self.favorites=set()

    def save_favorites(self):
        if not self.save_path:
            return
        data={}
        try:
            if self.save_path.exists(): data=json.loads(self.save_path.read_text(encoding="utf-8"))
        except Exception: data={}
        if not isinstance(data, dict):
            data={}
        data["weather_favorites"]=sorted(self.favorites)
        self.save_path.parent.mkdir(parents=True,exist_ok=True)
        temp_path=self.save_path.with_suffix(self.save_path.suffix + ".tmp")
        temp_path.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf-8")
        temp_path.replace(self.save_path)

    def update_favorite_button(self):
        if not hasattr(self,"fav") or not self.place.currentData(): return
        name=self.place.currentData()[0]
        self.fav.setText("★ 즐겨찾기 해제" if name in self.favorites else "☆ 즐겨찾기 추가")

    def toggle_favorite(self):
        name=self.place.currentData()[0]
        if name in self.favorites: self.favorites.remove(name)
        else: self.favorites.add(name)
        self.save_favorites()
        self.update_favorite_button()

    def load_forecast(self):
        if self.triple_btn.isChecked():
            self.triple_btn.setChecked(False)
        self._start_forecast()

    def _start_forecast(self):
        from PySide6.QtCore import QThread, Signal
        from urllib.parse import urlencode
        import urllib.request, json as _json
        loc=self.place.currentData()
        name,lat,lon,alt,kind=loc
        selected_date=self.date_pick.date().toString("yyyy-MM-dd")
        if self.worker is not None and self.worker.isRunning():
            return
        self.fetch.setEnabled(False)
        self.status.setText(f"{name} 예보를 가져오는 중…")
        class Worker(QThread):
            done=Signal(object, str, str, str)
            def run(worker_self):
                result={}
                errors=[]
                for label,model in self.MODELS:
                    params={
                        "latitude":lat,"longitude":lon,"elevation":alt,
                        "hourly":"temperature_2m,wind_speed_10m,wind_gusts_10m,precipitation_probability,precipitation,relative_humidity_2m,snowfall,weather_code",
                        "forecast_days":16,"timezone":"Asia/Seoul","wind_speed_unit":"ms",
                        "models":model
                    }
                    url="https://api.open-meteo.com/v1/forecast?"+urlencode(params)
                    try:
                        req=urllib.request.Request(url,headers={"User-Agent":"Laid-back-Checker/0.1"})
                        with urllib.request.urlopen(req,timeout=25) as resp:
                            result[label]=_json.loads(resp.read().decode("utf-8"))
                    except Exception as e:
                        errors.append(f"{label}: {e}")
                worker_self.done.emit(result,"; ".join(errors),name,selected_date)
        self.worker=Worker(self)
        self.worker.done.connect(self.show_forecast)
        self.worker.start()

    def show_forecast(self, results, errors, requested_name, selected_date):
        self.fetch.setEnabled(True)
        if not results:
            self.status.setText("예보를 가져오지 못했습니다. 인터넷 연결을 확인해 주세요. " + errors)
            return
        model_indexes, valid_results = {}, {}
        for model, data in results.items():
            if not isinstance(data, dict):
                continue
            hourly = data.get("hourly")
            if not isinstance(hourly, dict) or not isinstance(hourly.get("time"), list):
                continue
            valid_results[model] = data
            model_indexes[model] = {stamp: i for i, stamp in enumerate(hourly["time"]) if isinstance(stamp, str)}
        if not valid_results:
            self.status.setText("모델 응답 형식이 올바르지 않습니다. " + errors)
            return
        from datetime import datetime, timedelta
        start = datetime.fromisoformat(selected_date).replace(hour=4, minute=0, second=0, microsecond=0)
        end = start + timedelta(days=1)
        stamps = sorted({stamp for lookup in model_indexes.values() for stamp in lookup
                         if start <= datetime.fromisoformat(stamp) < end})
        if not stamps:
            self.status.setText("요청한 시간 범위의 예보 데이터가 없습니다.")
            return
        self.cached_results, self.cached_indexes, self.cached_times = valid_results, model_indexes, stamps
        self.cached_requested_name, self.cached_start, self.cached_end = requested_name, start, end
        self.render_cached_forecast()

    def _weather_summary(self, stamp, models=None):
        """Return a compact icon/label from the selected model(s)."""
        model_categories = []
        models = list(models) if models is not None else list(self.cached_results or {})
        priority = {"맑음": 0, "흐림": 1, "비": 2, "눈": 3, "천둥": 4}
        icons = {"맑음": "☀", "흐림": "☁", "비": "☂", "눈": "❄", "천둥": "⚡"}
        snow_codes = {71, 73, 75, 77, 85, 86}
        rain_codes = {51, 53, 55, 56, 57, 61, 63, 65, 66, 67, 80, 81, 82}
        thunder_codes = {95, 96, 97, 99}

        for model in models:
            data = self.cached_results.get(model, {})
            hourly = data.get("hourly", {})
            idx = self.cached_indexes.get(model, {}).get(stamp)
            if idx is None:
                continue

            def value(key):
                values = hourly.get(key, [])
                return values[idx] if isinstance(values, list) and idx < len(values) else None

            code = value("weather_code")
            snow = value("snowfall")
            amount = value("precipitation")
            probability = value("precipitation_probability")
            category = None

            if isinstance(code, (int, float)):
                code = int(code)
                if code in thunder_codes:
                    category = "천둥"
                elif code in snow_codes or (isinstance(snow, (int, float)) and snow > 0):
                    category = "눈"
                elif code in rain_codes:
                    category = "비"
                elif code in (0, 1):
                    category = "맑음"
                elif code in (2, 3, 45, 48):
                    category = "흐림"

            if category is None:
                if isinstance(snow, (int, float)) and snow > 0:
                    category = "눈"
                elif isinstance(amount, (int, float)) and amount > 0:
                    category = "비"
                elif isinstance(probability, (int, float)) and probability >= 60:
                    category = "비"
            if category:
                model_categories.append(category)

        if not model_categories:
            category = "흐림"
        else:
            counts = {}
            for category_item in model_categories:
                counts[category_item] = counts.get(category_item, 0) + 1
            category = max(counts, key=lambda name: (counts[name], priority.get(name, 0)))
        return f"{icons[category]} {category}"

    def render_cached_forecast(self, *_):
        if not self.cached_results or not self.cached_times:
            return

        from datetime import datetime

        results = self.cached_results
        indexes = self.cached_indexes
        stamps = self.cached_times
        model_order = ["ECMWF IFS", "NOAA GFS", "DWD ICON"]
        available_models = [model for model in model_order if model in results]
        model_labels = {"ECMWF IFS": "ECMWF", "NOAA GFS": "NOAA", "DWD ICON": "DWD"}
        fields = [
            ("temperature_2m", "기온", "°C"),
            ("wind_speed_10m", "풍속", "m/s"),
            ("wind_gusts_10m", "돌풍", "m/s"),
            ("precipitation_probability", "강수확률", "%"),
            ("precipitation", "강수량", "mm"),
            ("relative_humidity_2m", "습도", "%"),
            ("snowfall", "적설", "cm"),
        ]

        if self.triple_mode:
            models = available_models
        else:
            selected = self.model_pick.currentData()
            if selected not in available_models:
                selected = available_models[0]
                idx = self.model_pick.findData(selected)
                if idx >= 0:
                    self.model_pick.blockSignals(True)
                    self.model_pick.setCurrentIndex(idx)
                    self.model_pick.blockSignals(False)
            models = [selected]

        headers = ["시간", "날씨"] + [f"{label} ({unit})" for _, label, unit in fields]
        self.table.setUpdatesEnabled(False)
        self.table.clearContents()
        self.table.setColumnCount(len(headers))
        self.table.setHorizontalHeaderLabels(headers)
        self.table.setRowCount(len(stamps))

        for row, stamp in enumerate(stamps):
            dt = datetime.fromisoformat(stamp)
            self.table.setItem(row, 0, QTableWidgetItem(dt.strftime("%m/%d  %H:%M")))
            weather_item = QTableWidgetItem(self._weather_summary(stamp, models))
            weather_item.setToolTip("선택된 모델" if not self.triple_mode else "유럽·미국·독일 모델의 날씨 코드를 종합한 참고 표시입니다.")
            self.table.setItem(row, 1, weather_item)

            for col, (key, label, unit) in enumerate(fields, start=2):
                values_for_models = []
                for model in models:
                    hourly = results.get(model, {}).get("hourly", {})
                    idx = indexes.get(model, {}).get(stamp)
                    values = hourly.get(key, [])
                    value = values[idx] if isinstance(values, list) and idx is not None and idx < len(values) else None
                    values_for_models.append((model, value))

                if self.triple_mode:
                    lines = []
                    tips = []
                    for model, value in values_for_models:
                        short = model_labels.get(model, model)
                        if isinstance(value, (int, float)):
                            rendered = f"{value:.2f}" if key == "precipitation" else f"{value:.1f}"
                            lines.append(f"{short}  {rendered}")
                            tips.append(f"{model}: {rendered} {unit}")
                        else:
                            lines.append(f"{short}  —")
                            tips.append(f"{model}: 자료 없음")
                    item = QTableWidgetItem("\n".join(lines))
                    item.setToolTip("\n".join(tips))
                    item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                else:
                    model, value = values_for_models[0]
                    if isinstance(value, (int, float)):
                        rendered = f"{value:.2f}" if key == "precipitation" else f"{value:.1f}"
                        text = rendered
                        tip = f"{model}: {rendered} {unit}"
                    else:
                        text = "—"
                        tip = f"{model}: 자료 없음"
                    item = QTableWidgetItem(text)
                    item.setToolTip(tip)
                    item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.table.setItem(row, col, item)

            self.table.setRowHeight(row, 82 if self.triple_mode else 46)

        header = self.table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        header.setMinimumSectionSize(108)
        header.setDefaultSectionSize(138 if self.triple_mode else 128)
        header.setStretchLastSection(False)
        self.table.setColumnWidth(0, 132)
        self.table.setColumnWidth(1, 124)
        for col in range(2, len(headers)):
            self.table.setColumnWidth(col, 154 if self.triple_mode else 146)

        self.table.verticalHeader().setVisible(False)
        self.table.setHorizontalScrollMode(QTableWidget.ScrollMode.ScrollPerPixel)
        self.table.setVerticalScrollMode(QTableWidget.ScrollMode.ScrollPerPixel)
        self.table.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.table.setWordWrap(self.triple_mode)
        self.table.setTextElideMode(Qt.TextElideMode.ElideNone)
        self.table.setAlternatingRowColors(True)
        self.table.setShowGrid(False)
        self.table.setStyleSheet("""
            QTableWidget#weatherTable {
                background:#1b211c; color:#e5e8de; border:1px solid #354036;
                border-radius:12px; gridline-color:transparent;
                selection-background-color:#394a38; font-size:12px;
            }
            QHeaderView::section {
                background:#283229; color:#bfc9b8; padding:12px 8px;
                border:0; border-bottom:1px solid #455044;
                font-size:12px; font-weight:600;
            }
            QTableWidget::item { padding:8px 7px; border-bottom:1px solid #303a31; }
        """)
        self.table.setUpdatesEnabled(True)

        models_text = "3개 모델 트리플 체킹" if self.triple_mode else f"{model_labels.get(models[0], models[0])} 단일 모델"
        self.status.setText(
            f"{self.cached_requested_name} · {models_text} · "
            f"{self.cached_start:%Y-%m-%d} 04:00 ~ {self.cached_end:%m-%d} 04:00"
        )
        if self.triple_mode:
            self.source.setText(
                "각 수치 칸에 유럽 ECMWF · 미국 NOAA · 독일 DWD 순서로 표시합니다. "
                "이미 불러온 응답만 사용하며 트리플 체킹 전환 시 추가 API를 호출하지 않습니다. · Open-Meteo · CC BY 4.0"
            )
        else:
            self.source.setText(
                f"현재 표시: {model_labels.get(models[0], models[0])} 단일 모델. "
                "트리플 체킹을 누르면 불러온 세 모델을 추가 API 없이 비교합니다. · Open-Meteo · CC BY 4.0"
            )


class RestrictionMap(QWidget):
    """Lightweight offline map with a simple annotation toolset."""
    def __init__(self, parent=None):
        super().__init__(parent)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(26, 26, 28, 24)
        outer.setSpacing(10)

        eyebrow = QLabel("LAID-BACK CHECKER  /  MAP")
        eyebrow.setObjectName("eyebrow")
        title = QLabel("야영 제한 지도")
        title.setObjectName("moduleTitle")
        desc = QLabel("오프라인 지도에 개인 메모를 표시합니다.")
        desc.setObjectName("moduleDesc")
        outer.addWidget(eyebrow)
        outer.addWidget(title)
        outer.addWidget(desc)

        body = QHBoxLayout()
        body.setSpacing(14)

        map_column = QVBoxLayout()
        map_column.setSpacing(8)
        toolbar = QHBoxLayout()
        toolbar.setSpacing(6)

        self.paint_btn = QPushButton("표시")
        self.erase_btn = QPushButton("지우개")
        self.clear_btn = QPushButton("전체 지우기")
        self.paint_btn.setObjectName("primaryButton")
        self.erase_btn.setObjectName("secondaryButton")
        self.clear_btn.setObjectName("secondaryButton")
        for button in (self.paint_btn, self.erase_btn, self.clear_btn):
            button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.paint_btn.clicked.connect(lambda: self.map_view.set_tool("paint"))
        self.erase_btn.clicked.connect(lambda: self.map_view.set_tool("erase"))
        self.clear_btn.clicked.connect(self.clear_paint)
        toolbar.addWidget(self.paint_btn)
        toolbar.addWidget(self.erase_btn)
        toolbar.addWidget(self.clear_btn)
        toolbar.addStretch(1)
        map_column.addLayout(toolbar)

        self.map_view = KoreaMapCanvas()
        self.map_view.toolChanged.connect(self.update_tool_buttons)
        map_column.addWidget(self.map_view, 1)
        body.addLayout(map_column, 1)

        side = QFrame()
        side.setObjectName("gearPanel")
        side.setMinimumWidth(230)
        side.setMaximumWidth(285)
        sl = QVBoxLayout(side)
        sl.setContentsMargins(16, 16, 16, 14)
        sl.setSpacing(12)

        legend_title = QLabel("표시 안내")
        legend_title.setObjectName("panelTitle")
        sl.addWidget(legend_title)
        sl.addWidget(self.legend_row("#858B86", "행정구역 경계", "SGIS 시군구 경계 기반 오프라인 지도"))
        sl.addWidget(self.legend_row("#D94A45", "개인 표시", "직접 칠한 영역 · 고정 투명도"))
        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine)
        line.setObjectName("separator")
        sl.addWidget(line)

        note_title = QLabel("안내")
        note_title.setObjectName("panelTitle")
        sl.addWidget(note_title)
        note = QLabel(
            "빨간색 표시는 개인 메모입니다. 법적 야영 금지 구역을 자동 판정하지 않습니다. "
            "표시가 없다고 야영이 허용된다는 뜻은 아니므로 현장 안내와 공식 고시를 확인하세요."
        )
        note.setWordWrap(True)
        note.setObjectName("mutedLabel")
        sl.addWidget(note)

        self.sources_toggle = QToolButton()
        self.sources_toggle.setObjectName("sectionToggle")
        self.sources_toggle.setText("공식 자료 확인")
        self.sources_toggle.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.sources_toggle.setArrowType(Qt.ArrowType.RightArrow)
        self.sources_toggle.setCheckable(True)
        sl.addWidget(self.sources_toggle)

        self.sources_panel = QWidget()
        sources_layout = QVBoxLayout(self.sources_panel)
        sources_layout.setContentsMargins(0, 0, 0, 0)
        sources_layout.setSpacing(5)
        for label, url in [
            ("SGIS 행정경계", "https://www.data.go.kr/data/15129688/fileData.do"),
            ("국립공원 경계", "https://www.data.go.kr/data/15017313/fileData.do"),
            ("산림공간정보", "https://map.forest.go.kr/"),
        ]:
            button = QPushButton(label)
            button.setObjectName("linkButton")
            button.clicked.connect(lambda checked=False, target=url: QDesktopServices.openUrl(QUrl(target)))
            sources_layout.addWidget(button)
        self.sources_panel.setVisible(False)
        self.sources_toggle.toggled.connect(self._toggle_sources)
        sl.addWidget(self.sources_panel)
        sl.addStretch(1)

        body.addWidget(side)
        outer.addLayout(body, 1)

    def _toggle_sources(self, checked):
        self.sources_panel.setVisible(checked)
        self.sources_toggle.setArrowType(Qt.ArrowType.DownArrow if checked else Qt.ArrowType.RightArrow)

    def update_tool_buttons(self, tool):
        self.paint_btn.setObjectName("primaryButton" if tool == "paint" else "secondaryButton")
        self.erase_btn.setObjectName("primaryButton" if tool == "erase" else "secondaryButton")
        for button in (self.paint_btn, self.erase_btn):
            button.style().unpolish(button)
            button.style().polish(button)

    def clear_paint(self):
        answer = QMessageBox.question(
            self, "표시 지우기", "지도에 직접 표시한 내용을 모두 지울까요?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        if answer == QMessageBox.StandardButton.Yes:
            self.map_view.clear_strokes()

    @staticmethod
    def legend_row(color, title, sub):
        row = QHBoxLayout()
        swatch = QLabel()
        swatch.setFixedSize(12, 12)
        swatch.setStyleSheet(f"background:{color}; border-radius:3px;")
        texts = QVBoxLayout()
        heading = QLabel(title)
        heading.setObjectName("panelTitle")
        description = QLabel(sub)
        description.setWordWrap(True)
        description.setObjectName("mutedLabel")
        texts.addWidget(heading)
        texts.addWidget(description)
        row.addWidget(swatch, alignment=Qt.AlignmentFlag.AlignTop)
        row.addLayout(texts, 1)
        wrapper = QWidget()
        wrapper.setLayout(row)
        return wrapper


class KoreaMapCanvas(QWidget):
    """Static raster map plus a separate user-annotation overlay."""
    toolChanged = Signal(str)
    OVERLAY_OPACITY = 0.54

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(360, 380)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setCursor(Qt.CursorShape.CrossCursor)
        self.setMouseTracking(False)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, False)
        self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent, True)

        self.tool = "paint"
        self.brush_px = 20
        self.strokes = []
        self.active_stroke = None
        self.base_cache = QPixmap()
        self.overlay = QImage()
        self._cache_size = None
        # Load through QImage and normalize to true-colour formats. Some Windows/Qt
        # builds fail to display indexed-palette PNGs through QPixmap directly.
        base_image = QImage(str(resource_path("assets/korea_map_base.png")))
        mask_image = QImage(str(resource_path("assets/korea_map_mask.png")))
        self.map_source = (
            QPixmap.fromImage(base_image.convertToFormat(QImage.Format.Format_ARGB32))
            if not base_image.isNull() else QPixmap()
        )
        self.mask_source = (
            QPixmap.fromImage(mask_image.convertToFormat(QImage.Format.Format_ARGB32))
            if not mask_image.isNull() else QPixmap()
        )
        self.map_load_ok = not self.map_source.isNull()
        self.mask_cache = QImage()

        app_dir = Path(QStandardPaths.writableLocation(
            QStandardPaths.StandardLocation.AppLocalDataLocation
        ))
        app_dir.mkdir(parents=True, exist_ok=True)
        self.stroke_path = app_dir / "map_paint.json"
        self.load_strokes()

    def set_tool(self, tool):
        self.tool = "erase" if tool == "erase" else "paint"
        self.setCursor(
            Qt.CursorShape.PointingHandCursor if self.tool == "erase"
            else Qt.CursorShape.CrossCursor
        )
        self.toolChanged.emit(self.tool)

    def load_strokes(self):
        try:
            if self.stroke_path.exists():
                data = json.loads(self.stroke_path.read_text(encoding="utf-8"))
                if isinstance(data, list):
                    self.strokes = [
                        x for x in data
                        if isinstance(x, dict)
                        and x.get("mode") in ("paint", "erase")
                        and isinstance(x.get("points"), list)
                        and len(x.get("points", [])) > 0
                    ]
        except Exception:
            self.strokes = []

    def save_strokes(self):
        try:
            self.stroke_path.parent.mkdir(parents=True, exist_ok=True)
            temp = self.stroke_path.with_suffix(".tmp")
            temp.write_text(json.dumps(self.strokes, ensure_ascii=False, separators=(",", ":")),
                            encoding="utf-8")
            temp.replace(self.stroke_path)
        except Exception:
            pass

    def clear_strokes(self):
        self.strokes = []
        self.active_stroke = None
        self.ensure_cache(force=True)
        self.save_strokes()
        self.update()

    def map_rect(self):
        margin_x, margin_top, margin_bottom = 18, 12, 30
        available_w = max(1, self.width() - margin_x * 2)
        available_h = max(1, self.height() - margin_top - margin_bottom)
        ratio = self.map_source.width() / max(1, self.map_source.height())
        draw_w = min(available_w, available_h * ratio)
        draw_h = draw_w / ratio
        if draw_h > available_h:
            draw_h = available_h
            draw_w = draw_h * ratio
        ox = (self.width() - draw_w) / 2
        oy = margin_top + (available_h - draw_h) / 2
        return ox, oy, draw_w, draw_h

    def widget_to_norm(self, point):
        ox, oy, draw_w, draw_h = self.map_rect()
        if draw_w <= 0 or draw_h <= 0:
            return None
        x = (point.x() - ox) / draw_w
        y = (point.y() - oy) / draw_h
        if x < 0 or x > 1 or y < 0 or y > 1:
            return None
        return [round(x, 5), round(y, 5)]

    def draw_base_map(self):
        self.base_cache = QPixmap(self.size())
        self.base_cache.fill(QColor("#171d18"))
        painter = QPainter(self.base_cache)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        if not self.map_source.isNull():
            ox, oy, draw_w, draw_h = self.map_rect()
            target = QRectF(ox, oy, draw_w, draw_h)
            painter.drawPixmap(target, self.map_source, QRectF(self.map_source.rect()))
        else:
            painter.setPen(QColor("#d7a18c"))
            painter.setFont(QFont("Malgun Gothic", 11))
            painter.drawText(
                self.rect(), Qt.AlignmentFlag.AlignCenter,
                "지도 이미지 파일을 불러오지 못했습니다.\\nassets/korea_map_base.png 위치를 확인하세요."
            )
        painter.setPen(QColor("#879181"))
        painter.setFont(QFont("Malgun Gothic", 8))
        painter.drawText(
            self.rect().adjusted(0, 0, 0, -7),
            Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignBottom,
            "국가데이터처 SGIS · 2025년 2분기 시군구 경계"
        )
        painter.end()

    def stroke_to_overlay(self, painter, stroke, previous=None, current=None):
        points = stroke.get("points", [])
        if current is not None:
            points = [previous, current] if previous is not None else [current]
        if not points:
            return
        ox, oy, draw_w, draw_h = self.map_rect()
        width = max(2.0, float(stroke.get("width", 0.018)) * draw_w)
        # Store strokes as fully opaque shapes. Opacity is applied once at display time,
        # so overlapping strokes never become darker or more opaque.
        pen = QPen(QColor(217, 74, 69, 255), width, Qt.PenStyle.SolidLine,
                   Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)
        if stroke.get("mode") == "erase":
            painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_DestinationOut)
        else:
            painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)
        if len(points) == 1:
            x, y = points[0]
            painter.drawPoint(round(ox + x * draw_w), round(oy + y * draw_h))
        else:
            for first, second in zip(points, points[1:]):
                painter.drawLine(
                    round(ox + first[0] * draw_w), round(oy + first[1] * draw_h),
                    round(ox + second[0] * draw_w), round(oy + second[1] * draw_h)
                )

    def draw_mask_cache(self):
        self.mask_cache = QImage(self.size(), QImage.Format.Format_ARGB32_Premultiplied)
        self.mask_cache.fill(Qt.GlobalColor.transparent)
        if self.mask_source.isNull():
            return
        ox, oy, draw_w, draw_h = self.map_rect()
        painter = QPainter(self.mask_cache)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        target = QRectF(ox, oy, draw_w, draw_h)
        painter.drawPixmap(target, self.mask_source, QRectF(self.mask_source.rect()))
        painter.end()

    def apply_land_mask(self, rect=None):
        if self.mask_cache.isNull():
            return
        painter = QPainter(self.overlay)
        painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_DestinationIn)
        if rect is not None:
            painter.setClipRect(rect)
        painter.drawImage(0, 0, self.mask_cache)
        painter.end()

    def rebuild_overlay(self):
        self.overlay = QImage(self.size(), QImage.Format.Format_ARGB32_Premultiplied)
        self.overlay.fill(Qt.GlobalColor.transparent)
        painter = QPainter(self.overlay)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        for stroke in self.strokes:
            self.stroke_to_overlay(painter, stroke)
        painter.end()
        self.apply_land_mask()

    def ensure_cache(self, force=False):
        current = (self.width(), self.height())
        if force or self._cache_size != current or self.base_cache.isNull():
            self._cache_size = current
            self.draw_base_map()
            self.draw_mask_cache()
            self.rebuild_overlay()

    def paintEvent(self, event):
        self.ensure_cache()
        painter = QPainter(self)
        painter.drawPixmap(0, 0, self.base_cache)
        painter.setOpacity(self.OVERLAY_OPACITY)
        painter.drawImage(0, 0, self.overlay)
        painter.end()

    def resizeEvent(self, event):
        self._cache_size = None
        super().resizeEvent(event)
        self.ensure_cache(force=True)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            pos = self.widget_to_norm(event.position())
            if pos is not None:
                self.ensure_cache()
                self.active_stroke = {
                    "mode": self.tool,
                    "width": round(self.brush_px / max(1, self.map_rect()[2]), 6),
                    "points": [pos],
                }
                painter = QPainter(self.overlay)
                painter.setRenderHint(QPainter.RenderHint.Antialiasing)
                self.stroke_to_overlay(painter, self.active_stroke)
                painter.end()
                radius = max(4, self.brush_px // 2 + 3)
                ox, oy, draw_w, draw_h = self.map_rect()
                rect = QRectF(
                    pos[0] * draw_w + ox - radius,
                    pos[1] * draw_h + oy - radius,
                    radius * 2,
                    radius * 2
                ).toAlignedRect()
                self.apply_land_mask(rect)
                self.update(rect)
                event.accept()
                return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self.active_stroke and (event.buttons() & Qt.MouseButton.LeftButton):
            pos = self.widget_to_norm(event.position())
            if pos is not None:
                previous = self.active_stroke["points"][-1]
                ox, oy, draw_w, draw_h = self.map_rect()
                # Skip sub-pixel samples to keep event work and saved JSON compact.
                dx = (pos[0] - previous[0]) * draw_w
                dy = (pos[1] - previous[1]) * draw_h
                if dx * dx + dy * dy < 4.0:
                    event.accept()
                    return
                self.active_stroke["points"].append(pos)
                painter = QPainter(self.overlay)
                painter.setRenderHint(QPainter.RenderHint.Antialiasing)
                self.stroke_to_overlay(
                    painter, self.active_stroke, previous=previous, current=pos
                )
                painter.end()
                radius = max(4, self.brush_px // 2 + 3)
                rect = QRectF(
                    min(previous[0], pos[0]) * draw_w + ox - radius,
                    min(previous[1], pos[1]) * draw_h + oy - radius,
                    abs(previous[0] - pos[0]) * draw_w + radius * 2,
                    abs(previous[1] - pos[1]) * draw_h + radius * 2
                ).toAlignedRect()
                self.apply_land_mask(rect)
                self.update(rect)
                event.accept()
                return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self.active_stroke:
            self.strokes.append(self.active_stroke)
            self.active_stroke = None
            self.save_strokes()
            self.update()
            event.accept()
            return
        super().mouseReleaseEvent(event)




class CampingGuide(QWidget):
    """Three-category glossary for practical camping and equipment terminology."""
    CATEGORIES = {
        "캠핑 용어": [
            ("글램핑", "글래머러스 캠핑(glamorous camping)의 줄임말로, 침대·가구·냉난방·전기·수도 등 편의시설을 갖춘 숙박형 캠핑입니다. 장비를 직접 준비하지 않아도 즐길 수 있지만, 일반 캠핑보다 이용 요금이 높은 편입니다. 시설은 장소마다 다릅니다."),
            ("오캠", "오토캠핑의 줄임말입니다. 자동차로 캠핑 장소까지 이동하고, 차량으로 장비를 운반하는 캠핑 방식입니다."),
            ("모캠", "모터사이클 캠핑의 줄임말입니다. 오토바이에 장비를 싣고 캠핑장이나 허용된 야영 장소로 이동합니다. 도보 백패킹보다 많은 짐을 실을 수 있는 경우가 있지만, 적재 중량과 주행 안전을 고려해야 합니다."),
            ("솔캠", "솔로 캠핑의 줄임말로, 혼자 떠나는 캠핑을 말합니다. 장비 무게뿐 아니라 비상 연락, 기상 변화, 이동 경로도 미리 확인하는 것이 좋습니다."),
            ("미즈캠", "엄마들이 아이들과 함께 떠나는 캠핑을 가리키는 표현입니다. 보통 배우자 없이 엄마와 아이들끼리 캠핑하는 상황을 뜻합니다."),
            ("백패킹", "필요한 장비를 배낭에 모두 수납하고 도보로 이동해 야외에서 숙박하는 활동입니다. 무게와 부피를 줄이는 장비 구성이 중요합니다."),
            ("비박", "산행이나 트레킹 중 야외에서 밤을 보내는 것을 말합니다. 텐트 없이 숙영하는 상황을 가리키기도 하지만, 사용 맥락에 따라 간이 쉘터를 이용한 숙박까지 포함하기도 합니다. 사전 계획과 장소 규정, 기상·저체온 위험을 확인해야 합니다."),
            ("노지", "정식 캠핑장 시설이 없는 야외 장소를 뜻하는 캠핑 용어입니다. 모든 야외 장소에서 야영할 수 있는 것은 아니므로 사유지 여부와 출입·취사·야영 금지 규정을 먼저 확인해야 합니다."),
            ("사이트", "캠핑장에서 텐트와 장비를 설치하는 구역이나 자리입니다. 사이트 크기와 바닥 형태, 전기 사용 가능 여부 등을 예약 전에 확인하면 좋습니다."),
            ("차박", "자동차 안에서 잠을 자며 즐기는 캠핑입니다. 환기와 배기가스 유입 방지, 평탄한 주차 위치, 시동·난방 장치 사용에 주의해야 합니다."),
            ("피칭", "텐트나 타프 등의 장비를 펼쳐 설치하고 세팅하는 작업입니다. 보통 텐트를 설치하는 상황에서 많이 쓰며, 바람 방향과 지면 상태를 확인한 뒤 고정합니다."),
            ("펙다운", "팩(peg)을 지면에 박아 텐트나 타프의 스트링과 구조물을 고정하는 작업입니다. 지면과 팩 종류에 맞는 방법을 사용해야 합니다."),
            ("매너타임", "캠핑장에서 정한 야간 소음 자제 시간입니다. 시간은 캠핑장마다 다르므로 안내 규정을 확인하고, 대화·음악·차량 소음을 줄이는 것이 기본입니다."),
            ("불멍", "화로나 난로의 불꽃을 바라보며 쉬는 활동을 뜻하는 표현입니다. 불을 사용할 수 있는 지정 장소와 장비를 이용하고, 자리를 비울 때는 완전히 끄는 등 화재 예방이 필요합니다."),
            ("바닥공사", "텐트를 설치하기 전에 바닥을 정리하는 작업을 말합니다. 돌이나 나뭇가지를 치우고 평탄하게 만들며, 필요하면 그라운드시트와 매트로 습기·냉기를 줄입니다. 눈을 이용해 바람을 막는 경우에는 환기구를 막지 않도록 주의해야 합니다."),
            ("전세", "캠핑장에 다른 이용객이 거의 없어 마치 사이트 전체를 혼자 빌린 것 같다는 뜻의 속어입니다. '전세 캠핑'처럼 표현합니다."),
            ("테트리스", "차량이나 배낭에 많은 캠핑 장비를 빈틈없이 효율적으로 수납하는 일을 말합니다. 블록을 맞추는 게임 테트리스에 빗댄 표현입니다."),
            ("데크", "캠핑장 사이트 바닥을 나무판 등으로 만든 시설입니다. 흙바닥보다 지면의 진흙이나 벌레를 피하기 쉽지만, 일반 팩을 박을 수 없는 경우가 많아 데크 전용 팩이나 고정 방식을 사용해야 합니다."),
        ],
        "장비 용어": [
            ("그라운드 시트", "텐트를 설치하기 전에 바닥 아래에 까는 보호용 방수·방오 시트입니다. 텐트 바닥의 마찰과 오염을 줄이고 물이 스며드는 것을 어느 정도 막아 줍니다. 풋프린트(footprint)라고 부르는 제품도 있습니다. 텐트 바닥보다 바깥으로 많이 튀어나오면 빗물이 고일 수 있으니 크기를 맞춰 설치합니다."),
            ("펙", "텐트나 타프를 지면에 고정하는 전용 말뚝입니다. 일반 팩은 망치로 땅에 박고, 데크에서는 나사형 데크 팩이나 틈에 끼워 돌려 고정하는 오징어 팩 등을 사용합니다. 데크 구조와 캠핑장 규정에 맞는 제품을 선택해야 합니다."),
            ("돔 텐트", "폴대를 교차해 둥근 돔 형태로 세우는 텐트입니다. 자립성이 좋은 제품이 많지만, 설치 방식과 내풍성은 폴 구조와 제품 설계에 따라 다릅니다."),
            ("로우 체어", "좌면과 다리가 낮아 지면에 가깝게 앉는 의자입니다. 낮은 테이블과 함께 사용하기 좋습니다."),
            ("하이 체어", "좌면과 다리가 높아 일반 높이의 테이블과 함께 쓰기 좋은 의자입니다. 앉고 일어나기 편하고 조리나 화로 주변 작업에 유리할 수 있습니다."),
            ("릴선", "캠핑장 배전함의 전기를 사이트까지 끌어오는 연장 케이블 릴입니다. 전기를 사용할 수 있는 캠핑장인지 먼저 확인하고, 과열을 막기 위해 사용 전 케이블을 충분히 풀어 정격 용량과 방수 조건을 지켜야 합니다."),
            ("벤틸", "벤틸레이션(ventilation)의 줄임말로, 텐트 내부 공기를 순환시키고 습기를 배출하도록 만든 환기구입니다. 결로를 줄이는 데 도움이 되지만 강풍·강수 상황에서는 개방 정도를 조절해야 합니다."),
            ("스토브", "야외 취사용 버너를 뜻합니다. 이소부탄 계열 가스 카트리지를 사용하는 제품이 많고, 일부는 부탄 캔을 사용합니다. 연료 규격과 버너 호환성을 확인하고, 일산화탄소와 화재 위험 때문에 텐트 안이나 밀폐된 공간에서는 사용하지 않습니다."),
            ("이너", "더블월 텐트에서 플라이 안쪽에 설치하는 내부 텐트입니다. 메쉬(모기장) 부분이 있어 통풍과 벌레 차단에 도움이 됩니다. 메쉬 위주의 이너는 비바람과 프라이버시를 충분히 보호하지 못하므로 단독 사용에 적합하지 않을 수 있습니다."),
            ("플라이", "이너 텐트 바깥에 덮는 외피입니다. 비와 바람을 막고 외부 시선으로부터 내부를 가려 줍니다. 텐트 구조에 따라 바닥이 있는 형태와 없는 형태가 있습니다."),
            ("심실링", "원단을 봉제한 솔기에서 물이 스며들지 않도록 방수 테이프를 붙이거나 실링제를 바르는 처리입니다. 사용과 보관 상태에 따라 접착·코팅이 손상될 수 있어 주기적으로 확인해야 합니다."),
            ("쉘터", "비와 바람, 햇빛 등을 막아 주는 야외용 공간 구조물입니다. 바닥이 없는 플로어리스 텐트나 타프형 쉘터도 포함합니다. 쉘터마다 방풍·방수·환기 성능은 다릅니다."),
            ("스커트", "텐트 외피 하단 둘레에 달린 천으로, 지면과 텐트 사이로 들어오는 바람이나 눈을 줄여 줍니다. 눈이나 흙으로 덮을 때는 환기구를 막거나 구조물에 무리가 가지 않도록 주의합니다."),
            ("매트", "잠잘 때 몸 아래에 깔아 지면으로 빠져나가는 열을 줄이고 바닥의 요철을 완화하는 장비입니다. 발포 매트, 스스로 부풀어 오르는 자충 매트, 공기를 주입하는 에어매트 등이 있습니다. R-value가 높을수록 일반적으로 단열 성능이 높습니다."),
            ("침낭", "몸을 감싸 체온이 빠져나가는 것을 줄여 주는 보온 침구입니다. 머리까지 감싸는 머미형과 사각형 등이 있으며, 형태뿐 아니라 충전재·충전량·구조·온도 등급을 함께 확인해야 합니다."),
            ("코펠", "야외 취사용 냄비·프라이팬·컵 등을 겹쳐 수납할 수 있게 만든 조리 세트입니다. '쿠커(cook set)'라고 부르는 제품도 있습니다. 코펠은 국내에서 널리 쓰이는 야외 조리 세트 명칭입니다."),
            ("타프", "햇빛과 비를 막기 위해 폴과 스트링으로 설치하는 넓은 천막 형태의 장비입니다. 텐트 앞에 그늘이나 생활 공간을 만들 때도 사용합니다."),
            ("화로대", "장작이나 숯을 태울 때 사용하는 받침형 화기 장비입니다. 지정된 화기 사용 장소와 규정을 확인하고, 바닥 보호판을 사용하며 완전히 소화해야 합니다. 노지라고 해서 임의로 불을 피워도 되는 것은 아닙니다."),
            ("화목난로", "장작을 연료로 사용하는 난로로, 전용 연통과 스토브잭이 설계된 텐트에서 사용하기도 합니다. 일산화탄소 중독과 화재 위험이 크므로 전용 장비·연통·환기·일산화탄소 경보기 등 제조사 안전 지침을 반드시 따라야 합니다. 일반 텐트에 임의로 설치하면 안 됩니다."),
            ("야전침대", "다리와 프레임으로 바닥에서 몸을 띄워 사용하는 접이식 침대입니다. 지면과 거리를 둘 수 있지만 부피와 무게가 커지는 편이라 차량·모터사이클 캠핑 등에서 활용하기 좋습니다. 추운 환경에서는 아래쪽 단열 매트가 별도로 필요합니다."),
            ("Comfort 온도", "ISO 침낭 시험에서 표준 여성 모델이 편안하게 잘 수 있다고 평가되는 하한 온도입니다. 개인에게 그대로 보장되는 수면 온도는 아닙니다."),
            ("Limit 온도", "ISO 침낭 시험에서 표준 남성 모델이 웅크린 자세로 추위를 견딜 수 있다고 평가되는 하한 온도입니다. 편안한 수면 온도로 받아들이면 안 됩니다."),
            ("Extreme 온도", "ISO 침낭 시험의 극한 온도 지표입니다. 저체온증 등 건강 손상 위험과 관련된 값이므로 실제 야영 계획의 사용 목표 온도로 삼으면 안 됩니다."),
            ("R-value", "캠핑 매트의 열저항을 나타내는 단열 성능 지표입니다. 같은 시험 기준에서 값이 높을수록 지면 방향 열손실을 줄이는 데 유리합니다. 침낭 온도 등급과는 서로 다른 지표입니다."),
            ("필파워", "다운이 압축에서 얼마나 잘 부풀어 오르는지를 나타내는 지표입니다. 필파워가 높으면 같은 다운 무게로 더 큰 부피를 만들 수 있지만, 실제 보온력은 충전량과 구조, 핏, 습기 등에도 영향을 받습니다."),
            ("충전량", "침낭이나 의류 안에 들어간 다운 또는 합성 충전재의 무게입니다. 같은 충전재라도 충전량과 분포, 제품 구조에 따라 보온 성능이 달라집니다."),
            ("로프트", "다운이나 합성 충전재가 부풀어 형성하는 두께와 공기층입니다. 공기층은 열이 빠져나가는 것을 줄이는 데 도움을 줍니다."),
            ("패킹 부피", "장비를 수납했을 때 차지하는 공간의 크기입니다. 제품의 패킹 치수로 계산한 부피와 실제 압축·수납 상태의 부피는 다를 수 있습니다."),
            ("싱글월·더블월", "싱글월 텐트는 외피 한 겹으로 구성되고, 더블월 텐트는 플라이와 이너를 분리한 구조입니다. 무게와 설치 편의성, 환기 및 결로 관리 특성이 다릅니다."),
            ("DWR", "내구 발수 처리(Durable Water Repellent)의 약자입니다. 원단 표면에서 물방울이 굴러 떨어지도록 돕는 처리이며, 원단 자체의 방수 코팅이나 심실링을 대체하지는 않습니다."),
        ],
        "기타 용어": [
            ("오지", "온라인에서 '오늘의 지름'을 줄여 부르는 표현입니다. 참지 못하고 마음에 든 물건을 충동적으로 구매했을 때 농담처럼 사용합니다. 캠핑 은어라기보다는 쇼핑 관련 인터넷 용어입니다."),
            ("결로", "공기 중 수증기가 차가운 표면을 만나 물방울로 맺히는 현상입니다. 텐트 안팎의 온도 차와 사람의 호흡 등으로 발생할 수 있으며, 환기와 젖은 장비 관리가 중요합니다."),
            ("이슬점", "공기가 냉각될 때 수증기가 응결하기 시작하는 온도입니다. 텐트와 침낭 주변의 결로 가능성을 이해할 때 참고합니다."),
            ("레이어링", "기능이 다른 옷을 여러 겹 겹쳐 입는 방식입니다. 기온과 활동량에 따라 겹을 조절해 체온과 땀을 관리합니다."),
            ("LNT", "Leave No Trace의 약자입니다. 자연에 남기는 영향을 최소화하자는 야외 활동 원칙으로, 쓰레기 회수·지정 구역 이용·자연물 훼손 방지 등이 포함됩니다."),
            ("돌풍", "짧은 시간 동안 주변 평균보다 강하게 부는 바람입니다. 순간적인 기상 변화와 텐트·타프의 고정 상태를 판단할 때 참고합니다."),
            ("강수확률과 강수량", "강수확률은 일정 시간과 지역에 비나 눈이 내릴 가능성을 나타내고, 강수량은 예상되는 강수의 양을 나타냅니다. 서로 다른 정보이므로 구분해서 확인해야 합니다."),
            ("적설", "일정 시간 동안 내린 눈의 양이나 지면에 쌓인 눈의 깊이를 나타내는 예보·관측 항목입니다. 강수량과는 의미와 단위가 다를 수 있습니다."),
            ("체감온도", "기온에 바람 등 환경 요인의 영향을 더해 사람이 느끼는 추위나 더위를 나타내는 지표입니다. 침낭 내부 온도나 개인이 실제 느낄 온도와 동일한 값은 아닙니다."),
            ("풍상·풍하", "풍상은 바람이 불어오는 쪽, 풍하는 바람이 지나가서 향하는 쪽입니다. 텐트 입구와 타프 설치 방향을 정할 때 참고할 수 있습니다."),
        ],
    }

    def __init__(self, parent=None):
        super().__init__(parent)
        self.active_category = "캠핑 용어"
        outer = QVBoxLayout(self)
        outer.setContentsMargins(26, 26, 28, 24)
        outer.setSpacing(12)

        eyebrow = QLabel("LAID-BACK CHECKER  /  GUIDE")
        eyebrow.setObjectName("eyebrow")
        title = QLabel("CAMPING GUIDE")
        title.setObjectName("moduleTitle")
        desc = QLabel("캠핑과 장비에서 자주 쓰는 용어를 분야별로 찾아보세요.")
        desc.setObjectName("moduleDesc")
        outer.addWidget(eyebrow)
        outer.addWidget(title)
        outer.addWidget(desc)

        self.category_row = QHBoxLayout()
        self.category_row.setSpacing(8)
        self.category_buttons = {}
        for category in self.CATEGORIES:
            button = QPushButton(category)
            button.setCheckable(True)
            button.setObjectName("secondaryButton")
            button.clicked.connect(lambda checked=False, value=category: self.select_category(value))
            self.category_row.addWidget(button)
            self.category_buttons[category] = button
        outer.addLayout(self.category_row)

        self.search = QLineEdit()
        self.search.setPlaceholderText("현재 분류에서 용어 검색")
        self.search.textChanged.connect(self.render_terms)
        outer.addWidget(self.search)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        host = QWidget()
        self.cards_layout = QGridLayout(host)
        self.cards_layout.setContentsMargins(1, 2, 8, 8)
        self.cards_layout.setHorizontalSpacing(12)
        self.cards_layout.setVerticalSpacing(12)
        self.cards = []
        for category, terms in self.CATEGORIES.items():
            for term, description in terms:
                card = QFrame()
                card.setObjectName("guideCard")
                card_layout = QVBoxLayout(card)
                card_layout.setContentsMargins(16, 14, 16, 15)
                card_layout.setSpacing(7)
                heading = QLabel(term)
                heading.setObjectName("guideTerm")
                body = QLabel(description)
                body.setObjectName("guideDescription")
                body.setWordWrap(True)
                card_layout.addWidget(heading)
                card_layout.addWidget(body)
                self.cards.append((card, category, term.casefold(), description.casefold()))
        self.scroll.setWidget(host)
        outer.addWidget(self.scroll, 1)
        self.empty_label = QLabel("이 분류에는 아직 등록된 용어가 없습니다.")
        self.empty_label.setObjectName("mutedLabel")
        self.cards_layout.addWidget(self.empty_label, 0, 0, 1, 2)
        self.empty_label.hide()
        self.select_category(self.active_category)

    def select_category(self, category):
        self.active_category = category
        for name, button in self.category_buttons.items():
            button.blockSignals(True)
            button.setChecked(name == category)
            button.setObjectName("primaryButton" if name == category else "secondaryButton")
            button.style().unpolish(button)
            button.style().polish(button)
            button.blockSignals(False)
        self.render_terms()

    def render_terms(self, *_):
        query = self.search.text().strip().casefold()
        matches = []
        for card, category, term, description in self.cards:
            self.cards_layout.removeWidget(card)
            card.hide()
            if category == self.active_category and (not query or query in term or query in description):
                matches.append(card)

        for index, card in enumerate(matches):
            self.cards_layout.addWidget(card, index // 2, index % 2)
            card.show()

        if matches:
            self.empty_label.hide()
        else:
            self.cards_layout.addWidget(self.empty_label, 0, 0, 1, 2)
            self.empty_label.show()


class SettingsPage(QWidget):
    def __init__(self, save_path, parent=None):
        super().__init__(parent)
        self.save_path = Path(save_path)
        self.preferences_path = self.save_path.parent / "app_preferences.json"
        self.backup_target = self._load_backup_target()
        outer=QVBoxLayout(self); outer.setContentsMargins(26,28,28,24); outer.setSpacing(14)
        eyebrow=QLabel("LAID-BACK CHECKER  /  SETTINGS"); eyebrow.setObjectName("eyebrow")
        title=QLabel("SETTINGS"); title.setObjectName("moduleTitle")
        desc=QLabel("개인 데이터 백업과 복원, 프로그램 정보를 관리합니다."); desc.setObjectName("moduleDesc")
        outer.addWidget(eyebrow); outer.addWidget(title); outer.addWidget(desc)
        panel = QFrame()
        panel.setObjectName("gearPanel")
        lay = QVBoxLayout(panel)
        lay.setContentsMargins(18, 16, 18, 16)
        lay.setSpacing(10)
        h = QLabel("개인 데이터")
        h.setObjectName("panelTitle")
        lay.addWidget(h)
        note = QLabel(
            "장비와 개인 기록은 이 컴퓨터에 자동 저장됩니다. "
            "백업 파일은 재설치나 다른 PC로 옮길 때 사용하세요."
        )
        note.setWordWrap(True)
        note.setObjectName("mutedLabel")
        lay.addWidget(note)
        row = QHBoxLayout()
        row.setSpacing(8)
        backup = QPushButton("데이터 백업")
        restore = QPushButton("백업 복원")
        choose_path = QPushButton("경로 지정")
        backup.setObjectName("primaryButton")
        backup.clicked.connect(self.backup)
        restore.clicked.connect(self.restore)
        choose_path.clicked.connect(self.choose_backup_path)
        row.addWidget(backup)
        row.addWidget(restore)
        row.addWidget(choose_path)
        row.addStretch(1)
        lay.addLayout(row)
        self.backup_path_label = QLabel()
        self.backup_path_label.setWordWrap(True)
        self.backup_path_label.setObjectName("mutedLabel")
        self._refresh_backup_path_label()
        lay.addWidget(self.backup_path_label)
        self.path_label = QLabel(f"앱 데이터 위치  ·  {self.save_path}")
        self.path_label.setWordWrap(True)
        self.path_label.setObjectName("mutedLabel")
        lay.addWidget(self.path_label)
        outer.addWidget(panel)

        danger_panel = QFrame()
        danger_panel.setObjectName("dangerPanel")
        danger_layout = QHBoxLayout(danger_panel)
        danger_layout.setContentsMargins(18, 14, 18, 14)
        danger_text = QVBoxLayout()
        danger_title = QLabel("개인 데이터 삭제")
        danger_title.setObjectName("panelTitle")
        danger_note = QLabel("장비, 개인 기록, 즐겨찾기, 저장된 세트와 지도 표시를 모두 삭제합니다.")
        danger_note.setObjectName("mutedLabel")
        danger_note.setWordWrap(True)
        danger_text.addWidget(danger_title)
        danger_text.addWidget(danger_note)
        danger_layout.addLayout(danger_text, 1)
        delete = QPushButton("전체 삭제")
        delete.setObjectName("dangerButton")
        delete.clicked.connect(self.delete_data)
        danger_layout.addWidget(delete, alignment=Qt.AlignmentFlag.AlignVCenter)
        outer.addWidget(danger_panel)
        about=QFrame(); about.setObjectName("gearPanel"); al=QVBoxLayout(about); al.setContentsMargins(20,18,20,18)
        ah=QLabel("프로그램 정보"); ah.setObjectName("panelTitle")
        al.addWidget(ah); al.addWidget(QLabel(f"{APP_NAME} {VERSION}"))
        privacy=QLabel("개인정보 및 앱에 저장된 개인 기록은 제작자, AI를 포함한 외부 서버로 전송되지 않습니다. 다만 날씨 조회 기능을 사용할 때는 선택한 장소의 예보를 가져오기 위해 해당 장소의 위치 좌표가 날씨 제공 서비스(Open-Meteo)에 전달됩니다.")
        privacy.setWordWrap(True)
        privacy.setObjectName("mutedLabel")
        al.addWidget(privacy)
        credit = QLabel("Made by. ChatGPT\nDirected by. 합성육애주가")
        credit.setObjectName("mutedLabel")
        credit.setStyleSheet("font-size: 12px; line-height: 1.5;")
        al.addSpacing(8)
        al.addWidget(credit)
        outer.addWidget(about); outer.addStretch(1)

    def delete_data(self):
        answer = QMessageBox.warning(
            self,
            "개인 데이터 삭제 확인",
            "이 컴퓨터에 저장된 장비 목록, 날씨 즐겨찾기, 개인 기록, 저장된 장비 세트와 지도에 직접 그린 표시를 삭제합니다.\\n\\n"
            "삭제한 데이터는 복구할 수 없습니다. 계속할까요?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        # Remove the active data file and the app-created restore/temp sidecars.
        targets = [
            self.save_path,
            self.save_path.with_suffix(".before_restore.json"),
            self.save_path.with_suffix(self.save_path.suffix + ".tmp"),
            self.save_path.parent / "map_paint.json",
            self.save_path.parent / "gear_sets"
        ]
        failures = []
        for target in targets:
            try:
                if target.is_dir():
                    shutil.rmtree(target)
                elif target.exists():
                    target.unlink()
            except Exception as e:
                failures.append(f"{target.name}: {e}")
        if failures:
            QMessageBox.critical(
                self, "일부 데이터 삭제 실패",
                "일부 파일을 삭제하지 못했습니다. 프로그램을 종료한 뒤 파일 권한을 확인하세요.\\n"
                + "\\n".join(failures)
            )
            return
        QMessageBox.information(
            self, "개인 데이터 삭제 완료",
            "이 컴퓨터에 저장된 앱 데이터 파일을 삭제했습니다.\\n"
            "현재 화면에 남아 있는 값까지 초기화하려면 프로그램을 완전히 종료한 뒤 다시 실행하세요."
        )

    def _load_backup_target(self):
        try:
            if self.preferences_path.exists():
                prefs = json.loads(self.preferences_path.read_text(encoding="utf-8"))
                value = prefs.get("backup_target") if isinstance(prefs, dict) else None
                if value:
                    return Path(value).expanduser()
        except Exception:
            pass
        return None

    def _save_backup_target(self):
        self.preferences_path.parent.mkdir(parents=True, exist_ok=True)
        current = {}
        if self.preferences_path.exists():
            try:
                loaded = json.loads(self.preferences_path.read_text(encoding="utf-8"))
                if isinstance(loaded, dict):
                    current = loaded
            except Exception:
                current = {}
        current["backup_target"] = str(self.backup_target) if self.backup_target else ""
        temp = self.preferences_path.with_suffix(".tmp")
        temp.write_text(json.dumps(current, ensure_ascii=False, indent=2), encoding="utf-8")
        temp.replace(self.preferences_path)

    def _refresh_backup_path_label(self):
        if self.backup_target:
            self.backup_path_label.setText(f"지정된 백업 파일  ·  {self.backup_target}")
            self.backup_path_label.setToolTip(str(self.backup_target))
        else:
            self.backup_path_label.setText("백업 경로가 지정되지 않았습니다. 경로 지정 후에는 같은 파일로 백업됩니다.")
            self.backup_path_label.setToolTip("")

    def choose_backup_path(self):
        initial = str(self.backup_target) if self.backup_target else str(
            self.save_path.parent / "my_save_backup.json"
        )
        target, _ = QFileDialog.getSaveFileName(
            self, "백업 파일 저장 위치 지정", initial, "JSON 파일 (*.json)"
        )
        if not target:
            return
        chosen = Path(target).expanduser().resolve()
        if chosen == self.save_path.resolve():
            QMessageBox.warning(self, "경로 확인", "현재 사용 중인 원본 데이터 파일과 다른 경로를 선택해 주세요.")
            return
        if chosen.suffix.lower() != ".json":
            chosen = chosen.with_suffix(".json")
        try:
            self.backup_target = chosen
            self._save_backup_target()
            self._refresh_backup_path_label()
            QMessageBox.information(self, "백업 경로 지정", f"백업 파일 경로를 저장했습니다.\n\n{chosen}")
        except Exception as e:
            QMessageBox.critical(self, "경로 저장 실패", str(e))

    def backup(self):
        if not self.save_path.exists():
            QMessageBox.information(self,"백업할 데이터 없음","아직 저장된 개인 데이터가 없습니다."); return
        if self.backup_target is None:
            self.choose_backup_path()
            if self.backup_target is None:
                return
        target = self.backup_target
        try:
            if target.resolve() == self.save_path.resolve():
                raise ValueError("현재 사용 중인 데이터 파일과 다른 위치에 백업해 주세요.")
            target.parent.mkdir(parents=True, exist_ok=True)
            if target.exists():
                answer = QMessageBox.question(
                    self, "백업 파일 덮어쓰기",
                    f"이미 백업 파일이 있습니다. 덮어쓸까요?\n\n{target}",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                    QMessageBox.StandardButton.No
                )
                if answer != QMessageBox.StandardButton.Yes:
                    return
            shutil.copy2(self.save_path, target)
            QMessageBox.information(self, "백업 완료", f"개인 데이터 백업을 저장했습니다.\n\n{target}")
        except Exception as e:
            QMessageBox.critical(self,"백업 실패",str(e))

    def restore(self):
        initial = str(self.backup_target) if self.backup_target else ""
        source,_=QFileDialog.getOpenFileName(self,"백업 파일 선택",initial,"JSON 파일 (*.json)")
        if not source: return
        try:
            data=json.loads(Path(source).read_text(encoding="utf-8"))
            if not isinstance(data,dict): raise ValueError("올바른 백업 파일 형식이 아닙니다.")
            allowed = {"gear_items": list, "cold_records": list, "weather_favorites": list}
            for key, expected in allowed.items():
                if key in data and not isinstance(data[key], expected):
                    raise ValueError(f"백업 데이터 '{key}' 항목의 형식이 올바르지 않습니다.")
            if not any(key in data for key in allowed):
                raise ValueError("Laid-back Checker 백업 데이터로 확인되지 않습니다.")
            self.save_path.parent.mkdir(parents=True,exist_ok=True)
            if self.save_path.exists():
                shutil.copy2(self.save_path,self.save_path.with_suffix(".before_restore.json"))
            temp_path=self.save_path.with_suffix(self.save_path.suffix + ".tmp")
            temp_path.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf-8")
            temp_path.replace(self.save_path)
            QMessageBox.information(self,"복원 완료","백업 데이터를 복원했습니다. 변경 내용은 프로그램을 다시 시작하면 반영됩니다.")
        except Exception as e: QMessageBox.critical(self,"복원 실패",f"백업 파일을 읽지 못했습니다.\n{e}")


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"{APP_NAME} {VERSION}")
        self.setWindowIcon(app_icon())
        self.resize(1280, 800)
        self.setMinimumSize(1024, 680)
        self.current_index = 0

        base = QWidget()
        base.setObjectName("base")
        outer = QHBoxLayout(base)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        self.sidebar = QFrame()
        self.sidebar.setObjectName("sidebar")
        self.sidebar.setFixedWidth(76)
        side_layout = QVBoxLayout(self.sidebar)
        side_layout.setContentsMargins(9, 18, 9, 15)
        side_layout.setSpacing(0)

        logo = QPushButton("△")
        logo.setObjectName("sideLogoButton")
        logo.setCursor(Qt.CursorShape.PointingHandCursor)
        logo.setToolTip("홈으로 이동")
        logo.setFixedHeight(54)
        logo.clicked.connect(lambda: self.change_page(0))
        side_layout.addWidget(logo)
        side_layout.addSpacing(16)

        self.nav_buttons = []
        for group_index, group in enumerate(NAV_GROUPS):
            group_widget = QWidget()
            group_widget.setObjectName("navGroup")
            group_layout = QVBoxLayout(group_widget)
            group_layout.setContentsMargins(0, 0, 0, 0)
            group_layout.setSpacing(5)
            for icon_file, label, page_index in group:
                btn = NavButton(icon_file, label, page_index, self.change_page)
                btn.setProperty("active", False)
                self.nav_buttons.append(btn)
                group_layout.addWidget(btn)
            side_layout.addWidget(group_widget)
            if group_index == 0:
                side_layout.addSpacing(14)
                separator = QFrame()
                separator.setObjectName("sideSeparator")
                separator.setFixedHeight(1)
                side_layout.addWidget(separator)
                side_layout.addSpacing(14)

        side_layout.addStretch(1)
        separator = QFrame()
        separator.setObjectName("sideSeparator")
        separator.setFixedHeight(1)
        side_layout.addWidget(separator)
        side_layout.addSpacing(9)

        settings_icon, settings_label, settings_index = SETTINGS_NAV
        self.settings_button = NavButton(
            settings_icon, settings_label, settings_index, self.change_page, compact=True
        )
        self.settings_button.setProperty("active", False)
        self.nav_buttons.append(self.settings_button)
        side_layout.addWidget(self.settings_button)
        side_layout.addSpacing(10)

        version = QLabel("v0.1.3")
        version.setObjectName("sideVersion")
        version.setAlignment(Qt.AlignmentFlag.AlignCenter)
        side_layout.addWidget(version)

        self.sidebar_anim = QPropertyAnimation(self, b"sidebarWidth", self)
        self.sidebar_anim.setDuration(190)
        self.sidebar_anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.sidebar.installEventFilter(self)

        save_dir = Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppLocalDataLocation))
        self.save_path = save_dir / "my_save.json"
        save_dir.mkdir(parents=True, exist_ok=True)

        # Create only the home page at startup. Heavier modules (especially the map)
        # are constructed when first opened, reducing launch time and idle memory.
        self.stack = QStackedWidget()
        self.stack.setObjectName("contentStack")
        self.stack.addWidget(self.make_home())
        self.pages = {0: self.stack.widget(0)}
        self.page_factories = {
            1: lambda: WeatherCrosscheck(self.save_path),
            2: lambda: GearManager(self.save_path),
            3: lambda: ColdSimulator(self.save_path),
            4: lambda: CondensationChecker(),
            5: lambda: RestrictionMap(),
            6: lambda: CampingGuide(),
            7: lambda: SettingsPage(self.save_path),
        }
        for _ in range(1, 8):
            placeholder = QWidget()
            placeholder.setObjectName("pagePlaceholder")
            self.stack.addWidget(placeholder)

        # Sidebar occupies its own layout column. Expanding it pushes the page,
        # instead of covering the left edge of the page content.
        outer.addWidget(self.sidebar, 0)
        outer.addWidget(self.stack, 1)
        self.setCentralWidget(base)
        self.setStyleSheet(self.stylesheet())

    def eventFilter(self, obj, event):
        if obj is self.sidebar:
            if event.type() == event.Type.Enter:
                for btn in self.nav_buttons:
                    btn.set_expanded(True)
                self.animate_sidebar(320)
            elif event.type() == event.Type.Leave:
                self.animate_sidebar(76)
                for btn in self.nav_buttons:
                    btn.set_expanded(False)
        return super().eventFilter(obj, event)

    def get_sidebar_width(self):
        return self.sidebar.width()

    def set_sidebar_width(self, width):
        self.sidebar.setFixedWidth(width)

    sidebarWidth = Property(int, get_sidebar_width, set_sidebar_width)

    def animate_sidebar(self, width):
        self.sidebar_anim.stop()
        self.sidebar_anim.setStartValue(self.sidebar.width())
        self.sidebar_anim.setEndValue(width)
        self.sidebar_anim.start()

    def change_page(self, index):
        # Lazy construction prevents unused pages from consuming startup time and RAM.
        if index not in self.pages and index in self.page_factories:
            placeholder = self.stack.widget(index)
            page = self.page_factories[index]()
            self.stack.removeWidget(placeholder)
            placeholder.deleteLater()
            self.stack.insertWidget(index, page)
            self.pages[index] = page
        self.current_index = index
        self.stack.setCurrentIndex(index)
        for btn in self.nav_buttons:
            btn.setProperty("active", btn.index == index)
            btn.style().unpolish(btn)
            btn.style().polish(btn)

    def make_home(self):
        page = MountainBackground()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(36, 54, 48, 42)
        layout.setSpacing(0)

        top = QHBoxLayout()
        brand = QLabel("Laid-back Checker")
        brand.setObjectName("brand")
        top.addWidget(brand)
        top.addStretch(1)
        ver = QLabel("VERSION 0.1.2")
        ver.setObjectName("versionTag")
        top.addWidget(ver)
        layout.addLayout(top)
        layout.addStretch(2)

        hero = QVBoxLayout()
        hero.setSpacing(12)
        mark = QLabel("△")
        mark.setObjectName("tentMark")
        hero.addWidget(mark)
        heading = QLabel("가볍게 준비하고,\n안전하게 머물다.")
        heading.setObjectName("heroHeading")
        hero.addWidget(heading)
        sub = QLabel("A simple toolkit for campers and backpackers.")
        sub.setObjectName("heroSub")
        hero.addWidget(sub)

        layout.addLayout(hero)
        layout.addStretch(3)

        footer = QHBoxLayout()
        note = QLabel("개인 장비와 기록은 이 컴퓨터에 저장됩니다.")
        note.setObjectName("footerNote")
        footer.addWidget(note)
        footer.addStretch(1)
        layout.addLayout(footer)
        return page

    def make_placeholder(self, title, desc):
        page = QWidget()
        page.setObjectName("modulePage")
        layout = QVBoxLayout(page)
        layout.setContentsMargins(36, 52, 48, 48)
        layout.setSpacing(18)
        eyebrow = QLabel("LAID-BACK CHECKER  /  MODULE")
        eyebrow.setObjectName("eyebrow")
        layout.addWidget(eyebrow)
        heading = QLabel(title)
        heading.setObjectName("moduleTitle")
        layout.addWidget(heading)
        description = QLabel(desc)
        description.setObjectName("moduleDesc")
        description.setWordWrap(True)
        layout.addWidget(description)
        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine)
        line.setObjectName("separator")
        layout.addWidget(line)
        hint = QLabel("이 기능은 다음 제작 단계에서 구현됩니다.")
        hint.setObjectName("moduleHint")
        layout.addWidget(hint)
        layout.addStretch(1)
        return page

    def stylesheet(self):
        return """
        QWidget {
            color: #e8e9e1;
            font-family: 'Malgun Gothic';
            font-size: 13px;
            background: transparent;
        }
        QWidget#base, QStackedWidget, QWidget#modulePage, QWidget#pagePlaceholder,
        QWidget#homePage {
            background: #171b17;
        }
        QFrame#sidebar {
            background: #111511;
            border-right: 1px solid #2d352d;
        }
        QPushButton#sideLogoButton {
            color: #a4ad8b;
            background: transparent;
            border: 0;
            border-radius: 10px;
            font-size: 31px;
            font-weight: 300;
        }
        QPushButton#sideLogoButton:hover {
            color: #e7edda;
            background: #222a22;
        }
        QPushButton#navButton {
            color: #c5cbbb;
            background: transparent;
            border: 0;
            border-radius: 10px;
            text-align: left;
            padding: 0 18px;
            font-family: 'Malgun Gothic';
            font-size: 16px;
            font-weight: 500;
            qproperty-iconSize: 22px 22px;
        }
        QPushButton#navButton[expanded="false"] {
            text-align: center;
            padding: 0;
        }
        QPushButton#navButton[compact="true"] {
            font-size: 14px;
            padding: 0 16px;
        }
        QPushButton#navButton[expanded="false"][compact="true"] {
            padding: 0;
        }
        QPushButton#navButton:hover {
            background: #222a22;
            color: #f0eee5;
        }
        QPushButton#navButton[active="true"] {
            background: #2b3529;
            color: #e4ead7;
            border-left: 3px solid #87986a;
        }
        QFrame#sideSeparator {
            background: #293129;
            border: 0;
            max-height: 1px;
        }
        QLabel#sideVersion { color: #697164; font-size: 10px; }
        QLabel#brand {
            color: #e8e7df;
            font-family: 'Malgun Gothic';
            font-size: 25px;
            font-weight: 600;
        }
        QLabel#versionTag { color: #9ba48c; font-size: 10px; letter-spacing: 1px; }
        QLabel#tentMark { color: #a2ae82; font-size: 54px; }
        QLabel#heroHeading {
            color: #f0eee5;
            font-size: 34px;
            font-weight: 600;
            line-height: 1.35;
        }
        QLabel#heroSub { color: #a6aa9e; font-size: 13px; }
        QLabel#footerNote { color: #858d7e; font-size: 11px; }
        QLabel#eyebrow { color: #84906e; font-size: 10px; letter-spacing: 1.5px; }
        QLabel#moduleTitle { color: #eeeDE5; font-size: 25px; font-weight: 600; }
        QLabel#moduleDesc { color: #a6aa9e; font-size: 13px; }
        QLabel#dialogTitle { color: #f0eee5; font-size: 21px; font-weight: 600; }
        QLabel#fieldLabel { color: #c5ccbd; font-size: 11px; font-weight: 600; }
        QFrame#separator { color: #343b32; }
        QLabel#moduleHint { color: #81897b; font-size: 12px; }
        QLabel#guideTerm { color: #e8e9e1; font-size: 16px; font-weight: 600; }
        QLabel#guideDescription { color: #aeb6a7; font-size: 13px; }
        QFrame#guideCard {
            background: #1e251f;
            border: 1px solid #303a30;
            border-radius: 12px;
        }

        QFrame#gearPanel, QFrame#dialogSection {
            background: #1e251f;
            border: 1px solid #303a30;
            border-radius: 13px;
        }
        QFrame#subtleSection {
            background: #19201a;
            border: 1px solid #2c362c;
            border-radius: 10px;
        }
        QFrame#gearRow {
            background: #222a23;
            border: 1px solid #2e382f;
            border-radius: 9px;
        }
        QFrame#gearRow[selected="true"] {
            background: #2b372a;
            border: 1px solid #71845a;
        }
        QFrame#totalBox {
            background: #2b3529;
            border: 1px solid #3d4b38;
            border-radius: 10px;
        }
        QLabel#panelTitle { color: #e9e9df; font-size: 14px; font-weight: 600; }
        QLabel#detailTitle { color: #f0eee5; font-size: 20px; font-weight: 600; }
        QLabel#detailValue { color: #c4d2a9; font-size: 17px; font-weight: 600; }
        QLabel#mutedLabel { color: #9aa392; font-size: 11px; }
        QLabel#totalValue { color: #e4ebd4; font-size: 15px; font-weight: 600; }
        QLabel#categoryTag {
            color: #b7c39f;
            background: #303d2c;
            border-radius: 6px;
            padding: 3px 7px;
            font-size: 10px;
        }
        QLabel#volumePreview {
            color: #cad8b3;
            background: #293629;
            border: 1px solid #3a4936;
            border-radius: 8px;
            padding: 10px 12px;
            font-size: 12px;
            font-weight: 600;
        }
        QPushButton#gearNameButton {
            color: #e7e8df;
            background: transparent;
            border: 0;
            text-align: left;
            padding: 7px 6px;
        }
        QPushButton#gearNameButton:hover { color: #c2d19f; }

        QPushButton {
            color: #dfe3d9;
            background: #283128;
            border: 1px solid #3a4539;
            border-radius: 8px;
            padding: 8px 13px;
            min-height: 18px;
        }
        QPushButton:hover { background: #313d30; border-color: #59694c; }
        QPushButton:pressed { background: #222a22; }
        QPushButton:disabled { color: #626b60; background: #202620; border-color: #2b332b; }
        QPushButton#primaryButton {
            color: #f2f2e9;
            background: #596b46;
            border: 1px solid #71865a;
            border-radius: 8px;
            padding: 9px 16px;
            font-weight: 600;
        }
        QPushButton#primaryButton:hover { background: #687d51; }
        QPushButton#secondaryButton { background: #252d26; border-color: #394439; }
        QPushButton#secondaryButton:hover { background: #303a2f; }
        QPushButton#dangerButton {
            color: #f5e8e5;
            background: #713b36;
            border: 1px solid #96534b;
            border-radius: 8px;
            padding: 9px 15px;
        }
        QPushButton#dangerButton:hover { background: #884840; }
        QPushButton#linkButton {
            color: #bbc8aa;
            background: transparent;
            border: 0;
            text-align: left;
            padding: 5px 2px;
        }
        QPushButton#linkButton:hover { color: #e2e9d8; }

        QToolButton#sectionToggle {
            color: #c6d1b9;
            background: transparent;
            border: 0;
            text-align: left;
            padding: 6px 2px;
            font-size: 12px;
            font-weight: 600;
        }
        QToolButton#sectionToggle:hover { color: #eff3e7; }

        QFrame#dangerPanel {
            background: #251d1b;
            border: 1px solid #55332f;
            border-radius: 12px;
        }
        QDialog { background: #171d18; }
        QLineEdit, QComboBox, QDoubleSpinBox, QTextEdit, QDateEdit {
            background: #141a15;
            color: #e8e9e1;
            border: 1px solid #394638;
            border-radius: 8px;
            padding: 8px 10px;
            selection-background-color: #536745;
            selection-color: #ffffff;
        }
        QLineEdit:focus, QComboBox:focus, QDoubleSpinBox:focus,
        QTextEdit:focus, QDateEdit:focus {
            border: 1px solid #82966a;
            background: #171e18;
        }
        QDoubleSpinBox {
            background: #141a15;
            color: #e8e9e1;
            border: 1px solid #394638;
            border-radius: 8px;
            padding: 6px 28px 6px 9px;
            selection-background-color: #536745;
            selection-color: #ffffff;
        }
        QDoubleSpinBox:focus {
            background: #171e18;
            color: #e8e9e1;
            border: 1px solid #82966a;
        }
        QDoubleSpinBox::up-button {
            subcontrol-origin: border;
            subcontrol-position: top right;
            width: 23px;
            border-left: 1px solid #53634a;
            border-bottom: 1px solid #53634a;
            border-top-right-radius: 7px;
            background: #354332;
        }
        QDoubleSpinBox::down-button {
            subcontrol-origin: border;
            subcontrol-position: bottom right;
            width: 23px;
            border-left: 1px solid #53634a;
            border-bottom-right-radius: 7px;
            background: #354332;
        }
        QDoubleSpinBox::up-button:hover, QDoubleSpinBox::down-button:hover {
            background: #42513a;
        }
        QDoubleSpinBox::up-arrow {
            image: none;
            width: 0px;
            height: 0px;
            border-left: 5px solid transparent;
            border-right: 5px solid transparent;
            border-bottom: 6px solid #d1dac5;
        }
        QDoubleSpinBox::down-arrow {
            image: none;
            width: 0px;
            height: 0px;
            border-left: 5px solid transparent;
            border-right: 5px solid transparent;
            border-top: 6px solid #d1dac5;
        }
        QComboBox::drop-down, QDateEdit::drop-down {
            border: 0;
            width: 25px;
        }
        QCheckBox { spacing: 0px; color: #cbd1c5; padding: 0px; margin: 0px; }
        QCheckBox::indicator { width: 18px; height: 18px; }
        QScrollArea { border: 0; background: transparent; }
        QSplitter::handle { background: #171d18; }
        QTableWidget {
            background: #1b211c;
            color: #e5e8de;
            border: 1px solid #354036;
            border-radius: 10px;
            selection-background-color: #394a38;
            gridline-color: transparent;
        }
        QHeaderView::section {
            background: #283229;
            color: #bfc9b8;
            padding: 9px 7px;
            border: 0;
            border-bottom: 1px solid #455044;
            font-size: 11px;
            font-weight: 600;
        }
        QTableWidget::item { padding: 7px 6px; border-bottom: 1px solid #303a31; }
        QToolTip {
            color: #f0eee5;
            background: #252d25;
            border: 1px solid #59664f;
            padding: 5px 7px;
        }
        """


def main():
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setWindowIcon(app_icon())
    window = MainWindow()
    window.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
