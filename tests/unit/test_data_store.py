"""
DataStore 单元测试

测试数据存储类的基本功能，包括数据库初始化、保存和检索测试结果。

Requirements: 8.1, 8.2, 8.3, 8.4, 8.5
"""

import os
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Dict
import uuid

import pytest

from keyboard_trainer.data_store import DataStore
from keyboard_trainer.models import (
    KeyStatistics,
    KeystrokeRecord,
    KeystrokeStatus,
    TestResult,
    TestType,
    WeakKey,
)


class TestDataStoreInitialization:
    """测试 DataStore 初始化功能"""
    
    def test_creates_database_file(self, temp_db_path: Path):
        """测试数据库文件创建"""
        store = DataStore(str(temp_db_path))
        assert temp_db_path.exists()
        store.close()
    
    def test_creates_all_required_tables(self, temp_db_path: Path):
        """测试所有必要的表都被创建"""
        store = DataStore(str(temp_db_path))
        
        conn = sqlite3.connect(str(temp_db_path))
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = {row[0] for row in cursor.fetchall()}
        conn.close()
        
        required_tables = {"test_results", "key_statistics", "keystroke_records", "weak_keys"}
        assert required_tables.issubset(tables)
        store.close()
    
    def test_creates_directory_if_not_exists(self, temp_dir: Path):
        """测试自动创建目录"""
        nested_path = temp_dir / "nested" / "dir" / "test.db"
        store = DataStore(str(nested_path))
        assert nested_path.exists()
        store.close()
    
    def test_can_reopen_existing_database(self, temp_db_path: Path):
        """测试可以重新打开已存在的数据库"""
        store1 = DataStore(str(temp_db_path))
        store1.close()
        
        store2 = DataStore(str(temp_db_path))
        assert store2.validate_data_integrity()
        store2.close()


