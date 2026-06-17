"""
成就徽章单元测试

测试成就徽章管理、解锁判定和数据存储功能。

Requirements: 1.1, 1.2, 8.1, 8.2, 8.3
"""

import sqlite3
import uuid
from datetime import datetime
from pathlib import Path

import pytest

from keyboard_trainer.achievement_manager import AchievementManager, BADGE_DEFINITIONS
from keyboard_trainer.data_store import DataStore
from keyboard_trainer.models import (
    Badge,
    BadgeCategory,
    BadgeUnlock,
    KeyStatistics,
    TestResult,
    TestType,
)


class TestBadgeModels:
    """测试徽章数据模型"""

    def test_badge_creation(self):
        """测试徽章创建"""
        badge = Badge(
            badge_id="test_badge",
            name="测试徽章",
            description="测试描述",
            category=BadgeCategory.SPEED,
            icon="🏆",
        )
        assert badge.badge_id == "test_badge"
        assert badge.name == "测试徽章"
        assert badge.category == BadgeCategory.SPEED
        assert badge.icon == "🏆"

    def test_badge_unlock_creation(self):
        """测试徽章解锁记录创建"""
        unlock = BadgeUnlock(
            badge_id="test_badge",
            unlocked_at=datetime(2024, 1, 1, 12, 0, 0),
            test_result_id="test-123",
        )
        assert unlock.badge_id == "test_badge"
        assert unlock.test_result_id == "test-123"

    def test_badge_unlock_no_test_result(self):
        """测试没有关联测试结果的徽章解锁记录"""
        unlock = BadgeUnlock(
            badge_id="training_badge",
            unlocked_at=datetime.now(),
        )
        assert unlock.test_result_id is None


class TestBadgeDefinitions:
    """测试徽章定义"""

    def test_badge_definitions_exist(self):
        """测试徽章定义存在"""
        assert len(BADGE_DEFINITIONS) > 0

    def test_all_badges_have_required_fields(self):
        """测试所有徽章都有必要字段"""
        for badge_id, badge in BADGE_DEFINITIONS.items():
            assert badge.badge_id == badge_id
            assert badge.name
            assert badge.description
            assert isinstance(badge.category, BadgeCategory)
            assert badge.icon

    def test_specific_badges_exist(self):
        """测试特定徽章存在"""
        expected_badges = [
            "first_test",
            "speed_20_wpm",
            "speed_40_wpm",
            "speed_60_wpm",
            "accuracy_90",
            "accuracy_95",
            "training_1",
            "training_5",
            "tests_10",
            "perfect_basic",
        ]
        for badge_id in expected_badges:
            assert badge_id in BADGE_DEFINITIONS, f"缺少徽章: {badge_id}"


