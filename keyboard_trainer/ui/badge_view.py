"""
徽章展示组件

在主界面显示已获得的成就徽章，支持查看徽章详情。
"""

from typing import List

from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QFont, QPainter, QColor, QPen
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QFrame, QGridLayout, QScrollArea,
    QDialog, QSizePolicy,
)

from keyboard_trainer.models import Badge, BadgeCategory


CATEGORY_LABELS = {
    BadgeCategory.TEST: "测试成就",
    BadgeCategory.TRAINING: "训练成就",
    BadgeCategory.MILESTONE: "里程碑",
}

CATEGORY_COLORS = {
    BadgeCategory.TEST: "#4CAF50",
    BadgeCategory.TRAINING: "#2196F3",
    BadgeCategory.MILESTONE: "#FF9800",
}


class BadgeCard(QFrame):
    """单个徽章卡片"""

    clicked = pyqtSignal(str)

    def __init__(self, badge: Badge, parent=None):
        super().__init__(parent)
        self.badge_id = badge.id
        self._unlocked = badge.is_unlocked
        self._color = CATEGORY_COLORS.get(badge.category, "#666")
        self._init_ui(badge)

    def _init_ui(self, badge: Badge):
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedSize(90, 100)
        self.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)

        if self._unlocked:
            self.setStyleSheet(f"""
                QFrame {{
                    background-color: white;
                    border: 2px solid {self._color};
                    border-radius: 12px;
                    padding: 4px;
                }}
                QFrame:hover {{
                    border: 2px solid {self._color};
                    background-color: #F8FFF8;
                }}
            """)
        else:
            self.setStyleSheet("""
                QFrame {
                    background-color: #F0F0F0;
                    border: 2px solid #DDD;
                    border-radius: 12px;
                    padding: 4px;
                }
            """)

        layout = QVBoxLayout(self)
        layout.setSpacing(2)
        layout.setContentsMargins(6, 6, 6, 6)
        layout.setAlignment(Qt.AlignCenter)

        icon_label = QLabel(badge.icon if self._unlocked else "\U0001F512")
        icon_label.setFont(QFont("Apple Color Emoji", 24))
        icon_label.setAlignment(Qt.AlignCenter)
        if not self._unlocked:
            icon_label.setStyleSheet("color: #BBB;")
        layout.addWidget(icon_label)

        name_label = QLabel(badge.name)
        name_label.setFont(QFont("Arial", 9, QFont.Bold))
        name_label.setAlignment(Qt.AlignCenter)
        name_label.setWordWrap(True)
        if not self._unlocked:
            name_label.setStyleSheet("color: #AAA;")
        layout.addWidget(name_label)

    def mousePressEvent(self, event):
        self.clicked.emit(self.badge_id)
        super().mousePressEvent(event)


class BadgeDetailDialog(QDialog):
    """徽章详情对话框"""

    def __init__(self, badge: Badge, parent=None):
        super().__init__(parent)
        self.setWindowTitle("徽章详情")
        self.setFixedSize(300, 220)
        self._init_ui(badge)

    def _init_ui(self, badge: Badge):
        color = CATEGORY_COLORS.get(badge.category, "#666")
        unlocked = badge.is_unlocked

        layout = QVBoxLayout(self)
        layout.setSpacing(12)
        layout.setContentsMargins(24, 24, 24, 24)

        icon_label = QLabel(badge.icon if unlocked else "\U0001F512")
        icon_label.setFont(QFont("Apple Color Emoji", 48))
        icon_label.setAlignment(Qt.AlignCenter)
        if not unlocked:
            icon_label.setStyleSheet("color: #BBB;")
        layout.addWidget(icon_label)

        name_label = QLabel(badge.name)
        name_label.setFont(QFont("Arial", 18, QFont.Bold))
        name_label.setAlignment(Qt.AlignCenter)
        name_label.setStyleSheet(f"color: {color if unlocked else '#AAA'};")
        layout.addWidget(name_label)

        desc_label = QLabel(badge.description)
        desc_label.setFont(QFont("Arial", 11))
        desc_label.setAlignment(Qt.AlignCenter)
        desc_label.setWordWrap(True)
        desc_label.setStyleSheet("color: #666;")
        layout.addWidget(desc_label)

        if unlocked and badge.unlocked_at:
            time_label = QLabel(f"解锁时间: {badge.unlocked_at.strftime('%Y-%m-%d %H:%M')}")
            time_label.setFont(QFont("Arial", 9))
            time_label.setAlignment(Qt.AlignCenter)
            time_label.setStyleSheet("color: #999;")
            layout.addWidget(time_label)
        else:
            lock_label = QLabel("尚未解锁")
            lock_label.setFont(QFont("Arial", 9))
            lock_label.setAlignment(Qt.AlignCenter)
            lock_label.setStyleSheet("color: #BBB;")
            layout.addWidget(lock_label)

        close_btn = QPushButton("关闭")
        close_btn.setFont(QFont("Arial", 11))
        close_btn.setMinimumHeight(32)
        close_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {color if unlocked else '#999'};
                color: white;
                border: none;
                border-radius: 6px;
                padding: 6px 20px;
            }}
            QPushButton:hover {{
                background-color: {self._darken(color) if unlocked else '#777'};
            }}
        """)
        close_btn.clicked.connect(self.accept)
        layout.addWidget(close_btn)

    @staticmethod
    def _darken(hex_color: str) -> str:
        try:
            r = int(hex_color[1:3], 16)
            g = int(hex_color[3:5], 16)
            b = int(hex_color[5:7], 16)
            r = max(0, int(r * 0.85))
            g = max(0, int(g * 0.85))
            b = max(0, int(b * 0.85))
            return f"#{r:02x}{g:02x}{b:02x}"
        except (ValueError, IndexError):
            return hex_color


class BadgePanel(QWidget):
    """徽章面板，展示所有徽章"""

    def __init__(self, badges: List[Badge], parent=None):
        super().__init__(parent)
        self._badges = badges
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(8)
        layout.setContentsMargins(0, 0, 0, 0)

        unlocked_count = sum(1 for b in self._badges if b.is_unlocked)
        total_count = len(self._badges)

        header_layout = QHBoxLayout()
        header_label = QLabel(f"\U0001F3C6 成就徽章 ({unlocked_count}/{total_count})")
        header_label.setFont(QFont("Arial", 12, QFont.Bold))
        header_label.setStyleSheet("color: #333;")
        header_layout.addWidget(header_label)
        header_layout.addStretch()
        layout.addLayout(header_layout)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setMaximumHeight(120)
        scroll.setStyleSheet("QScrollArea { border: none; background: transparent; }")

        grid_widget = QWidget()
        grid_layout = QHBoxLayout(grid_widget)
        grid_layout.setSpacing(8)
        grid_layout.setContentsMargins(4, 4, 4, 4)

        for badge in self._badges:
            card = BadgeCard(badge)
            card.clicked.connect(self._show_badge_detail)
            grid_layout.addWidget(card)

        grid_layout.addStretch()
        scroll.setWidget(grid_widget)
        layout.addWidget(scroll)

    def _show_badge_detail(self, badge_id: str):
        badge = next((b for b in self._badges if b.id == badge_id), None)
        if badge:
            dialog = BadgeDetailDialog(badge, self)
            dialog.exec_()
