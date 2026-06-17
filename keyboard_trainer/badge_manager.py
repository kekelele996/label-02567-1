"""
成就徽章管理模块

定义徽章规则并在测试/训练达标后自动解锁里程碑。

复用 DataStore 的查询方法和 TestResult 数据进行解锁判定，
不引入任何外部服务。
"""

import logging
from datetime import datetime
from typing import Callable, List, Optional

from keyboard_trainer.data_store import DataStore
from keyboard_trainer.models import Badge, BadgeCategory, TestResult

logger = logging.getLogger(__name__)


BADGE_DEFINITIONS: List[Badge] = [
    Badge(
        id="first_test",
        name="初出茅庐",
        description="完成第一次打字测试",
        category=BadgeCategory.TEST,
        icon="\U0001F31F",
    ),
    Badge(
        id="sharpshooter",
        name="精准射手",
        description="在测试中准确率达到 95%",
        category=BadgeCategory.TEST,
        icon="\U0001F3AF",
    ),
    Badge(
        id="speed_demon",
        name="疾风快手",
        description="在测试中速度达到 60 WPM",
        category=BadgeCategory.TEST,
        icon="\u26A1",
    ),
    Badge(
        id="perfectionist",
        name="完美主义",
        description="在测试中准确率达到 99%",
        category=BadgeCategory.TEST,
        icon="\U0001F48E",
    ),
    Badge(
        id="persistent",
        name="持之以恒",
        description="累计完成 5 次测试",
        category=BadgeCategory.MILESTONE,
        icon="\U0001F525",
    ),
    Badge(
        id="training_master",
        name="训练达人",
        description="累计完成 3 次针对性训练",
        category=BadgeCategory.TRAINING,
        icon="\U0001F3CB",
    ),
    Badge(
        id="key_master",
        name="全键精通",
        description="在测试后无薄弱按键",
        category=BadgeCategory.TEST,
        icon="\U0001F511",
    ),
    Badge(
        id="advanced_challenger",
        name="进阶挑战",
        description="完成一次进阶测试（自定义文章）",
        category=BadgeCategory.TEST,
        icon="\U0001F680",
    ),
]


class BadgeManager:
    """成就徽章管理器，负责检测和解锁徽章"""

    def __init__(self, data_store: Optional[DataStore] = None):
        self.data_store = data_store
        self._checkers: List[Callable[[TestResult], List[str]]] = [
            self._check_test_result_badges,
        ]

    def get_all_badges(self) -> List[Badge]:
        """
        获取所有徽章定义及其解锁状态

        Returns:
            包含解锁状态的完整徽章列表
        """
        unlocked_map = {}
        if self.data_store:
            for badge in self.data_store.get_badges():
                unlocked_map[badge.id] = badge

        result = []
        for definition in BADGE_DEFINITIONS:
            if definition.id in unlocked_map:
                result.append(unlocked_map[definition.id])
            else:
                result.append(Badge(
                    id=definition.id,
                    name=definition.name,
                    description=definition.description,
                    category=definition.category,
                    icon=definition.icon,
                    unlocked_at=None,
                ))
        return result

    def check_and_unlock(self, test_result: TestResult) -> List[Badge]:
        """
        根据测试结果检测并解锁新徽章

        Args:
            test_result: 刚完成的测试结果

        Returns:
            本次新解锁的徽章列表
        """
        if not self.data_store:
            return []

        newly_unlocked = []
        for checker in self._checkers:
            badge_ids = checker(test_result)
            for badge_id in badge_ids:
                if not self.data_store.is_badge_unlocked(badge_id):
                    badge = self._unlock_badge(badge_id)
                    if badge:
                        newly_unlocked.append(badge)

        return newly_unlocked

    def check_and_unlock_training(self) -> List[Badge]:
        """
        训练完成后检测并解锁徽章

        训练记录已由 TrainingController.finish_training() 持久化，
        此处从 DataStore 读取真实累计次数判定徽章。

        Returns:
            本次新解锁的徽章列表
        """
        if not self.data_store:
            return []

        newly_unlocked = []
        training_count = self.data_store.get_training_count()

        if training_count >= 3 and not self.data_store.is_badge_unlocked("training_master"):
            badge = self._unlock_badge("training_master")
            if badge:
                newly_unlocked.append(badge)

        return newly_unlocked

    def _check_test_result_badges(self, result: TestResult) -> List[str]:
        """根据单次测试结果判定可解锁的徽章 ID"""
        earned = []

        earned.append("first_test")

        if result.accuracy >= 0.95:
            earned.append("sharpshooter")
        if result.accuracy >= 0.99:
            earned.append("perfectionist")
        if result.wpm >= 60:
            earned.append("speed_demon")

        has_no_weak_keys = all(
            not stats.is_weak for stats in result.key_statistics.values()
        )
        if has_no_weak_keys and result.key_statistics:
            earned.append("key_master")

        if result.test_type.value == "advanced":
            earned.append("advanced_challenger")

        if self.data_store and self.data_store.get_test_count() >= 5:
            earned.append("persistent")

        return earned

    def _unlock_badge(self, badge_id: str) -> Optional[Badge]:
        """解锁指定徽章并持久化"""
        definition = next(
            (b for b in BADGE_DEFINITIONS if b.id == badge_id), None
        )
        if definition is None:
            return None

        badge = Badge(
            id=definition.id,
            name=definition.name,
            description=definition.description,
            category=definition.category,
            icon=definition.icon,
            unlocked_at=datetime.now(),
        )

        if self.data_store and self.data_store.save_badge(badge):
            logger.info(f"Badge unlocked: {badge.name} ({badge.id})")
            return badge

        return None