class TestDataStoreBadges:
    """测试 DataStore 徽章相关功能"""

    def test_badge_unlocks_table_created(self, temp_db_path: Path):
        """测试徽章解锁表被创建"""
        store = DataStore(str(temp_db_path))

        conn = sqlite3.connect(str(temp_db_path))
        cursor = conn.cursor()
        cursor.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='badge_unlocks'"
        )
        result = cursor.fetchone()
        conn.close()

        assert result is not None
        store.close()

    def test_training_sessions_table_created(self, temp_db_path: Path):
        """测试训练会话表被创建"""
        store = DataStore(str(temp_db_path))

        conn = sqlite3.connect(str(temp_db_path))
        cursor = conn.cursor()
        cursor.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='training_sessions'"
        )
        result = cursor.fetchone()
        conn.close()

        assert result is not None
        store.close()

    def test_save_badge_unlock_success(self, temp_db_path: Path):
        """测试保存徽章解锁成功"""
        store = DataStore(str(temp_db_path))
        result = store.save_badge_unlock("first_test", "test-1")
        assert result is True
        store.close()

    def test_save_duplicate_badge_returns_false(self, temp_db_path: Path):
        """测试保存重复徽章返回 False"""
        store = DataStore(str(temp_db_path))
        store.save_badge_unlock("first_test", "test-1")
        result = store.save_badge_unlock("first_test", "test-2")
        assert result is False
        store.close()

    def test_get_unlocked_badges_empty(self, temp_db_path: Path):
        """测试获取空的已解锁徽章列表"""
        store = DataStore(str(temp_db_path))
        badges = store.get_unlocked_badges()
        assert badges == []
        store.close()

    def test_get_unlocked_badges_returns_records(self, temp_db_path: Path):
        """测试获取已解锁徽章记录"""
        store = DataStore(str(temp_db_path))
        store.save_badge_unlock("first_test", "test-1")
        store.save_badge_unlock("speed_20_wpm", "test-2")

        badges = store.get_unlocked_badges()
        assert len(badges) == 2
        assert all(isinstance(b, BadgeUnlock) for b in badges)
        store.close()

    def test_is_badge_unlocked_false(self, temp_db_path: Path):
        """测试检查未解锁徽章"""
        store = DataStore(str(temp_db_path))
        assert store.is_badge_unlocked("first_test") is False
        store.close()

    def test_is_badge_unlocked_true(self, temp_db_path: Path):
        """测试检查已解锁徽章"""
        store = DataStore(str(temp_db_path))
        store.save_badge_unlock("first_test")
        assert store.is_badge_unlocked("first_test") is True
        store.close()

    def test_get_test_count_zero(self, temp_db_path: Path):
        """测试获取测试数量为0"""
        store = DataStore(str(temp_db_path))
        assert store.get_test_count() == 0
        store.close()

    def test_get_test_count_with_results(self, temp_db_path: Path):
        """测试获取测试数量"""
        store = DataStore(str(temp_db_path))

        for i in range(3):
            result = TestResult(
                id=f"test-{i}",
                test_type=TestType.BASIC,
                timestamp=datetime.now(),
                duration=60.0,
                total_characters=100,
                correct_characters=90,
                wpm=36.0,
                cpm=180.0,
                accuracy=0.9,
                key_statistics={},
                keystrokes=[],
            )
            store.save_test_result(result)

        assert store.get_test_count() == 3
        store.close()

    def test_save_training_session_success(self, temp_db_path: Path):
        """测试保存训练会话成功"""
        store = DataStore(str(temp_db_path))
        result = store.save_training_session(
            session_id="session-1",
            start_time=datetime(2024, 1, 1, 10, 0, 0),
            end_time=datetime(2024, 1, 1, 10, 5, 0),
            target_weak_keys=["q", "z"],
            total_characters=100,
            correct_characters=85,
            accuracy=0.85,
        )
        assert result is True
        store.close()

    def test_get_training_count_zero(self, temp_db_path: Path):
        """测试获取训练数量为0"""
        store = DataStore(str(temp_db_path))
        assert store.get_training_count() == 0
        store.close()

    def test_get_training_count_with_sessions(self, temp_db_path: Path):
        """测试获取训练数量"""
        store = DataStore(str(temp_db_path))

        for i in range(5):
            store.save_training_session(
                session_id=f"session-{i}",
                start_time=datetime.now(),
                end_time=datetime.now(),
                target_weak_keys=["q"],
                total_characters=100,
                correct_characters=90,
                accuracy=0.9,
            )

        assert store.get_training_count() == 5
        store.close()


class TestAchievementManager:
    """测试成就管理器"""

    def test_initialization(self, temp_db_path: Path):
        """测试成就管理器初始化"""
        store = DataStore(str(temp_db_path))
        manager = AchievementManager(store)
        assert manager.data_store is not None
        store.close()

    def test_get_all_badges(self, temp_db_path: Path):
        """测试获取所有徽章"""
        store = DataStore(str(temp_db_path))
        manager = AchievementManager(store)
        badges = manager.get_all_badges()
        assert len(badges) == len(BADGE_DEFINITIONS)
        assert all(isinstance(b, Badge) for b in badges)
        store.close()

    def test_get_badge_existing(self, temp_db_path: Path):
        """测试获取存在的徽章"""
        store = DataStore(str(temp_db_path))
        manager = AchievementManager(store)
        badge = manager.get_badge("first_test")
        assert badge is not None
        assert badge.badge_id == "first_test"
        store.close()

    def test_get_badge_nonexistent(self, temp_db_path: Path):
        """测试获取不存在的徽章"""
        store = DataStore(str(temp_db_path))
        manager = AchievementManager(store)
        badge = manager.get_badge("nonexistent_badge")
        assert badge is None
        store.close()

    def test_get_unlocked_badge_ids_empty(self, temp_db_path: Path):
        """测试获取空的已解锁徽章ID集合"""
        store = DataStore(str(temp_db_path))
        manager = AchievementManager(store)
        ids = manager.get_unlocked_badge_ids()
        assert ids == set()
        store.close()


