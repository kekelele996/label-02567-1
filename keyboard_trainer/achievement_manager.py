"""
成就徽章管理器模块

管理徽章定义、解锁条件检查和徽章获取。

Requirements: 8.1, 8.2
"""

from typing import Dict, List, Optional

from keyboard_trainer.data_store import DataStore
from keyboard_trainer.models import (
    BadgeCategory,
    BadgeDefinition,
    EarnedBadge,
    TestResult,
    TestType,
)


class AchievementManager:
    """成就徽章管理器，负责徽章定义和解锁检查"""

    def __init__(self, data_store: Optional[DataStore] = None):
        """
        初始化成就徽章管理器
        
        Args:
            data_store: 数据存储实例
        """
        self.data_store = data_store
        self._badge_definitions: Dict[str, BadgeDefinition] = {}
        self._init_badge_definitions()

    def _init_badge_definitions(self) -> None:
        """初始化所有徽章定义"""
        badges = [
            # 速度类徽章
            BadgeDefinition(
                badge_id="speed_bronze",
                name="速度新秀",
                description="打字速度达到 20 WPM",
                category=BadgeCategory.SPEED,
                icon_symbol="🥉",
                color="#CD7F32",
            ),
            BadgeDefinition(
                badge_id="speed_silver",
                name="速度达人",
                description="打字速度达到 40 WPM",
                category=BadgeCategory.SPEED,
                icon_symbol="🥈",
                color="#C0C0C0",
            ),
            BadgeDefinition(
                badge_id="speed_gold",
                name="速度大师",
                description="打字速度达到 60 WPM",
                category=BadgeCategory.SPEED,
                icon_symbol="🥇",
                color="#FFD700",
            ),
            # 准确率类徽章
            BadgeDefinition(
                badge_id="accuracy_bronze",
                name="精准新手",
                description="测试准确率达到 80%",
                category=BadgeCategory.ACCURACY,
                icon_symbol="🎯",
                color="#CD7F32",
            ),
            BadgeDefinition(
                badge_id="accuracy_silver",
                name="精准能手",
                description="测试准确率达到 90%",
                category=BadgeCategory.ACCURACY,
                icon_symbol="🎯",
                color="#C0C0C0",
            ),
            BadgeDefinition(
                badge_id="accuracy_gold",
                name="精准大师",
                description="测试准确率达到 98%",
                category=BadgeCategory.ACCURACY,
                icon_symbol="🎯",
                color="#FFD700",
            ),
            # 里程碑类徽章
            BadgeDefinition(
                badge_id="first_test",
                name="初次尝试",
                description="完成第一次打字测试",
                category=BadgeCategory.MILESTONE,
                icon_symbol="🌟",
                color="#9C27B0",
            ),
            BadgeDefinition(
                badge_id="perfect_test",
                name="完美表现",
                description="在一次测试中达到 100% 准确率",
                category=BadgeCategory.MILESTONE,
                icon_symbol="💎",
                color="#E91E63",
            ),
            BadgeDefinition(
                badge_id="first_training",
                name="训练起步",
                description="完成第一次针对性训练",
                category=BadgeCategory.MILESTONE,
                icon_symbol="💪",
                color="#4CAF50",
            ),
            # 练习次数类徽章
            BadgeDefinition(
                badge_id="practice_10",
                name="勤学苦练",
                description="累计完成 10 次测试或训练",
                category=BadgeCategory.PRACTICE,
                icon_symbol="📚",
                color="#2196F3",
            ),
            BadgeDefinition(
                badge_id="practice_50",
                name="熟能生巧",
                description="累计完成 50 次测试或训练",
                category=BadgeCategory.PRACTICE,
                icon_symbol="🔥",
                color="#FF5722",
            ),
            BadgeDefinition(
                badge_id="practice_100",
                name="百炼成钢",
                description="累计完成 100 次测试或训练",
                category=BadgeCategory.PRACTICE,
                icon_symbol="🏆",
                color="#FFD700",
            ),
        ]

        for badge in badges:
            self._badge_definitions[badge.badge_id] = badge

    def get_all_badges(self) -> List[BadgeDefinition]:
        """
        获取所有徽章定义
        
        Returns:
            所有徽章定义列表
        """
        return list(self._badge_definitions.values())

    def get_badge_by_id(self, badge_id: str) -> Optional[BadgeDefinition]:
        """
        根据ID获取徽章定义
        
        Args:
            badge_id: 徽章ID
            
        Returns:
            徽章定义，如果不存在则返回 None
        """
        return self._badge_definitions.get(badge_id)

    def get_earned_badges(self) -> List[EarnedBadge]:
        """
        获取所有已获得的徽章
        
        Returns:
            已获得徽章列表
        """
        if not self.data_store:
            return []
        return self.data_store.get_earned_badges()

    def check_and_unlock_badges(self, test_result: TestResult) -> List[BadgeDefinition]:
        """
        检查并解锁符合条件的徽章
        
        Args:
            test_result: 测试结果
            
        Returns:
            本次新解锁的徽章列表
        """
        if not self.data_store:
            return []

        newly_unlocked: List[BadgeDefinition] = []
        earned_badge_ids = {eb.badge_id for eb in self.get_earned_badges()}

        for badge_id, badge_def in self._badge_definitions.items():
            if badge_id in earned_badge_ids:
                continue

            if self._check_badge_condition(badge_id, test_result):
                earned = EarnedBadge(
                    badge_id=badge_id,
                    earned_at=test_result.timestamp,
                    test_result_id=test_result.id,
                )
                if self.data_store.save_earned_badge(earned):
                    newly_unlocked.append(badge_def)

        return newly_unlocked

    def _check_badge_condition(self, badge_id: str, test_result: TestResult) -> bool:
        """
        检查单个徽章的解锁条件
        
        Args:
            badge_id: 徽章ID
            test_result: 测试结果
            
        Returns:
            是否满足解锁条件
        """
        if badge_id == "speed_bronze":
            return test_result.wpm >= 20
        elif badge_id == "speed_silver":
            return test_result.wpm >= 40
        elif badge_id == "speed_gold":
            return test_result.wpm >= 60
        elif badge_id == "accuracy_bronze":
            return test_result.accuracy >= 0.80
        elif badge_id == "accuracy_silver":
            return test_result.accuracy >= 0.90
        elif badge_id == "accuracy_gold":
            return test_result.accuracy >= 0.98
        elif badge_id == "first_test":
            return self._is_first_test()
        elif badge_id == "perfect_test":
            return test_result.accuracy >= 1.0 and test_result.total_characters >= 10
        elif badge_id == "first_training":
            return test_result.test_type == TestType.TRAINING and self._is_first_training()
        elif badge_id == "practice_10":
            return self._get_total_practice_count() >= 10
        elif badge_id == "practice_50":
            return self._get_total_practice_count() >= 50
        elif badge_id == "practice_100":
            return self._get_total_practice_count() >= 100
        return False

    def _is_first_test(self) -> bool:
        """检查是否是第一次测试"""
        if not self.data_store:
            return False
        history = self.data_store.get_test_history(limit=2)
        return len(history) <= 1

    def _is_first_training(self) -> bool:
        """检查是否是第一次训练"""
        if not self.data_store:
            return False
        history = self.data_store.get_test_history(limit=100)
        training_count = sum(
            1 for r in history if r.test_type == TestType.TRAINING
        )
        return training_count <= 1

    def _get_total_practice_count(self) -> int:
        """获取累计练习次数（测试+训练）"""
        if not self.data_store:
            return 0
        history = self.data_store.get_test_history(limit=1000)
        return len(history)

    def get_unlocked_count(self) -> int:
        """
        获取已解锁徽章数量
        
        Returns:
            已解锁徽章数量
        """
        return len(self.get_earned_badges())

    def get_total_badge_count(self) -> int:
        """
        获取徽章总数
        
        Returns:
            徽章总数
        """
        return len(self._badge_definitions)