class TestSaveTestResult:
    """测试保存测试结果功能"""
    
    @pytest.fixture
    def sample_test_result(self) -> TestResult:
        """创建示例测试结果"""
        return TestResult(
            id=str(uuid.uuid4()),
            test_type=TestType.BASIC,
            timestamp=datetime.now(),
            duration=60.0,
            total_characters=100,
            correct_characters=95,
            wpm=38.0,
            cpm=190.0,
            accuracy=0.95,
            key_statistics={
                "a": KeyStatistics(
                    key="a",
                    total_attempts=10,
                    correct_attempts=9,
                    accuracy=0.9,
                    average_response_time=200.0,
                ),
                "b": KeyStatistics(
                    key="b",
                    total_attempts=5,
                    correct_attempts=5,
                    accuracy=1.0,
                    average_response_time=150.0,
                ),
            },
            keystrokes=[
                KeystrokeRecord(
                    expected_char="a",
                    actual_char="a",
                    timestamp=1000.0,
                    response_time=200.0,
                    status=KeystrokeStatus.CORRECT,
                ),
                KeystrokeRecord(
                    expected_char="b",
                    actual_char="c",
                    timestamp=1200.0,
                    response_time=200.0,
                    status=KeystrokeStatus.INCORRECT,
                ),
            ],
        )
    
    def test_save_returns_true_on_success(self, temp_db_path: Path, sample_test_result: TestResult):
        """测试保存成功返回 True"""
        store = DataStore(str(temp_db_path))
        result = store.save_test_result(sample_test_result)
        assert result is True
        store.close()
    
    def test_saves_test_result_metadata(self, temp_db_path: Path, sample_test_result: TestResult):
        """测试保存测试结果元数据"""
        store = DataStore(str(temp_db_path))
        store.save_test_result(sample_test_result)
        
        conn = sqlite3.connect(str(temp_db_path))
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM test_results WHERE id = ?", (sample_test_result.id,))
        row = cursor.fetchone()
        conn.close()
        
        assert row is not None
        assert row["test_type"] == TestType.BASIC.value
        assert row["wpm"] == 38.0
        assert row["accuracy"] == 0.95
        store.close()
    
    def test_saves_key_statistics(self, temp_db_path: Path, sample_test_result: TestResult):
        """测试保存按键统计"""
        store = DataStore(str(temp_db_path))
        store.save_test_result(sample_test_result)
        
        conn = sqlite3.connect(str(temp_db_path))
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM key_statistics WHERE test_result_id = ?",
            (sample_test_result.id,)
        )
        rows = cursor.fetchall()
        conn.close()
        
        assert len(rows) == 2
        keys = {row["key_char"] for row in rows}
        assert keys == {"a", "b"}
        store.close()
    
    def test_saves_keystroke_records(self, temp_db_path: Path, sample_test_result: TestResult):
        """测试保存按键记录"""
        store = DataStore(str(temp_db_path))
        store.save_test_result(sample_test_result)
        
        conn = sqlite3.connect(str(temp_db_path))
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM keystroke_records WHERE test_result_id = ?",
            (sample_test_result.id,)
        )
        rows = cursor.fetchall()
        conn.close()
        
        assert len(rows) == 2
        store.close()
    
    def test_updates_weak_keys(self, temp_db_path: Path):
        """测试更新薄弱按键"""
        # 创建包含薄弱按键的测试结果
        result = TestResult(
            id=str(uuid.uuid4()),
            test_type=TestType.BASIC,
            timestamp=datetime.now(),
            duration=60.0,
            total_characters=100,
            correct_characters=80,
            wpm=32.0,
            cpm=160.0,
            accuracy=0.80,
            key_statistics={
                "q": KeyStatistics(
                    key="q",
                    total_attempts=10,
                    correct_attempts=7,
                    accuracy=0.7,  # 低于 90% 阈值
                    average_response_time=200.0,
                ),
                "w": KeyStatistics(
                    key="w",
                    total_attempts=10,
                    correct_attempts=10,
                    accuracy=1.0,
                    average_response_time=600.0,  # 高于 500ms 阈值
                ),
                "e": KeyStatistics(
                    key="e",
                    total_attempts=10,
                    correct_attempts=10,
                    accuracy=1.0,
                    average_response_time=200.0,  # 正常
                ),
            },
            keystrokes=[],
        )
        
        store = DataStore(str(temp_db_path))
        store.save_test_result(result)
        
        weak_keys = store.get_weak_keys()
        weak_key_chars = {wk.key for wk in weak_keys}
        
        assert "q" in weak_key_chars  # 准确率低
        assert "w" in weak_key_chars  # 响应时间高
        assert "e" not in weak_key_chars  # 正常
        store.close()


class TestGetLatestBasicTest:
    """测试获取最近基础测试功能"""
    
    def test_returns_none_when_no_tests(self, temp_db_path: Path):
        """测试没有测试记录时返回 None"""
        store = DataStore(str(temp_db_path))
        result = store.get_latest_basic_test()
        assert result is None
        store.close()
    
    def test_returns_latest_basic_test(self, temp_db_path: Path):
        """测试返回最近的基础测试"""
        store = DataStore(str(temp_db_path))
        
        # 保存两个基础测试
        result1 = TestResult(
            id="test-1",
            test_type=TestType.BASIC,
            timestamp=datetime(2024, 1, 1, 10, 0, 0),
            duration=60.0,
            total_characters=100,
            correct_characters=90,
            wpm=36.0,
            cpm=180.0,
            accuracy=0.90,
            key_statistics={},
            keystrokes=[],
        )
        result2 = TestResult(
            id="test-2",
            test_type=TestType.BASIC,
            timestamp=datetime(2024, 1, 2, 10, 0, 0),  # 更晚
            duration=60.0,
            total_characters=100,
            correct_characters=95,
            wpm=38.0,
            cpm=190.0,
            accuracy=0.95,
            key_statistics={},
            keystrokes=[],
        )
        
        store.save_test_result(result1)
        store.save_test_result(result2)
        
        latest = store.get_latest_basic_test()
        assert latest is not None
        assert latest.id == "test-2"
        store.close()
    
    def test_ignores_non_basic_tests(self, temp_db_path: Path):
        """测试忽略非基础测试"""
        store = DataStore(str(temp_db_path))
        
        # 保存一个基础测试和一个进阶测试
        basic_result = TestResult(
            id="basic-test",
            test_type=TestType.BASIC,
            timestamp=datetime(2024, 1, 1, 10, 0, 0),
            duration=60.0,
            total_characters=100,
            correct_characters=90,
            wpm=36.0,
            cpm=180.0,
            accuracy=0.90,
            key_statistics={},
            keystrokes=[],
        )
        advanced_result = TestResult(
            id="advanced-test",
            test_type=TestType.ADVANCED,
            timestamp=datetime(2024, 1, 2, 10, 0, 0),  # 更晚但是进阶测试
            duration=60.0,
            total_characters=100,
            correct_characters=95,
            wpm=38.0,
            cpm=190.0,
            accuracy=0.95,
            key_statistics={},
            keystrokes=[],
        )
        
        store.save_test_result(basic_result)
        store.save_test_result(advanced_result)
        
        latest = store.get_latest_basic_test()
        assert latest is not None
        assert latest.id == "basic-test"
        store.close()