class TestAchievementChecks:
    """测试成就解锁判定"""

    def _create_test_result(
        self,
        wpm: float = 30,
        accuracy: float = 0.9,
        test_type: TestType = TestType.BASIC,
    ) -> TestResult:
        """创建测试结果辅助方法"""
        return TestResult(
            id=str(uuid.uuid4()),
            test_type=test_type,
            timestamp=datetime.now(),
            duration=60.0,
            total_characters=200,
            correct_characters=int(200 * accuracy),
            wpm=wpm,
            cpm=wpm * 5,
            accuracy=accuracy,
            key_statistics={
                "a": KeyStatistics(
                    key="a",
                    total_attempts=10,
                    correct_attempts=9,
                    accuracy=0.9,
                    average_response_time=200.0,
                ),
            },
            keystrokes=[],
        )

    def test_first_test_unlocked(self, temp_db_path: Path):
        """测试首次测试徽章解锁"""
        store = DataStore(str(temp_db_path))
        manager = AchievementManager(store)

        # 先保存一个测试结果，使测试数量 >= 1
        result = self._create_test_result()
        store.save_test_result(result)

        # 再次检查成就
        new_badges = manager.check_test_achievements(result)
        badge_ids = {b.badge_id for b in new_badges}

        assert "first_test" in badge_ids
        store.close()

    def test_speed_20_wpm_unlocked(self, temp_db_path: Path):
        """测试 20 WPM 徽章解锁"""
        store = DataStore(str(temp_db_path))
        manager = AchievementManager(store)

        result = self._create_test_result(wpm=25)
        store.save_test_result(result)
        new_badges = manager.check_test_achievements(result)
        badge_ids = {b.badge_id for b in new_badges}

        assert "speed_20_wpm" in badge_ids
        store.close()

    def test_speed_40_wpm_unlocked(self, temp_db_path: Path):
        """测试 40 WPM 徽章解锁"""
        store = DataStore(str(temp_db_path))
        manager = AchievementManager(store)

        result = self._create_test_result(wpm=45)
        store.save_test_result(result)
        new_badges = manager.check_test_achievements(result)
        badge_ids = {b.badge_id for b in new_badges}

        assert "speed_40_wpm" in badge_ids
        store.close()

    def test_speed_badge_not_unlocked_below_threshold(self, temp_db_path: Path):
        """测试速度不够时不解锁徽章"""
        store = DataStore(str(temp_db_path))
        manager = AchievementManager(store)

        result = self._create_test_result(wpm=15)
        store.save_test_result(result)
        new_badges = manager.check_test_achievements(result)
        badge_ids = {b.badge_id for b in new_badges}

        assert "speed_20_wpm" not in badge_ids
        store.close()

    def test_accuracy_90_unlocked(self, temp_db_path: Path):
        """测试 90% 准确率徽章解锁"""
        store = DataStore(str(temp_db_path))
        manager = AchievementManager(store)

        result = self._create_test_result(accuracy=0.92)
        store.save_test_result(result)
        new_badges = manager.check_test_achievements(result)
        badge_ids = {b.badge_id for b in new_badges}

        assert "accuracy_90" in badge_ids
        store.close()

    def test_accuracy_95_unlocked(self, temp_db_path: Path):
        """测试 95% 准确率徽章解锁"""
        store = DataStore(str(temp_db_path))
        manager = AchievementManager(store)

        result = self._create_test_result(accuracy=0.97)
        store.save_test_result(result)
        new_badges = manager.check_test_achievements(result)
        badge_ids = {b.badge_id for b in new_badges}

        assert "accuracy_95" in badge_ids
        store.close()

    def test_perfect_basic_unlocked(self, temp_db_path: Path):
        """测试基础测试完美徽章解锁"""
        store = DataStore(str(temp_db_path))
        manager = AchievementManager(store)

        result = self._create_test_result(
            accuracy=1.0, test_type=TestType.BASIC
        )
        store.save_test_result(result)
        new_badges = manager.check_test_achievements(result)
        badge_ids = {b.badge_id for b in new_badges}

        assert "perfect_basic" in badge_ids
        store.close()

    def test_perfect_basic_not_unlocked_for_advanced(self, temp_db_path: Path):
        """测试进阶测试不触发基础完美徽章"""
        store = DataStore(str(temp_db_path))
        manager = AchievementManager(store)

        result = self._create_test_result(
            accuracy=1.0, test_type=TestType.ADVANCED
        )
        store.save_test_result(result)
        new_badges = manager.check_test_achievements(result)
        badge_ids = {b.badge_id for b in new_badges}

        assert "perfect_basic" not in badge_ids
        store.close()

    def test_multiple_badges_unlocked_at_once(self, temp_db_path: Path):
        """测试一次解锁多个徽章"""
        store = DataStore(str(temp_db_path))
        manager = AchievementManager(store)

        result = self._create_test_result(wpm=65, accuracy=0.98)
        store.save_test_result(result)
        new_badges = manager.check_test_achievements(result)
        badge_ids = {b.badge_id for b in new_badges}

        # 应该同时获得首次测试、速度和准确率相关徽章
        assert "first_test" in badge_ids
        assert "speed_20_wpm" in badge_ids
        assert "speed_40_wpm" in badge_ids
        assert "speed_60_wpm" in badge_ids
        assert "accuracy_90" in badge_ids
        assert "accuracy_95" in badge_ids
        store.close()

    def test_badge_not_unlocked_twice(self, temp_db_path: Path):
        """测试徽章不会重复解锁"""
        store = DataStore(str(temp_db_path))
        manager = AchievementManager(store)

        result1 = self._create_test_result(wpm=30)
        store.save_test_result(result1)
        badges1 = manager.check_test_achievements(result1)

        result2 = self._create_test_result(wpm=35)
        store.save_test_result(result2)
        badges2 = manager.check_test_achievements(result2)

        badge_ids_1 = {b.badge_id for b in badges1}
        badge_ids_2 = {b.badge_id for b in badges2}

        # 第二次不应该再获得第一次已经获得的徽章
        assert "speed_20_wpm" in badge_ids_1
        assert "speed_20_wpm" not in badge_ids_2
        store.close()

    def test_training_1_unlocked(self, temp_db_path: Path):
        """测试首次训练徽章解锁"""
        store = DataStore(str(temp_db_path))
        manager = AchievementManager(store)

        # 保存 1 次训练会话
        store.save_training_session(
            session_id="session-1",
            start_time=datetime.now(),
            end_time=datetime.now(),
            target_weak_keys=["q"],
            total_characters=100,
            correct_characters=90,
            accuracy=0.9,
        )

        new_badges = manager.check_training_achievements()
        badge_ids = {b.badge_id for b in new_badges}

        assert "training_1" in badge_ids
        store.close()

    def test_training_5_unlocked(self, temp_db_path: Path):
        """测试5次训练徽章解锁"""
        store = DataStore(str(temp_db_path))
        manager = AchievementManager(store)

        # 保存 5 次训练会话
        for i in range(5):
            store.save_training_session(
                session_id=f"session-{i}",
                start_time=datetime.now(),
                end_time=datetime.now(),
                target_weak_keys=["q"],
                total_characters=100,
                correct_characters=90,
                accuracy=0.9,
            )

        new_badges = manager.check_training_achievements()
        badge_ids = {b.badge_id for b in new_badges}

        assert "training_5" in badge_ids
        store.close()

    def test_training_badge_not_unlocked_below_threshold(self, temp_db_path: Path):
        """测试训练次数不够时不解锁高等级徽章"""
        store = DataStore(str(temp_db_path))
        manager = AchievementManager(store)

        # 保存 3 次训练会话
        for i in range(3):
            store.save_training_session(
                session_id=f"session-{i}",
                start_time=datetime.now(),
                end_time=datetime.now(),
                target_weak_keys=["q"],
                total_characters=100,
                correct_characters=90,
                accuracy=0.9,
            )

        new_badges = manager.check_training_achievements()
        badge_ids = {b.badge_id for b in new_badges}

        # 3 次训练，应该解锁 training_1，training_5 和 training_10 不应该被解锁
        assert "training_1" in badge_ids
        assert "training_5" not in badge_ids
        assert "training_10" not in badge_ids
        store.close()


