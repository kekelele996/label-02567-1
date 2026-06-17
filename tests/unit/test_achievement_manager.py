"""
AchievementManager 单元测试

测试成就徽章管理器的基本功能，包括徽章定义、解锁检查和数据存储。

Requirements: 8.1, 8.2
"""

import pytest
from datetime import datetime
from pathlib import Path
from typing import Dict
import uuid

from keyboard_trainer.achievement_manager import AchievementManager
from keyboard_trainer.data_store import DataStore
from keyboard_trainer.models import (
    BadgeCategory,
    BadgeDefinition,
    EarnedBadge,
    KeyStatistics,
    TestResult,
    TestType,
)


class TestAchievementManagerInitialization:
    """测试 AchievementManager 初始化功能"""

    def test_creates_manager_with_data_store(self, temp_db_path: Path):
        """测试使用数据存储创建管理器"""
        store = DataStore(str(temp_db_path))
        manager = AchievementManager(store)
        assert manager.data_store is store
        store.close()

    def test_creates_manager_without_data_store(self):
        """测试不使用数据存储创建管理器"""
        manager = AchievementManager(None)
        assert manager.data_store is None

    def test_initializes_all_badge_definitions(self, temp_db_path: Path):
        """测试所有徽章定义都被初始化"""
        store = DataStore(str(temp_db_path))
        manager = AchievementManager(store)
        
        badges = manager.get_all_badges()
        assert len(badges) == 12
        
        # 检查各类别数量
        speed_badges = [b for b in badges if b.category == BadgeCategory.SPEED]
        accuracy_badges = [b for b in badges if b.category == BadgeCategory.ACCURACY]
        milestone_badges = [b for b in badges if b.category == BadgeCategory.MILESTONE]
        practice_badges = [b for b in badges if b.category == BadgeCategory.PRACTICE]
        
        assert len(speed_badges) == 3
        assert len(accuracy_badges) == 3
        assert len(milestone_badges) == 3
        assert len(practice_badges) == 3
        
        store.close()

    def test_get_total_badge_count(self, temp_db_path: Path):
        """测试获取徽章总数"""
        store = DataStore(str(temp_db_path))
        manager = AchievementManager(store)
        assert manager.get_total_badge_count() == 12
        store.close()


class TestBadgeRetrieval:
    """测试徽章获取功能"""

    @pytest.fixture
    def manager(self, temp_db_path: Path) -> AchievementManager:
        """创建 AchievementManager 实例"""
        store = DataStore(str(temp_db_path))
        mgr = AchievementManager(store)
        yield mgr
        store.close()

    def test_get_badge_by_id_existing(self, manager: AchievementManager):
        """测试获取存在的徽章"""
        badge = manager.get_badge_by_id("speed_bronze")
        assert badge is not None
        assert badge.badge_id == "speed_bronze"
        assert badge.name == "速度新秀"
        assert badge.category == BadgeCategory.SPEED

    def test_get_badge_by_id_nonexistent(self, manager: AchievementManager):
        """测试获取不存在的徽章"""
        badge = manager.get_badge_by_id("nonexistent_badge")
        assert badge is None

    def test_get_all_badges_returns_list(self, manager: AchievementManager):
        """测试获取所有徽章返回列表"""
        badges = manager.get_all_badges()
        assert isinstance(badges, list)
        assert all(isinstance(b, BadgeDefinition) for b in badges)

    def test_get_earned_badges_empty(self, manager: AchievementManager):
        """测试初始状态下没有已获得的徽章"""
        earned = manager.get_earned_badges()
        assert earned == []

    def test_get_unlocked_count_zero(self, manager: AchievementManager):
        """测试初始解锁数量为 0"""
        assert manager.get_unlocked_count() == 0


