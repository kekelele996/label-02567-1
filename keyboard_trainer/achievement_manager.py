"""
成就徽章管理器模块

管理徽章定义、解锁判定逻辑。

Requirements: 1.1, 1.2
"""

import logging
from typing import Dict, List, Optional

from keyboard_trainer.data_store import DataStore
from keyboard_trainer.models import (
    Badge,
    BadgeCategory,
    BadgeUnlock,
    TestResult,
    TestType,
)

logger = logging.getLogger(__name__)


BADGE_DEFINITIONS: Dict[str, Badge] = {
    "first_test": Badge(
        badge_id="first_test",
        name="初次尝试",
        description="完成第一次打字测试",
        category=BadgeCategory.MILESTONE,
        icon="🌟",
    ),
    "speed_20_wpm": Badge(
        badge_id="speed_20_wpm",
        name="新手启航",
        description="打字速度达到 20 WPM",
        category=BadgeCategory.SPEED,
        icon="🚀",
    ),
    "speed_40_wpm": Badge(
        badge_id="speed_40_wpm",
        name="熟练能手",
        description="打字速度达到 40 WPM",
        category=BadgeCategory.SPEED,
        icon="⚡",
    ),
    "speed_60_wpm": Badge(
        badge_id="speed_60_wpm",
        name="键盘达人",
        description="打字速度达到 60 WPM",
        category=BadgeCategory.SPEED,
        icon="🏆",
    ),
    "speed_80_wpm": Badge(
        badge_id="speed_80_wpm",
        name="闪电手指",
        description="打字速度达到 80 WPM",
        category=BadgeCategory.SPEED,
        icon="💎",
    ),
    "accuracy_90": Badge(
        badge_id="accuracy_90",
        name="精准射手",
        description="测试准确率达到 90%",
        category=BadgeCategory.ACCURACY,
        icon="🎯",
    ),
    "accuracy_95": Badge(
        badge_id="accuracy_95",
        name="完美主义",
        description="测试准确率达到 95%",
        category=BadgeCategory.ACCURACY,
        icon="💯",
    ),
    "accuracy_99": Badge(
        badge_id="accuracy_99",
        name="零失误大师",
        description="测试准确率达到 99%",
        category=BadgeCategory.ACCURACY,
        icon="👑",
    ),
    "training_1": Badge(
        badge_id="training_1",
        name="训练新手",
        description="完成 1 次针对性训练",
        category=BadgeCategory.TRAINING,
        icon="📚",
    ),
    "training_5": Badge(
        badge_id="training_5",
        name="勤奋学员",
        description="完成 5 次针对性训练",
        category=BadgeCategory.TRAINING,
        icon="📖",
    ),
    "training_10": Badge(
        badge_id="training_10",
        name="训练狂人",
        description="完成 10 次针对性训练",
        category=BadgeCategory.TRAINING,
        icon="🔥",
    ),
    "tests_10": Badge(
        badge_id="tests_10",
        name="测试达人",
        description="完成 10 次打字测试",
        category=BadgeCategory.MILESTONE,
        icon="🎖️",
    ),
    "perfect_basic": Badge(
        badge_id="perfect_basic",
        name="基础完美",
        description="在基础测试中获得 100% 准确率",
        category=BadgeCategory.ACCURACY,
        icon="✅",
    ),
}


