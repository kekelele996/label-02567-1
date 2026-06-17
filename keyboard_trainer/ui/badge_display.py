"""
徽章展示组件

显示成就徽章，包括已获得和未获得的徽章。

Requirements: 10.4, 10.5
"""

from typing import List, Optional

from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont, QColor, QPainter, QBrush, QPen
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame,
    QGridLayout, QScrollArea, QToolTip
)

from keyboard_trainer.badge_manager import BadgeManager
from keyboard_trainer.models import BadgeCategory, BadgeDefinition


class BadgeIcon(QFrame):
    """单个徽章图标组件"""
    
    def __init__(self, badge: BadgeDefinition, earned: bool = False, parent=None):
        super().__init__(parent)
        self.badge = badge
        self.earned = earned
        self._init_ui()
    
    def _init_ui(self):
        self.setFixedSize(70, 85)
        self.setFrameShape(QFrame.NoFrame)
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        
        # 徽章图标
        icon_label = QLabel(self.badge.icon)
        icon_label.setAlignment(Qt.AlignCenter)
        icon_label.setFont(QFont("Arial", 28))
        icon_label.setFixedHeight(50)
        
        if self.earned:
            icon_label.setStyleSheet(f"""
                QLabel {{
                    background-color: {self.badge.color};
                    border-radius: 25px;
                    color: white;
                }}
            """)
        else:
            icon_label.setStyleSheet("""
                QLabel {
                    background-color: #E0E0E0;
                    border-radius: 25px;
                    color: #9E9E9E;
                }
            """)
        
        # 徽章名称
        name_label = QLabel(self.badge.name)
        name_label.setAlignment(Qt.AlignCenter)
        name_label.setFont(QFont("Arial", 9))
        name_label.setWordWrap(True)
        
        if self.earned:
            name_label.setStyleSheet("color: #333;")
        else:
            name_label.setStyleSheet("color: #BDBDBD;")
        
        layout.addWidget(icon_label)
        layout.addWidget(name_label)
    
    def enterEvent(self, event):
        tooltip_text = f"<b>{self.badge.name}</b><br>{self.badge.description}"
        if not self.earned:
            tooltip_text += "<br><i>未解锁</i>"
        QToolTip.showText(event.globalPos(), tooltip_text, self)
        super().enterEvent(event)


class BadgeCategorySection(QFrame):
    """徽章类别区块"""
    
    def __init__(self, category: BadgeCategory, badges: List[BadgeDefinition], 
                 earned_ids: set, parent=None):
        super().__init__(parent)
        self.category = category
        self.badges = badges
        self.earned_ids = earned_ids
        self._init_ui()
    
    def _init_ui(self):
        self.setStyleSheet("""
            QFrame {
                background-color: white;
                border: 1px solid #E0E0E0;
                border-radius: 8px;
            }
        """)
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 10, 12, 12)
        layout.setSpacing(8)
        
        # 类别标题
        category_names = {
            BadgeCategory.SPEED: "🏃 速度",
            BadgeCategory.ACCURACY: "🎯 准确率",
            BadgeCategory.PRACTICE: "📝 练习",
            BadgeCategory.TRAINING: "💪 训练"
        }
        
        title = QLabel(category_names.get(self.category, self.category.value))
        title.setFont(QFont("Arial", 12, QFont.Bold))
        title.setStyleSheet("color: #333; border: none;")
        layout.addWidget(title)
        
        # 徽章网格
        badges_layout = QHBoxLayout()
        badges_layout.setSpacing(8)
        
        for badge in self.badges:
            earned = badge.id in self.earned_ids
            badge_icon = BadgeIcon(badge, earned)
            badges_layout.addWidget(badge_icon)
        
        badges_layout.addStretch()
        layout.addLayout(badges_layout)


class BadgeDisplay(QWidget):
    """徽章展示组件"""
    
    def __init__(self, badge_manager: BadgeManager, parent=None):
        super().__init__(parent)
        self.badge_manager = badge_manager
        self._count_label = None
        self._content_widget = None
        self._scroll = None
        self._init_ui()
    
    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)
        
        # 标题
        title_layout = QHBoxLayout()
        title_label = QLabel("成就徽章")
        title_label.setFont(QFont("Arial", 14, QFont.Bold))
        title_label.setStyleSheet("color: #333;")
        
        self._count_label = QLabel()
        self._count_label.setFont(QFont("Arial", 11))
        self._count_label.setStyleSheet("color: #666;")
        
        title_layout.addWidget(title_label)
        title_layout.addStretch()
        title_layout.addWidget(self._count_label)
        layout.addLayout(title_layout)
        
        # 滚动区域
        self._scroll = QScrollArea()
        self._scroll.setWidgetResizable(True)
        self._scroll.setStyleSheet("QScrollArea { border: none; }")
        self._scroll.setMaximumHeight(280)
        
        self._content_widget = QWidget()
        self._scroll.setWidget(self._content_widget)
        layout.addWidget(self._scroll)
        
        self._update_content()
    
    def _update_content(self):
        """更新内容区域"""
        # 更新计数
        earned_count = len(self.badge_manager.get_earned_badges())
        total_count = len(self.badge_manager.get_all_badges())
        self._count_label.setText(f"已获得 {earned_count}/{total_count}")
        
        # 重建内容 widget
        old_widget = self._content_widget
        self._content_widget = QWidget()
        
        content_layout = QVBoxLayout(self._content_widget)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(10)
        
        earned_ids = {b.id for b in self.badge_manager.get_earned_badges()}
        
        for category in [BadgeCategory.SPEED, BadgeCategory.ACCURACY, 
                         BadgeCategory.PRACTICE, BadgeCategory.TRAINING]:
            badges = self.badge_manager.get_badges_by_category(category)
            if badges:
                section = BadgeCategorySection(category, badges, earned_ids)
                content_layout.addWidget(section)
        
        content_layout.addStretch()
        
        self._scroll.setWidget(self._content_widget)
        
        if old_widget:
            old_widget.deleteLater()
    
    def refresh(self):
        """刷新徽章显示"""
        self._update_content()