class TestBadgeUnlockConditions:
    """测试徽章解锁条件"""

    @pytest.fixture
    def manager(self, temp_db_path: Path) -> AchievementManager:
        """创建 AchievementManager 实例"""
        store = DataStore(str(temp_db_path))
        mgr = AchievementManager(store)
        yield mgr
        store.close()

    def create_test_result(
        self,
        wpm: float = 30,
        accuracy: float = 0.85,
        test_type: TestType = TestType.BASIC,
        total_chars: int = 100,
    ) -> TestResult:
        """创建测试结果"""
        correct_chars = int(total_chars * accuracy)
        return TestResult(
            id=str(uuid.uuid4()),
            test_type=test_type,
            timestamp=datetime.now(),
            duration=60.0,
            total_characters=total_chars,
            correct_characters=correct_chars,
            wpm=wpm,
            cpm=wpm * 5,
            accuracy=accuracy,
            key_statistics={},
            keystrokes=[],
        )

    def test_speed_bronze_unlock(self, manager: AchievementManager):
        """测试速度铜牌解锁条件"""
        result = self.create_test_result(wpm=20)
        manager.data_store.save_test_result(result)
        new_badges = manager.check_and_unlock_badges(result)
        badge_ids = {b.badge_id for b in new_badges}
        assert "speed_bronze" in badge_ids

    def test_speed_bronze_not_unlocked_below_threshold(self, manager: AchievementManager):
        """测试速度铜牌在阈值以下不解锁"""
        result = self.create_test_result(wpm=19)
        # 先保存一些结果让 first_test 等不影响
        for i in range(3):
            r = self.create_test_result(wpm=10, accuracy=0.5)
            manager.data_store.save_test_result(r)
            manager.check_and_unlock_badges(r)
        
        new_badges = manager.check_and_unlock_badges(result)
        badge_ids = {b.badge_id for b in new_badges}
        assert "speed_bronze" not in badge_ids

    def test_speed_silver_unlock(self, manager: AchievementManager):
        """测试速度银牌解锁条件"""
        # 先解锁铜牌
        result1 = self.create_test_result(wpm=25)
        manager.data_store.save_test_result(result1)
        manager.check_and_unlock_badges(result1)
        
        result2 = self.create_test_result(wpm=40)
        manager.data_store.save_test_result(result2)
        new_badges = manager.check_and_unlock_badges(result2)
        badge_ids = {b.badge_id for b in new_badges}
        assert "speed_silver" in badge_ids

    def test_speed_gold_unlock(self, manager: AchievementManager):
        """测试速度金牌解锁条件"""
        result = self.create_test_result(wpm=60)
        manager.data_store.save_test_result(result)
        new_badges = manager.check_and_unlock_badges(result)
        badge_ids = {b.badge_id for b in new_badges}
        assert "speed_gold" in badge_ids

    def test_accuracy_bronze_unlock(self, manager: AchievementManager):
        """测试准确率铜牌解锁条件"""
        result = self.create_test_result(accuracy=0.80)
        manager.data_store.save_test_result(result)
        new_badges = manager.check_and_unlock_badges(result)
        badge_ids = {b.badge_id for b in new_badges}
        assert "accuracy_bronze" in badge_ids

    def test_accuracy_silver_unlock(self, manager: AchievementManager):
        """测试准确率银牌解锁条件"""
        # 先解锁铜牌
        result1 = self.create_test_result(accuracy=0.85)
        manager.data_store.save_test_result(result1)
        manager.check_and_unlock_badges(result1)
        
        result2 = self.create_test_result(accuracy=0.90)
        manager.data_store.save_test_result(result2)
        new_badges = manager.check_and_unlock_badges(result2)
        badge_ids = {b.badge_id for b in new_badges}
        assert "accuracy_silver" in badge_ids

    def test_accuracy_gold_unlock(self, manager: AchievementManager):
        """测试准确率金牌解锁条件"""
        result = self.create_test_result(accuracy=0.98)
        manager.data_store.save_test_result(result)
        new_badges = manager.check_and_unlock_badges(result)
        badge_ids = {b.badge_id for b in new_badges}
        assert "accuracy_gold" in badge_ids

    def test_perfect_test_unlock(self, manager: AchievementManager):
        """测试完美表现徽章解锁条件"""
        result = self.create_test_result(accuracy=1.0, total_chars=50)
        manager.data_store.save_test_result(result)
        new_badges = manager.check_and_unlock_badges(result)
        badge_ids = {b.badge_id for b in new_badges}
        assert "perfect_test" in badge_ids

    def test_perfect_test_not_unlocked_with_few_chars(self, manager: AchievementManager):
        """测试完美表现徽章在字符数不足时不解锁"""
        result = self.create_test_result(accuracy=1.0, total_chars=5)
        manager.data_store.save_test_result(result)
        new_badges = manager.check_and_unlock_badges(result)
        badge_ids = {b.badge_id for b in new_badges}
        assert "perfect_test" not in badge_ids

    def test_first_test_unlock(self, manager: AchievementManager):
        """测试初次测试徽章解锁"""
        result = self.create_test_result()
        manager.data_store.save_test_result(result)
        new_badges = manager.check_and_unlock_badges(result)
        badge_ids = {b.badge_id for b in new_badges}
        assert "first_test" in badge_ids

    def test_first_training_unlock(self, manager: AchievementManager):
        """测试训练起步徽章解锁"""
        result = self.create_test_result(test_type=TestType.TRAINING)
        manager.data_store.save_test_result(result)
        new_badges = manager.check_and_unlock_badges(result)
        badge_ids = {b.badge_id for b in new_badges}
        assert "first_training" in badge_ids

    def test_first_training_not_unlocked_for_basic_test(self, manager: AchievementManager):
        """测试基础测试不解锁训练起步徽章"""
        result = self.create_test_result(test_type=TestType.BASIC)
        manager.data_store.save_test_result(result)
        new_badges = manager.check_and_unlock_badges(result)
        badge_ids = {b.badge_id for b in new_badges}
        assert "first_training" not in badge_ids

    def test_practice_10_unlock(self, manager: AchievementManager):
        """测试勤学苦练徽章解锁"""
        for i in range(10):
            result = self.create_test_result(wpm=20 + i)
            manager.data_store.save_test_result(result)
            new_badges = manager.check_and_unlock_badges(result)
        
        earned = manager.get_earned_badges()
        earned_ids = {eb.badge_id for eb in earned}
        assert "practice_10" in earned_ids

    def test_practice_50_unlock(self, manager: AchievementManager):
        """测试熟能生巧徽章解锁"""
        for i in range(50):
            result = self.create_test_result(wpm=30)
            manager.data_store.save_test_result(result)
            manager.check_and_unlock_badges(result)
        
        earned = manager.get_earned_badges()
        earned_ids = {eb.badge_id for eb in earned}
        assert "practice_50" in earned_ids

    def test_practice_100_unlock(self, manager: AchievementManager):
        """测试百炼成钢徽章解锁"""
        for i in range(100):
            result = self.create_test_result(wpm=30)
            manager.data_store.save_test_result(result)
            manager.check_and_unlock_badges(result)
        
        earned = manager.get_earned_badges()
        earned_ids = {eb.badge_id for eb in earned}
        assert "practice_100" in earned_ids


