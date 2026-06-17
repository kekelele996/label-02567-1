"""
徽章管理器单元测试

测试徽章定义、解锁检测和进度计算等功能。
"""

import tempfile
import os
from datetime import datetime
import unittest

from keyboard_trainer.badge_manager import BadgeManager
from keyboard_trainer.data_store import DataStore
from keyboard_trainer.models import BadgeCategory, TestType, TestResult


def _make_test_result(test_id: str, wpm: float = 30.0, 
                       accuracy: float = 0.9) -> TestResult:
    """创建一个测试结果辅助函数"""
    total = 100
    correct = int(total * accuracy)
    return TestResult(
        id=test_id,
        test_type=TestType.BASIC,
        timestamp=datetime.now(),
        duration=60.0,
        total_characters=total,
        correct_characters=correct,
        wpm=wpm,
        cpm=wpm * 5,
        accuracy=accuracy,
        key_statistics={},
        keystrokes=[]
    )


class TestBadgeManager(unittest.TestCase):
    """徽章管理器测试类"""

    def setUp(self):
        """每个测试前创建临时数据库"""
        self.tmp_dir = tempfile.mkdtemp()
        self.db_path = os.path.join(self.tmp_dir, 'test.db')
        self.store = DataStore(self.db_path)
        self.manager = BadgeManager(self.store)

    def tearDown(self):
        """每个测试后关闭数据库"""
        self.store.close()

    def test_badge_definitions_count(self):
        """测试徽章定义总数"""
        all_badges = self.manager.get_all_badges()
        self.assertEqual(len(all_badges), 18)

    def test_badge_categories(self):
        """测试徽章类别数量"""
        speed = self.manager.get_badges_by_category(BadgeCategory.SPEED)
        accuracy = self.manager.get_badges_by_category(BadgeCategory.ACCURACY)
        practice = self.manager.get_badges_by_category(BadgeCategory.PRACTICE)
        training = self.manager.get_badges_by_category(BadgeCategory.TRAINING)

        self.assertEqual(len(speed), 5)
        self.assertEqual(len(accuracy), 5)
        self.assertEqual(len(practice), 5)
        self.assertEqual(len(training), 3)

    def test_badge_sorted_by_threshold(self):
        """测试徽章按阈值从小到大排序"""
        speed = self.manager.get_badges_by_category(BadgeCategory.SPEED)
        thresholds = [b.threshold_value for b in speed]
        self.assertEqual(thresholds, sorted(thresholds))

    def test_get_badge_by_id(self):
        """测试根据 ID 获取徽章"""
        badge = self.manager.get_badge_by_id("speed_60")
        self.assertIsNotNone(badge)
        self.assertEqual(badge.name, "轻车熟路")
        self.assertEqual(badge.threshold_value, 60.0)

        badge = self.manager.get_badge_by_id("nonexistent")
        self.assertIsNone(badge)

    def test_initial_no_badges_earned(self):
        """测试初始状态没有已获得的徽章"""
        earned = self.manager.get_earned_badges()
        self.assertEqual(len(earned), 0)

    def test_first_test_unlocks_practice_1(self):
        """测试第 1 次测试后解锁 '初次尝试' 徽章"""
        result = _make_test_result("test-1", wpm=15.0, accuracy=0.7)
        self.store.save_test_result(result)

        new_badges = self.manager.check_test_badges(result)

        self.assertIn("practice_1", [b.id for b in new_badges])
        self.assertTrue(self.store.has_badge("practice_1"))

    def test_ninth_test_does_not_unlock_practice_10(self):
        """测试第 9 次测试后不应解锁 '坚持不懈' 徽章"""
        for i in range(9):
            result = _make_test_result(f"test-{i}", wpm=15.0, accuracy=0.7)
            self.store.save_test_result(result)
            self.manager.check_test_badges(result)

        self.assertFalse(self.store.has_badge("practice_10"))

    def test_tenth_test_unlocks_practice_10(self):
        """测试第 10 次测试后解锁 '坚持不懈' 徽章"""
        for i in range(9):
            result = _make_test_result(f"test-{i}", wpm=15.0, accuracy=0.7)
            self.store.save_test_result(result)
            self.manager.check_test_badges(result)

        result_10 = _make_test_result("test-10", wpm=15.0, accuracy=0.7)
        self.store.save_test_result(result_10)
        new_badges = self.manager.check_test_badges(result_10)

        self.assertIn("practice_10", [b.id for b in new_badges])
        self.assertTrue(self.store.has_badge("practice_10"))

    def test_speed_badge_unlocks_in_order(self):
        """测试速度徽章按顺序解锁"""
        result = _make_test_result("test-speed", wpm=65.0, accuracy=0.8)
        self.store.save_test_result(result)
        new_badges = self.manager.check_test_badges(result)

        new_ids = [b.id for b in new_badges]
        self.assertIn("speed_20", new_ids)
        self.assertIn("speed_40", new_ids)
        self.assertIn("speed_60", new_ids)
        self.assertNotIn("speed_80", new_ids)

    def test_accuracy_badge_unlocks_in_order(self):
        """测试准确率徽章按顺序解锁"""
        result = _make_test_result("test-acc", wpm=15.0, accuracy=0.96)
        self.store.save_test_result(result)
        new_badges = self.manager.check_test_badges(result)

        new_ids = [b.id for b in new_badges]
        self.assertIn("accuracy_80", new_ids)
        self.assertIn("accuracy_90", new_ids)
        self.assertIn("accuracy_95", new_ids)
        self.assertNotIn("accuracy_98", new_ids)

    def test_first_training_unlocks_training_1(self):
        """测试第 1 次训练后解锁 '训练新星' 徽章"""
        self.store.save_training_session("train-1", 300.0, 500, 450, 0.9, ["a"])
        new_badges = self.manager.check_training_badges()

        self.assertIn("training_1", [b.id for b in new_badges])
        self.assertTrue(self.store.has_badge("training_1"))

    def test_ninth_training_does_not_unlock_training_10(self):
        """测试第 9 次训练后不应解锁 '持之以恒' 徽章"""
        for i in range(9):
            self.store.save_training_session(
                f"train-{i}", 300.0, 500, 450, 0.9, ["a"]
            )
            self.manager.check_training_badges()

        self.assertFalse(self.store.has_badge("training_10"))

    def test_tenth_training_unlocks_training_10(self):
        """测试第 10 次训练后解锁 '持之以恒' 徽章"""
        for i in range(9):
            self.store.save_training_session(
                f"train-{i}", 300.0, 500, 450, 0.9, ["a"]
            )
            self.manager.check_training_badges()

        self.store.save_training_session(
            "train-10", 300.0, 500, 450, 0.9, ["a"]
        )
        new_badges = self.manager.check_training_badges()

        self.assertIn("training_10", [b.id for b in new_badges])
        self.assertTrue(self.store.has_badge("training_10"))

    def test_badge_earn_is_idempotent(self):
        """测试徽章解锁是幂等的：多次检查不会重复解锁"""
        result = _make_test_result("test-1", wpm=30.0, accuracy=0.9)
        self.store.save_test_result(result)

        new_badges_1 = self.manager.check_test_badges(result)
        new_badges_2 = self.manager.check_test_badges(result)

        self.assertGreater(len(new_badges_1), 0)
        self.assertEqual(len(new_badges_2), 0)

    def test_progress_calculation(self):
        """测试进度计算"""
        result = _make_test_result("test-1", wpm=30.0, accuracy=0.85)
        self.store.save_test_result(result)
        self.manager.check_test_badges(result)

        progress = self.manager.get_progress(BadgeCategory.SPEED)

        self.assertEqual(progress["speed_20"], 1.0)
        self.assertLess(progress["speed_40"], 1.0)
        self.assertGreater(progress["speed_40"], 0.0)

    def test_earned_badges_count_correct(self):
        """测试已获得徽章数量正确"""
        result = _make_test_result("test-1", wpm=50.0, accuracy=0.92)
        self.store.save_test_result(result)
        self.manager.check_test_badges(result)

        earned = self.manager.get_earned_badges()
        earned_ids = {b.id for b in earned}

        self.assertIn("speed_20", earned_ids)
        self.assertIn("speed_40", earned_ids)
        self.assertIn("accuracy_80", earned_ids)
        self.assertIn("accuracy_90", earned_ids)
        self.assertIn("practice_1", earned_ids)
        self.assertEqual(len(earned_ids), 5)

    def test_earned_badge_details_includes_timestamp(self):
        """测试已获得徽章详情包含获得时间"""
        result = _make_test_result("test-1", wpm=30.0, accuracy=0.9)
        self.store.save_test_result(result)
        self.manager.check_test_badges(result)

        details = self.manager.get_earned_badge_details()
        self.assertGreater(len(details), 0)

        for badge, earned in details:
            self.assertIsNotNone(badge)
            self.assertIsNotNone(earned.earned_at)
            self.assertIsInstance(earned.earned_at, datetime)

    def test_no_data_store_returns_empty(self):
        """测试没有数据存储时返回空列表"""
        manager_no_store = BadgeManager(None)
        self.assertEqual(manager_no_store.get_earned_badges(), [])
        self.assertEqual(manager_no_store.check_test_badges(None), [])
        self.assertEqual(manager_no_store.check_training_badges(), [])


if __name__ == '__main__':
    unittest.main()