class TestGetTestHistory:
    """测试获取测试历史功能"""
    
    def test_returns_empty_list_when_no_tests(self, temp_db_path: Path):
        """测试没有测试记录时返回空列表"""
        store = DataStore(str(temp_db_path))
        history = store.get_test_history()
        assert history == []
        store.close()
    
    def test_returns_tests_in_reverse_chronological_order(self, temp_db_path: Path):
        """测试按时间倒序返回"""
        store = DataStore(str(temp_db_path))
        
        for i in range(5):
            result = TestResult(
                id=f"test-{i}",
                test_type=TestType.BASIC,
                timestamp=datetime(2024, 1, i + 1, 10, 0, 0),
                duration=60.0,
                total_characters=100,
                correct_characters=90,
                wpm=36.0,
                cpm=180.0,
                accuracy=0.90,
                key_statistics={},
                keystrokes=[],
            )
            store.save_test_result(result)
        
        history = store.get_test_history()
        assert len(history) == 5
        assert history[0].id == "test-4"  # 最新的
        assert history[4].id == "test-0"  # 最旧的
        store.close()
    
    def test_respects_limit_parameter(self, temp_db_path: Path):
        """测试限制返回数量"""
        store = DataStore(str(temp_db_path))
        
        for i in range(10):
            result = TestResult(
                id=f"test-{i}",
                test_type=TestType.BASIC,
                timestamp=datetime(2024, 1, i + 1, 10, 0, 0),
                duration=60.0,
                total_characters=100,
                correct_characters=90,
                wpm=36.0,
                cpm=180.0,
                accuracy=0.90,
                key_statistics={},
                keystrokes=[],
            )
            store.save_test_result(result)
        
        history = store.get_test_history(limit=3)
        assert len(history) == 3
        store.close()


class TestGetWeakKeys:
    """测试获取薄弱按键功能"""
    
    def test_returns_empty_list_when_no_weak_keys(self, temp_db_path: Path):
        """测试没有薄弱按键时返回空列表"""
        store = DataStore(str(temp_db_path))
        
        # 保存一个没有薄弱按键的测试结果
        result = TestResult(
            id="test-1",
            test_type=TestType.BASIC,
            timestamp=datetime.now(),
            duration=60.0,
            total_characters=100,
            correct_characters=100,
            wpm=40.0,
            cpm=200.0,
            accuracy=1.0,
            key_statistics={
                "a": KeyStatistics(
                    key="a",
                    total_attempts=10,
                    correct_attempts=10,
                    accuracy=1.0,
                    average_response_time=200.0,
                ),
            },
            keystrokes=[],
        )
        store.save_test_result(result)
        
        weak_keys = store.get_weak_keys()
        assert weak_keys == []
        store.close()
    
    def test_returns_weak_keys_sorted_by_severity(self, temp_db_path: Path):
        """测试按严重程度排序返回薄弱按键"""
        store = DataStore(str(temp_db_path))
        
        result = TestResult(
            id="test-1",
            test_type=TestType.BASIC,
            timestamp=datetime.now(),
            duration=60.0,
            total_characters=100,
            correct_characters=70,
            wpm=28.0,
            cpm=140.0,
            accuracy=0.70,
            key_statistics={
                "q": KeyStatistics(
                    key="q",
                    total_attempts=10,
                    correct_attempts=5,
                    accuracy=0.5,  # 最差
                    average_response_time=200.0,
                ),
                "w": KeyStatistics(
                    key="w",
                    total_attempts=10,
                    correct_attempts=8,
                    accuracy=0.8,  # 中等
                    average_response_time=200.0,
                ),
            },
            keystrokes=[],
        )
        store.save_test_result(result)
        
        weak_keys = store.get_weak_keys()
        assert len(weak_keys) == 2
        assert weak_keys[0].key == "q"  # 最严重的在前
        store.close()