class TestBadgeUniqueness:
    """测试徽章不重复解锁"""

    @pytest.fixture
    def manager(self, temp_db_path: Path) -> AchievementManager:
        """创建 AchievementManager 实例"""
        store = DataStore(str(temp_db_path))
        mgr = AchievementManager(store)
        yield mgr
        store.close()

    def test_badge_not_unlocked_twice(self, temp_db_path: Path):
        """测试同一个徽章不会被解锁两次"""
        store = DataStore(str(temp_db_path))
        manager = AchievementManager(store)
        
        # 第一次测试，解锁徽章
        result1 = TestResult(
            id=str(uuid.uuid4()),
            test_type=TestType.BASIC,
            timestamp=datetime.now(),
            duration=60.0,
            total_characters=100,
            correct_characters=90,
            wpm=35.0,
            cpm=175.0,
            accuracy=0.90,
            key_statistics={},
            keystrokes=[],
        )
        store.save_test_result(result1)
        new_badges1 = manager.check_and_unlock_badges(result1)
        
        # 第二次测试，不应该再解锁相同的徽章
        result2 = TestResult(
            id=str(uuid.uuid4()),
            test_type=TestType.BASIC,
            timestamp=datetime.now(),
            duration=60.0,
            total_characters=100,
            correct_characters=92,
            wpm=38.0,
            cpm=190.0,
            accuracy=0.92,
            key_statistics={},
            keystrokes=[],
        )
        store.save_test_result(result2)
        new_badges2 = manager.check_and_unlock_badges(result2)
        
        # 第二次应该没有新解锁的相同徽章
        first_badge_ids = {b.badge_id for b in new_badges1}
        second_badge_ids = {b.badge_id for b in new_badges2}
        assert first_badge_ids.isdisjoint(second_badge_ids)
        
        # 总获得徽章数应该等于两次新解锁的和
        total_earned = len(manager.get_earned_badges())
        assert total_earned == len(first_badge_ids) + len(second_badge_ids)
        
        store.close()

    def test_earned_badges_persist_after_reconnect(self, temp_db_path: Path):
        """测试重新连接后已获得徽章仍然存在"""
        store1 = DataStore(str(temp_db_path))
        manager1 = AchievementManager(store1)
        
        # 解锁一些徽章
        result = TestResult(
            id=str(uuid.uuid4()),
            test_type=TestType.BASIC,
            timestamp=datetime.now(),
            duration=60.0,
            total_characters=100,
            correct_characters=90,
            wpm=35.0,
            cpm=175.0,
            accuracy=0.90,
            key_statistics={},
            keystrokes=[],
        )
        store1.save_test_result(result)
        manager1.check_and_unlock_badges(result)
        earned_count_before = len(manager1.get_earned_badges())
        store1.close()
        
        # 重新连接
        store2 = DataStore(str(temp_db_path))
        manager2 = AchievementManager(store2)
        earned_count_after = len(manager2.get_earned_badges())
        
        assert earned_count_after == earned_count_before
        store2.close()


class TestManagerWithoutDataStore:
    """测试没有数据存储时的管理器行为"""

    def test_get_earned_badges_returns_empty(self):
        """测试没有数据存储时返回空列表"""
        manager = AchievementManager(None)
        assert manager.get_earned_badges() == []

    def test_check_and_unlock_returns_empty(self):
        """测试没有数据存储时不解锁任何徽章"""
        manager = AchievementManager(None)
        result = TestResult(
            id=str(uuid.uuid4()),
            test_type=TestType.BASIC,
            timestamp=datetime.now(),
            duration=60.0,
            total_characters=100,
            correct_characters=90,
            wpm=35.0,
            cpm=175.0,
            accuracy=0.90,
            key_statistics={},
            keystrokes=[],
        )
        new_badges = manager.check_and_unlock_badges(result)
        assert new_badges == []

    def test_get_unlocked_count_returns_zero(self):
        """测试没有数据存储时解锁数量为 0"""
        manager = AchievementManager(None)
        assert manager.get_unlocked_count() == 0
