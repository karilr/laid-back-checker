"""Laid-back Checker v0.1 — desktop app shell."""
import sys
from PySide6.QtCore import Qt, QPropertyAnimation, QEasingCurve
from PySide6.QtGui import QPainter, QColor, QLinearGradient, QPolygonF, QFont
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QFrame, QLabel, QPushButton,
    QVBoxLayout, QHBoxLayout, QStackedWidget, QSizePolicy, QGraphicsOpacityEffect
)
from PySide6.QtCore import QPointF

APP_NAME = "Laid-back Checker"
VERSION = "v0.1"

NAV_ITEMS = [
    ("⌂", "홈"),
    ("◷", "날씨 교차분석"),
    ("▤", "장비 관리"),
    ("❄", "혹한기 시뮬레이터"),
    ("◌", "결로 계산기"),
    ("⌖", "야영 제한 지도"),
    ("⚙", "설정"),
]

class MountainBackground(QWidget):
    """Minimal vector mountain backdrop; no external image dependency."""
    def __init__(self):
        super().__init__()
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        grad = QLinearGradient(0, 0, 0, self.height())
        grad.setColorAt(0, QColor("#202520"))
        grad.setColorAt(1, QColor("#111411"))
        p.fillRect(self.rect(), grad)
        w, h = self.width(), self.height()
        back = QPolygonF([
            QPointF(w*.34,h*.55), QPointF(w*.48,h*.27), QPointF(w*.58,h*.46),
            QPointF(w*.70,h*.18), QPointF(w*.91,h*.55), QPointF(w,h*.68),
            QPointF(w,h), QPointF(0,h), QPointF(0,h*.73)
        ])
        p.setBrush(QColor("#293329")); p.setPen(Qt.PenStyle.NoPen); p.drawPolygon(back)
        front = QPolygonF([
            QPointF(0,h*.78), QPointF(w*.22,h*.53), QPointF(w*.37,h*.69),
            QPointF(w*.55,h*.48), QPointF(w*.74,h*.72), QPointF(w,h*.56),
            QPointF(w,h), QPointF(0,h)
        ])
        p.setBrush(QColor("#1d261e")); p.drawPolygon(front)
        p.end()

class NavButton(QPushButton):
    def __init__(self, icon, label, index, callback):
        super().__init__(f"{icon}   {label}")
        self.index = index
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedHeight(46)
        self.setObjectName("navButton")
        self.clicked.connect(lambda: callback(index))

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"{APP_NAME} {VERSION}")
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
        self.sidebar.setFixedWidth(68)
        side_layout = QVBoxLayout(self.sidebar)
        side_layout.setContentsMargins(10, 22, 10, 18)
        side_layout.setSpacing(8)

        logo = QLabel("△")
        logo.setObjectName("sideLogo")
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        side_layout.addWidget(logo)
        side_layout.addSpacing(20)

        self.nav_buttons = []
        for i, (icon, label) in enumerate(NAV_ITEMS):
            btn = NavButton(icon, label, i, self.change_page)
            btn.setProperty("active", i == 0)
            self.nav_buttons.append(btn)
            side_layout.addWidget(btn)
        side_layout.addStretch(1)
        version = QLabel("v0.1")
        version.setObjectName("sideVersion")
        version.setAlignment(Qt.AlignmentFlag.AlignCenter)
        side_layout.addWidget(version)

        self.sidebar_anim = QPropertyAnimation(self.sidebar, b"minimumWidth", self)
        self.sidebar_anim.setDuration(190)
        self.sidebar_anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.sidebar.installEventFilter(self)

        self.stack = QStackedWidget()
        self.stack.setObjectName("contentStack")
        self.stack.addWidget(self.make_home())
        for title, desc in [
            ("WEATHER CROSSCHECK", "장소별 예보와 수치모델을 비교합니다."),
            ("GEAR MANAGER", "장비를 등록하고 이번 캠핑에 가져갈 장비를 선택합니다."),
            ("COLD SIMULATOR", "침낭과 매트, 환경 조건을 바탕으로 보온 적합성을 참고합니다."),
            ("CONDENSATION CHECKER", "실측 온습도와 환기 조건으로 결로 위험을 살펴봅니다."),
            ("CAMP RESTRICTION MAP", "공개된 공식 자료로 확인된 야영 제한 구역을 표시합니다."),
            ("SETTINGS", "데이터 백업과 복원, 프로그램 정보를 관리합니다."),
        ]:
            self.stack.addWidget(self.make_placeholder(title, desc))

        outer.addWidget(self.sidebar)
        outer.addWidget(self.stack, 1)
        self.setCentralWidget(base)
        self.setStyleSheet(self.stylesheet())

    def eventFilter(self, obj, event):
        if obj is self.sidebar:
            if event.type() == event.Type.Enter:
                self.animate_sidebar(224)
            elif event.type() == event.Type.Leave:
                self.animate_sidebar(68)
        return super().eventFilter(obj, event)

    def animate_sidebar(self, width):
        self.sidebar_anim.stop()
        self.sidebar_anim.setStartValue(self.sidebar.width())
        self.sidebar_anim.setEndValue(width)
        self.sidebar_anim.start()

    def change_page(self, index):
        self.current_index = index
        self.stack.setCurrentIndex(index)
        for i, btn in enumerate(self.nav_buttons):
            btn.setProperty("active", i == index)
            btn.style().unpolish(btn); btn.style().polish(btn)

    def make_home(self):
        page = MountainBackground()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(76, 54, 76, 42)
        layout.setSpacing(0)

        top = QHBoxLayout()
        brand = QLabel("Laid-back Checker")
        brand.setObjectName("brand")
        top.addWidget(brand)
        top.addStretch(1)
        ver = QLabel("VERSION 0.1")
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
        layout.setContentsMargins(64, 52, 64, 48)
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
        QWidget { color: #e8e7df; font-family: 'Malgun Gothic'; }
        QWidget#base, QStackedWidget, QWidget#modulePage { background: #171b17; }
        QFrame#sidebar { background: #111511; border-right: 1px solid #30372e; }
        QLabel#sideLogo { color: #a4ad8b; font-size: 27px; font-weight: 300; }
        QPushButton#navButton {
            color: #92988b; background: transparent; border: 0; border-radius: 8px;
            text-align: left; padding-left: 12px; font-size: 13px;
        }
        QPushButton#navButton:hover { background: #252d24; color: #f0eee5; }
        QPushButton#navButton[active="true"] {
            background: #303b2c; color: #dce4ca; border-left: 3px solid #89986a;
        }
        QLabel#sideVersion { color: #697164; font-size: 10px; }
        QLabel#brand { color: #e8e7df; font-family: 'Segoe Script'; font-size: 27px; }
        QLabel#versionTag { color: #9ba48c; font-size: 10px; letter-spacing: 2px; }
        QLabel#tentMark { color: #a2ae82; font-size: 58px; }
        QLabel#heroHeading { color: #f0eee5; font-size: 36px; font-weight: 600; line-height: 1.4; }
        QLabel#heroSub { color: #a6aa9e; font-size: 13px; }
        QLabel#footerNote { color: #858d7e; font-size: 11px; }
        QLabel#eyebrow { color: #84906e; font-size: 10px; letter-spacing: 2px; }
        QLabel#moduleTitle { color: #eeeDE5; font-size: 27px; font-weight: 600; }
        QLabel#moduleDesc { color: #a6aa9e; font-size: 14px; }
        QFrame#separator { color: #343b32; }
        QLabel#moduleHint { color: #81897b; font-size: 12px; }
        """

def main():
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