class TestValidateDataIntegrity:
    """测试数据完整性验证功能"""
    
    def test_returns_true_for_valid_database(self, temp_db_path: Path):
        """测试有效数据库返回 True"""
        store = DataStore(str(temp_db_path))
        assert store.validate_data_integrity() is True
        store.close()
    
    def test_returns_false_for_missing_table(self, temp_db_path: Path):
        """测试缺少表时返回 False"""
        store = DataStore(str(temp_db_path))
        
        # 删除一个表
        conn = sqlite3.connect(str(temp_db_path))
        conn.execute("DROP TABLE weak_keys")
        conn.commit()
        conn.close()
        
        # 重新连接并验证
        store2 = DataStore.__new__(DataStore)
        store2.db_path = str(temp_db_path)
        store2._connection = sqlite3.connect(str(temp_db_path))
        store2._connection.row_factory = sqlite3.Row
        
        assert store2.validate_data_integrity() is False
        store2.close()
        store.close()


class TestBackupCorruptedData:
    """测试备份损坏数据功能"""
    
    def test_creates_backup_file(self, temp_db_path: Path):
        """测试创建备份文件"""
        store = DataStore(str(temp_db_path))
        
        # 保存一些数据
        result = TestResult(
            id="test-1",
            test_type=TestType.BASIC,
            timestamp=datetime.now(),
            duration=60.0,
            total_characters=100,
            correct_characters=90,
            wpm=36.0,
            cpm=180.0,
            accuracy=0.90,
            key_statistics={},
            keystrokes=[],
        )
        store.save_test_result(result)
        
        backup_path = store.backup_corrupted_data()
        assert backup_path != ""
        assert os.path.exists(backup_path)
        assert "backup" in backup_path
        store.close()
    
    def test_backup_contains_original_data(self, temp_db_path: Path):
        """测试备份包含原始数据"""
        store = DataStore(str(temp_db_path))
        
        result = TestResult(
            id="test-1",
            test_type=TestType.BASIC,
            timestamp=datetime.now(),
            duration=60.0,
            total_characters=100,
            correct_characters=90,
            wpm=36.0,
            cpm=180.0,
            accuracy=0.90,
            key_statistics={},
            keystrokes=[],
        )
        store.save_test_result(result)
        
        backup_path = store.backup_corrupted_data()
        
        # 验证备份数据库包含原始数据
        conn = sqlite3.connect(backup_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM test_results WHERE id = ?", ("test-1",))
        row = cursor.fetchone()
        conn.close()
        
        assert row is not None
        assert row["id"] == "test-1"
        store.close()
    
    def test_can_backup_raw_data(self, temp_dir: Path):
        """测试可以备份原始数据字节"""
        db_path = temp_dir / "test.db"
        store = DataStore(str(db_path))
        
        corrupted_data = b"corrupted binary data"
        backup_path = store.backup_corrupted_data(corrupted_data)
        
        assert backup_path != ""
        assert os.path.exists(backup_path)
        
        with open(backup_path, "rb") as f:
            assert f.read() == corrupted_data
        store.close()