class TestBadgeProgress:
    """测试徽章进度功能"""

    def test_get_badge_progress_empty(self, temp_db_path: Path):
        """测试获取空进度"""
        store = DataStore(str(temp_db_path))
        manager = AchievementManager(store)
        progress = manager.get_badge_progress()

        assert "first_test" in progress
        assert progress["first_test"]["current"] == 0
        assert progress["first_test"]["target"] == 1
        assert progress["first_test"]["unlocked"] is False
        store.close()

    def test_get_badge_progress_with_data(self, temp_db_path: Path):
        """测试获取有数据的进度"""
        store = DataStore(str(temp_db_path))
        manager = AchievementManager(store)

        # 保存一个测试结果
        result = TestResult(
            id="test-1",
            test_type=TestType.BASIC,
            timestamp=datetime.now(),
            duration=60.0,
            total_characters=100,
            correct_characters=95,
            wpm=38.0,
            cpm=190.0,
            accuracy=0.95,
            key_statistics={},
            keystrokes=[],
        )
        store.save_test_result(result)

        progress = manager.get_badge_progress()

        assert progress["first_test"]["current"] >= 1
        assert progress["speed_20_wpm"]["current"] >= 20
        assert progress["accuracy_90"]["current"] >= 90
        store.close()

    def test_data_integrity_includes_new_tables(self, temp_db_path: Path):
        """测试数据完整性验证包含新表"""
        store = DataStore(str(temp_db_path))
        assert store.validate_data_integrity() is True
        store.close()
