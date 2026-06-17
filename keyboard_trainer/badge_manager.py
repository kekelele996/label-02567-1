"""
徽章管理器模块

管理成就徽章的定义、解锁检测和查询。

Requirements: 10.1, 10.2, 10.3
"""

import logging
from typing import Dict, List, Optional

from keyboard_trainer.data_store import DataStore
from keyboard_trainer.models import (
    BadgeCategory,
    BadgeDefinition,
    EarnedBadge,
    TestResult,
    TestType,
)

logger = logging.getLogger(__name__)


class BadgeManager:
    """徽章管理器，负责徽章定义和解锁检测"""
    
    def __init__(self, data_store: Optional[DataStore] = None):
        """
        初始化徽章管理器
        
        Args:
            data_store: 数据存储实例
        """
        self.data_store = data_store
        self._badges: Dict[str, BadgeDefinition] = {}
        self._define_badges()
    
    def _define_badges(self) -> None:
        """定义所有徽章"""
        
        speed_badges = [
            BadgeDefinition(
                id="speed_20",
                name="初学乍练",
                description="打字速度达到 20 WPM",
                category=BadgeCategory.SPEED,
                icon="🚀",
                threshold_value=20.0,
                color="#4CAF50"
            ),
            BadgeDefinition(
                id="speed_40",
                name="渐入佳境",
                description="打字速度达到 40 WPM",
                category=BadgeCategory.SPEED,
                icon="⚡",
                threshold_value=40.0,
                color="#8BC34A"
            ),
            BadgeDefinition(
                id="speed_60",
                name="轻车熟路",
                description="打字速度达到 60 WPM",
                category=BadgeCategory.SPEED,
                icon="🌟",
                threshold_value=60.0,
                color="#FFC107"
            ),
            BadgeDefinition(
                id="speed_80",
                name="运指如飞",
                description="打字速度达到 80 WPM",
                category=BadgeCategory.SPEED,
                icon="💨",
                threshold_value=80.0,
                color="#FF9800"
            ),
            BadgeDefinition(
                id="speed_100",
                name="键指如神",
                description="打字速度达到 100 WPM",
                category=BadgeCategory.SPEED,
                icon="👑",
                threshold_value=100.0,
                color="#E91E63"
            ),
        ]
        
        accuracy_badges = [
            BadgeDefinition(
                id="accuracy_80",
                name="初窥门径",
                description="准确率达到 80%",
                category=BadgeCategory.ACCURACY,
                icon="🎯",
                threshold_value=0.80,
                color="#4CAF50"
            ),
            BadgeDefinition(
                id="accuracy_90",
                name="准确无误",
                description="准确率达到 90%",
                category=BadgeCategory.ACCURACY,
                icon="🎯",
                threshold_value=0.90,
                color="#8BC34A"
            ),
            BadgeDefinition(
                id="accuracy_95",
                name="精益求精",
                description="准确率达到 95%",
                category=BadgeCategory.ACCURACY,
                icon="🏆",
                threshold_value=0.95,
                color="#FFC107"
            ),
            BadgeDefinition(
                id="accuracy_98",
                name="百发百中",
                description="准确率达到 98%",
                category=BadgeCategory.ACCURACY,
                icon="💎",
                threshold_value=0.98,
                color="#FF9800"
            ),
            BadgeDefinition(
                id="accuracy_99",
                name="毫厘不差",
                description="准确率达到 99%",
                category=BadgeCategory.ACCURACY,
                icon="👑",
                threshold_value=0.99,
                color="#E91E63"
            ),
        ]
        
        practice_badges = [
            BadgeDefinition(
                id="practice_1",
                name="初次尝试",
                description="完成第 1 次测试",
                category=BadgeCategory.PRACTICE,
                icon="🎮",
                threshold_value=1.0,
                color="#2196F3"
            ),
            BadgeDefinition(
                id="practice_10",
                name="坚持不懈",
                description="完成 10 次测试",
                category=BadgeCategory.PRACTICE,
                icon="💪",
                threshold_value=10.0,
                color="#3F51B5"
            ),
            BadgeDefinition(
                id="practice_50",
                name="勤学苦练",
                description="完成 50 次测试",
                category=BadgeCategory.PRACTICE,
                icon="📚",
                threshold_value=50.0,
                color="#673AB7"
            ),
            BadgeDefinition(
                id="practice_100",
                name="百炼成钢",
                description="完成 100 次测试",
                category=BadgeCategory.PRACTICE,
                icon="🔥",
                threshold_value=100.0,
                color="#9C27B0"
            ),
            BadgeDefinition(
                id="practice_500",
                name="键盘大师",
                description="完成 500 次测试",
                category=BadgeCategory.PRACTICE,
                icon="🏅",
                threshold_value=500.0,
                color="#E91E63"
            ),
        ]
        
        training_badges = [
            BadgeDefinition(
                id="training_1",
                name="训练新星",
                description="完成第 1 次针对性训练",
                category=BadgeCategory.TRAINING,
                icon="🌱",
                threshold_value=1.0,
                color="#009688"
            ),
            BadgeDefinition(
                id="training_10",
                name="持之以恒",
                description="完成 10 次针对性训练",
                category=BadgeCategory.TRAINING,
                icon="🌿",
                threshold_value=10.0,
                color="#00BCD4"
            ),
            BadgeDefinition(
                id="training_50",
                name="训练达人",
                description="完成 50 次针对性训练",
                category=BadgeCategory.TRAINING,
                icon="🌳",
                threshold_value=50.0,
                color="#00796B"
            ),
        ]
        
        all_badges = speed_badges + accuracy_badges + practice_badges + training_badges
        for badge in all_badges:
            self._badges[badge.id] = badge
    
    def get_all_badges(self) -> List[BadgeDefinition]:
        """
        获取所有徽章定义
        
        Returns:
            徽章定义列表
        """
        return list(self._badges.values())
    
    def get_badge_by_id(self, badge_id: str) -> Optional[BadgeDefinition]:
        """
        根据 ID 获取徽章定义
        
        Args:
            badge_id: 徽章 ID
            
        Returns:
            徽章定义，如果不存在则返回 None
        """
        return self._badges.get(badge_id)
    
    def get_badges_by_category(self, category: BadgeCategory) -> List[BadgeDefinition]:
        """
        获取指定类别的徽章
        
        Args:
            category: 徽章类别
            
        Returns:
            该类别下的徽章列表（按阈值从小到大排序）
        """
        badges = [b for b in self._badges.values() if b.category == category]
        badges.sort(key=lambda b: b.threshold_value)
        return badges
    
    def get_earned_badges(self) -> List[BadgeDefinition]:
        """
        获取已获得的徽章
        
        Returns:
            已获得的徽章定义列表
        """
        if not self.data_store:
            return []
        
        earned = self.data_store.get_earned_badges()
        earned_badges = []
        for eb in earned:
            badge = self._badges.get(eb.badge_id)
            if badge:
                earned_badges.append(badge)
        return earned_badges
    
    def get_earned_badge_details(self) -> List[tuple]:
        """
        获取已获得徽章的详细信息（包含获得时间）
        
        Returns:
            (BadgeDefinition, EarnedBadge) 元组列表
        """
        if not self.data_store:
            return []
        
        earned = self.data_store.get_earned_badges()
        result = []
        for eb in earned:
            badge = self._badges.get(eb.badge_id)
            if badge:
                result.append((badge, eb))
        return result
    
    def check_test_badges(self, result: TestResult) -> List[BadgeDefinition]:
        """
        检查测试结果可以解锁哪些徽章
        
        注意：调用此方法前，测试结果必须已经保存到数据库中。
        
        Args:
            result: 测试结果
            
        Returns:
            新解锁的徽章列表
        """
        if not self.data_store:
            return []
        
        newly_earned: List[BadgeDefinition] = []
        
        best_wpm = self.data_store.get_best_wpm()
        best_accuracy = self.data_store.get_best_accuracy()
        test_count = self.data_store.get_test_count()
        
        current_wpm = max(best_wpm, result.wpm)
        current_accuracy = max(best_accuracy, result.accuracy)
        current_count = test_count
        
        # 检查速度徽章
        for badge in self.get_badges_by_category(BadgeCategory.SPEED):
            if current_wpm >= badge.threshold_value:
                if not self.data_store.has_badge(badge.id):
                    if self.data_store.earn_badge(badge.id, result.id):
                        newly_earned.append(badge)
        
        # 检查准确率徽章
        for badge in self.get_badges_by_category(BadgeCategory.ACCURACY):
            if current_accuracy >= badge.threshold_value:
                if not self.data_store.has_badge(badge.id):
                    if self.data_store.earn_badge(badge.id, result.id):
                        newly_earned.append(badge)
        
        # 检查练习次数徽章
        for badge in self.get_badges_by_category(BadgeCategory.PRACTICE):
            if current_count >= badge.threshold_value:
                if not self.data_store.has_badge(badge.id):
                    if self.data_store.earn_badge(badge.id, result.id):
                        newly_earned.append(badge)
        
        if newly_earned:
            logger.info(f"New badges earned from test: {[b.name for b in newly_earned]}")
        
        return newly_earned
    
    def check_training_badges(self) -> List[BadgeDefinition]:
        """
        检查训练次数可以解锁哪些徽章
        
        注意：调用此方法前，训练会话必须已经保存到数据库中。
        
        Returns:
            新解锁的徽章列表
        """
        if not self.data_store:
            return []
        
        newly_earned: List[BadgeDefinition] = []
        
        training_count = self.data_store.get_training_count()
        current_count = training_count
        
        for badge in self.get_badges_by_category(BadgeCategory.TRAINING):
            if current_count >= badge.threshold_value:
                if not self.data_store.has_badge(badge.id):
                    if self.data_store.earn_badge(badge.id):
                        newly_earned.append(badge)
        
        if newly_earned:
            logger.info(f"New badges earned from training: {[b.name for b in newly_earned]}")
        
        return newly_earned
    
    def get_progress(self, category: BadgeCategory) -> Dict[str, float]:
        """
        获取各类徽章的进度
        
        Args:
            category: 徽章类别
            
        Returns:
            每个徽章的完成进度 (0.0 - 1.0)
        """
        if not self.data_store:
            return {}
        
        badges = self.get_badges_by_category(category)
        progress = {}
        
        current_value = 0.0
        
        if category == BadgeCategory.SPEED:
            current_value = self.data_store.get_best_wpm()
        elif category == BadgeCategory.ACCURACY:
            current_value = self.data_store.get_best_accuracy()
        elif category == BadgeCategory.PRACTICE:
            current_value = float(self.data_store.get_test_count())
        elif category == BadgeCategory.TRAINING:
            current_value = float(self.data_store.get_training_count())
        
        for badge in badges:
            if self.data_store.has_badge(badge.id):
                progress[badge.id] = 1.0
            else:
                if badge.threshold_value > 0:
                    progress[badge.id] = min(current_value / badge.threshold_value, 0.99)
                else:
                    progress[badge.id] = 0.0
        
        return progress
