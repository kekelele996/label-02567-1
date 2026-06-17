"""
主窗口模块

管理应用程序的整体布局和导航。

Requirements: 9.1, 9.2, 9.3, 9.6, 6.1
"""

from typing import Optional

from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont
from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QStackedWidget, QFileDialog,
    QMessageBox, QScrollArea, QGridLayout
)

from keyboard_trainer.achievement_manager import AchievementManager
from keyboard_trainer.data_store import DataStore
from keyboard_trainer.file_handler import FileHandler
from keyboard_trainer.report_generator import ReportGenerator
from keyboard_trainer.test_controller import TestController
from keyboard_trainer.training_controller import TrainingController
from keyboard_trainer.models import Badge, ProficiencyReport, TestResult
from keyboard_trainer.ui.test_view import TestView
from keyboard_trainer.ui.training_view import TrainingView
from keyboard_trainer.ui.report_view import ReportView


class MainWindow(QMainWindow):
    """主窗口类，管理应用程序的整体布局和导航"""
    
    def __init__(self, data_store: Optional[DataStore] = None):
        """初始化主窗口"""
        super().__init__()
        self.data_store = data_store
        self.file_handler = FileHandler()
        self.report_generator = ReportGenerator(data_store)
        self.achievement_manager = AchievementManager(data_store)
        
        self._init_ui()
        self._connect_signals()
    
    def _init_ui(self):
        """初始化 UI"""
        self.setWindowTitle("键盘练习工具")
        self.setMinimumSize(900, 700)
        
        # 设置全局样式
        self.setStyleSheet("""
            QMainWindow {
                background-color: #F5F5F5;
            }
            QPushButton {
                background-color: #4CAF50;
                color: white;
                border: none;
                border-radius: 8px;
                padding: 15px 30px;
                font-size: 14px;
            }
            QPushButton:hover {
                background-color: #45A049;
            }
            QPushButton:pressed {
                background-color: #3D8B40;
            }
        """)
        
        # 中央部件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        
        # 堆叠窗口
        self.stack = QStackedWidget()
        main_layout.addWidget(self.stack)
        
        # 创建各个视图
        self._create_menu_view()
        self._create_test_view()
        self._create_training_view()
        self._create_report_view()
        
        # 显示主菜单
        self.stack.setCurrentIndex(0)
        
        # 初始刷新徽章显示
        self._refresh_badge_display()
    
    def _create_menu_view(self):
        """创建主菜单视图"""
        menu_widget = QWidget()
        layout = QVBoxLayout(menu_widget)
        layout.setSpacing(20)
        layout.setContentsMargins(50, 30, 50, 30)
        
        # 标题
        title = QLabel("键盘练习工具")
        title.setFont(QFont("Arial", 28, QFont.Bold))
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet("color: #333;")
        layout.addWidget(title)
        
        # 副标题
        subtitle = QLabel("提升您的打字技能")
        subtitle.setFont(QFont("Arial", 14))
        subtitle.setAlignment(Qt.AlignCenter)
        subtitle.setStyleSheet("color: #666;")
        layout.addWidget(subtitle)
        
        # 徽章区域
        badge_section = self._create_badge_section()
        layout.addWidget(badge_section)
        
        # 按钮区域
        button_layout = QVBoxLayout()
        button_layout.setSpacing(15)
        
        # 基础测试按钮
        self.basic_test_btn = QPushButton("基础打字测试")
        self.basic_test_btn.setMinimumHeight(60)
        self.basic_test_btn.setFont(QFont("Arial", 14))
        button_layout.addWidget(self.basic_test_btn)
        
        # 针对性训练按钮
        self.training_btn = QPushButton("针对性训练")
        self.training_btn.setMinimumHeight(60)
        self.training_btn.setFont(QFont("Arial", 14))
        self.training_btn.setStyleSheet("""
            QPushButton {
                background-color: #2196F3;
            }
            QPushButton:hover {
                background-color: #1976D2;
            }
        """)
        button_layout.addWidget(self.training_btn)
        
        # 进阶测试按钮
        self.advanced_test_btn = QPushButton("进阶测试（自定义文章）")
        self.advanced_test_btn.setMinimumHeight(60)
        self.advanced_test_btn.setFont(QFont("Arial", 14))
        self.advanced_test_btn.setStyleSheet("""
            QPushButton {
                background-color: #FF9800;
            }
            QPushButton:hover {
                background-color: #F57C00;
            }
        """)
        button_layout.addWidget(self.advanced_test_btn)
        
        layout.addLayout(button_layout)
        
        # 版本信息
        version_label = QLabel("v1.0.0")
        version_label.setAlignment(Qt.AlignCenter)
        version_label.setStyleSheet("color: #999;")
        layout.addWidget(version_label)
        
        self.stack.addWidget(menu_widget)

    def _create_badge_section(self) -> QWidget:
        """创建徽章展示区域"""
        section = QWidget()
        section.setStyleSheet("""
            QWidget {
                background-color: #FFFFFF;
                border-radius: 12px;
                border: 1px solid #E0E0E0;
            }
        """)
        
        section_layout = QVBoxLayout(section)
        section_layout.setContentsMargins(15, 10, 15, 10)
        section_layout.setSpacing(8)
        
        # 标题行
        header_layout = QHBoxLayout()
        badge_title = QLabel("成就徽章")
        badge_title.setFont(QFont("Arial", 14, QFont.Bold))
        badge_title.setStyleSheet("color: #333; border: none; background: transparent;")
        
        self.badge_count_label = QLabel("0/13")
        self.badge_count_label.setFont(QFont("Arial", 12))
        self.badge_count_label.setStyleSheet("color: #666; border: none; background: transparent;")
        
        header_layout.addWidget(badge_title)
        header_layout.addStretch()
        header_layout.addWidget(self.badge_count_label)
        section_layout.addLayout(header_layout)
        
        # 徽章滚动区域
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setFixedHeight(100)
        scroll_area.setStyleSheet("""
            QScrollArea {
                border: none;
                background: transparent;
            }
            QScrollBar:horizontal {
                height: 6px;
                background: #F0F0F0;
                border-radius: 3px;
            }
            QScrollBar::handle:horizontal {
                background: #BDBDBD;
                border-radius: 3px;
            }
        """)
        
        self.badge_container = QWidget()
        self.badge_grid = QGridLayout(self.badge_container)
        self.badge_grid.setSpacing(8)
        scroll_area.setWidget(self.badge_container)
        
        section_layout.addWidget(scroll_area)
        
        return section

    def _refresh_badge_display(self):
        """刷新徽章显示"""
        # 清空现有徽章
        while self.badge_grid.count():
            item = self.badge_grid.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()
        
        all_badges = self.achievement_manager.get_all_badges()
        unlocked_ids = self.achievement_manager.get_unlocked_badge_ids()
        
        # 更新计数
        self.badge_count_label.setText(f"{len(unlocked_ids)}/{len(all_badges)}")
        
        # 按类别排序：已解锁在前
        sorted_badges = sorted(
            all_badges,
            key=lambda b: (b.badge_id not in unlocked_ids, b.category.value, b.badge_id)
        )
        
        # 显示徽章（最多一行）
        col = 0
        for badge in sorted_badges[:13]:
            badge_widget = self._create_badge_widget(badge, badge.badge_id in unlocked_ids)
            self.badge_grid.addWidget(badge_widget, 0, col)
            col += 1

    def _create_badge_widget(self, badge: Badge, unlocked: bool) -> QWidget:
        """创建单个徽章部件"""
        widget = QWidget()
        widget.setFixedSize(70, 80)
        widget.setToolTip(f"{badge.name}\n{badge.description}")
        
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(2, 2, 2, 2)
        layout.setSpacing(2)
        
        # 图标
        icon_label = QLabel(badge.icon)
        icon_label.setAlignment(Qt.AlignCenter)
        icon_label.setFont(QFont("Arial", 24))
        if not unlocked:
            icon_label.setStyleSheet("""
                QLabel {
                    opacity: 0.3;
                    color: #999;
                }
            """)
            icon_label.setProperty("unlocked", False)
        layout.addWidget(icon_label)
        
        # 名称
        name_label = QLabel(badge.name)
        name_label.setAlignment(Qt.AlignCenter)
        name_label.setFont(QFont("Arial", 9))
        name_label.setWordWrap(True)
        if unlocked:
            name_label.setStyleSheet("color: #333;")
        else:
            name_label.setStyleSheet("color: #BDBDBD;")
        layout.addWidget(name_label)
        
        return widget

    def _show_new_badges_popup(self, new_badges: list):
        """显示新解锁徽章的弹窗"""
        if not new_badges:
            return
        
        badge_names = "\n".join([f"  {b.icon}  {b.name}" for b in new_badges])
        QMessageBox.information(
            self,
            "恭喜解锁新成就！",
            f"您解锁了以下徽章：\n\n{badge_names}"
        )
    
    def _create_test_view(self):
        """创建测试视图"""
        self.test_controller = TestController(self.data_store)
        self.test_view = TestView(self.test_controller)
        self.stack.addWidget(self.test_view)
    
    def _create_training_view(self):
        """创建训练视图"""
        self.training_controller = TrainingController(self.data_store)
        self.training_view = TrainingView(self.training_controller)
        self.stack.addWidget(self.training_view)
    
    def _create_report_view(self):
        """创建报告视图"""
        self.report_view = ReportView()
        self.stack.addWidget(self.report_view)
    
    def _connect_signals(self):
        """连接信号"""
        # 主菜单按钮
        self.basic_test_btn.clicked.connect(self.show_basic_test)
        self.training_btn.clicked.connect(self.show_training)
        self.advanced_test_btn.clicked.connect(self.show_advanced_test)
        
        # 测试视图信号
        self.test_view.test_completed.connect(self._on_test_completed)
        self.test_view.back_requested.connect(self._show_menu)
        
        # 训练视图信号
        self.training_view.training_completed.connect(self._on_training_completed)
        self.training_view.back_requested.connect(self._show_menu)
        
        # 报告视图信号
        self.report_view.start_training_requested.connect(self._start_training_with_keys)
        self.report_view.back_requested.connect(self._show_menu)
    
    def show_basic_test(self) -> None:
        """显示基础测试界面"""
        self.stack.setCurrentWidget(self.test_view)
    
    def show_training(self) -> None:
        """显示针对性训练界面"""
        # 获取薄弱按键
        weak_keys = []
        if self.data_store:
            weak_key_objs = self.data_store.get_weak_keys()
            weak_keys = [wk.key for wk in weak_key_objs]
        
        self.training_view.set_weak_keys(weak_keys)
        self.stack.setCurrentWidget(self.training_view)
    
    def show_advanced_test(self) -> None:
        """显示进阶测试界面"""
        # 打开文件选择对话框
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "选择文本文件",
            "",
            "文本文件 (*.txt)"
        )
        
        if not file_path:
            return
        
        # 加载文件
        result = self.file_handler.load_file(file_path)
        
        if not result.success:
            self.show_error(result.error_message)
            return
        
        # 设置测试内容并开始
        self.test_view.set_content(result.content)
        self.stack.setCurrentWidget(self.test_view)
    
    def show_report(self, report: ProficiencyReport) -> None:
        """显示熟练度报告"""
        self.report_view.show_proficiency_report(report)
        self.stack.setCurrentWidget(self.report_view)
    
    def show_error(self, message: str) -> None:
        """显示错误消息"""
        QMessageBox.warning(self, "错误", message)
    
    def _show_menu(self):
        """显示主菜单"""
        self._refresh_badge_display()
        self.stack.setCurrentIndex(0)
    
    def _on_test_completed(self, result: TestResult):
        """测试完成处理"""
        # 检查成就
        new_badges = self.achievement_manager.check_test_achievements(result)
        
        # 生成报告
        report = self.report_generator.generate_proficiency_report(result)
        self.show_report(report)
        
        # 显示新徽章
        if new_badges:
            self._show_new_badges_popup(new_badges)
    
    def _on_training_completed(self):
        """训练完成处理"""
        # 检查成就
        new_badges = self.achievement_manager.check_training_achievements()
        
        # 显示新徽章
        if new_badges:
            self._show_new_badges_popup(new_badges)
        else:
            QMessageBox.information(self, "训练完成", "恭喜完成本次训练！")
        
        self._show_menu()
    
    def _start_training_with_keys(self, weak_keys: list):
        """使用指定薄弱按键开始训练"""
        self.training_view.set_weak_keys(weak_keys)
        self.stack.setCurrentWidget(self.training_view)