class AchievementManager:
    """成就徽章管理器"""

    def __init__(self, data_store: Optional[DataStore] = None):
        """
        初始化成就管理器

        Args:
            data_store: 数据存储实例
        """
        self.data_store = data_store
        self._badges = BADGE_DEFINITIONS

    def get_all_badges(self) -> List[Badge]:
        """
        获取所有徽章定义

        Returns:
            所有徽章列表
        """
        return list(self._badges.values())

    def get_badge(self, badge_id: str) -> Optional[Badge]:
        """
        根据 ID 获取徽章定义

        Args:
            badge_id: 徽章 ID

        Returns:
            徽章对象，不存在则返回 None
        """
        return self._badges.get(badge_id)

    def get_unlocked_badges(self) -> List[BadgeUnlock]:
        """
        获取所有已解锁的徽章

        Returns:
            已解锁徽章列表
        """
        if not self.data_store:
            return []
        return self.data_store.get_unlocked_badges()

    def get_unlocked_badge_ids(self) -> set:
        """
        获取所有已解锁徽章的 ID 集合

        Returns:
            已解锁徽章 ID 集合
        """
        unlocked = self.get_unlocked_badges()
        return {u.badge_id for u in unlocked}

    def check_test_achievements(self, result: TestResult) -> List[Badge]:
        """
        检查测试结果触发的成就

        Args:
            result: 测试结果

        Returns:
            本次新解锁的徽章列表
        """
        newly_unlocked = []
        unlocked_ids = self.get_unlocked_badge_ids()

        # 首次测试
        if "first_test" not in unlocked_ids:
            history = self._get_test_count()
            if history >= 1:
                newly_unlocked.append(self._badges["first_test"])

        # 速度类徽章
        speed_badges = [
            ("speed_20_wpm", 20),
            ("speed_40_wpm", 40),
            ("speed_60_wpm", 60),
            ("speed_80_wpm", 80),
        ]
        for badge_id, threshold in speed_badges:
            if badge_id not in unlocked_ids and result.wpm >= threshold:
                newly_unlocked.append(self._badges[badge_id])

        # 准确率类徽章
        accuracy_badges = [
            ("accuracy_90", 0.90),
            ("accuracy_95", 0.95),
            ("accuracy_99", 0.99),
        ]
        for badge_id, threshold in accuracy_badges:
            if badge_id not in unlocked_ids and result.accuracy >= threshold:
                newly_unlocked.append(self._badges[badge_id])

        # 基础测试完美
        if ("perfect_basic" not in unlocked_ids
                and result.test_type == TestType.BASIC
                and result.accuracy >= 1.0):
            newly_unlocked.append(self._badges["perfect_basic"])

        # 测试次数里程碑
        test_count_badges = [
            ("tests_10", 10),
        ]
        current_count = self._get_test_count()
        for badge_id, threshold in test_count_badges:
            if badge_id not in unlocked_ids and current_count >= threshold:
                newly_unlocked.append(self._badges[badge_id])

        # 保存新解锁的徽章
        for badge in newly_unlocked:
            self._unlock_badge(badge.badge_id, result.id)

        return newly_unlocked

    def check_training_achievements(self) -> List[Badge]:
        """
        检查训练完成触发的成就

        Returns:
            本次新解锁的徽章列表
        """
        newly_unlocked = []
        unlocked_ids = self.get_unlocked_badge_ids()
        training_count = self._get_training_count()

        training_badges = [
            ("training_1", 1),
            ("training_5", 5),
            ("training_10", 10),
        ]
        for badge_id, threshold in training_badges:
            if badge_id not in unlocked_ids and training_count >= threshold:
                newly_unlocked.append(self._badges[badge_id])

        # 保存新解锁的徽章
        for badge in newly_unlocked:
            self._unlock_badge(badge.badge_id, None)

        return newly_unlocked

    def _unlock_badge(self, badge_id: str, test_result_id: Optional[str] = None) -> bool:
        """
        解锁徽章

        Args:
            badge_id: 徽章 ID
            test_result_id: 关联的测试结果 ID

        Returns:
            是否成功解锁
        """
        if not self.data_store:
            return False
        return self.data_store.save_badge_unlock(badge_id, test_result_id)

    def _get_test_count(self) -> int:
        """
        获取已完成的测试总数

        Returns:
            测试总数
        """
        if not self.data_store:
            return 0
        return self.data_store.get_test_count()

    def _get_training_count(self) -> int:
        """
        获取已完成的训练总数

        Returns:
            训练总数
        """
        if not self.data_store:
            return 0
        return self.data_store.get_training_count()

    def get_badge_progress(self) -> Dict[str, Dict]:
        """
        获取各徽章的进度信息

        Returns:
            徽章ID -> {current, target, description}
        """
        progress = {}
        test_count = self._get_test_count()
        training_count = self._get_training_count()

        history = self.data_store.get_test_history(limit=1000) if self.data_store else []
        best_wpm = max((r.wpm for r in history), default=0)
        best_accuracy = max((r.accuracy for r in history), default=0)

        progress_map = {
            "first_test": (test_count, 1, "完成第一次测试"),
            "speed_20_wpm": (best_wpm, 20, "WPM 达到 20"),
            "speed_40_wpm": (best_wpm, 40, "WPM 达到 40"),
            "speed_60_wpm": (best_wpm, 60, "WPM 达到 60"),
            "speed_80_wpm": (best_wpm, 80, "WPM 达到 80"),
            "accuracy_90": (best_accuracy * 100, 90, "准确率达到 90%"),
            "accuracy_95": (best_accuracy * 100, 95, "准确率达到 95%"),
            "accuracy_99": (best_accuracy * 100, 99, "准确率达到 99%"),
            "training_1": (training_count, 1, "完成 1 次训练"),
            "training_5": (training_count, 5, "完成 5 次训练"),
            "training_10": (training_count, 10, "完成 10 次训练"),
            "tests_10": (test_count, 10, "完成 10 次测试"),
            "perfect_basic": (best_accuracy * 100, 100, "基础测试 100% 准确率"),
        }

        for badge_id, (current, target, desc) in progress_map.items():
            progress[badge_id] = {
                "current": round(current, 2),
                "target": target,
                "description": desc,
                "unlocked": badge_id in self.get_unlocked_badge_ids(),
            }

        return progress
