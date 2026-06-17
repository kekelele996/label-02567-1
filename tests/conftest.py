"""
pytest 配置和 fixtures

提供测试所需的共享 fixtures 和配置。
"""

import os
import sys
import tempfile
from pathlib import Path
from typing import Generator

import pytest

# 确保 keyboard_trainer 包可以被导入
sys.path.insert(0, str(Path(__file__).parent.parent))


@pytest.fixture
def temp_dir() -> Generator[Path, None, None]:
    """创建临时目录用于测试"""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


@pytest.fixture
def temp_db_path(temp_dir: Path) -> Path:
    """创建临时数据库路径"""
    return temp_dir / "test_keyboard_trainer.db"


@pytest.fixture
def temp_log_dir(temp_dir: Path) -> Path:
    """创建临时日志目录"""
    log_dir = temp_dir / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    return log_dir


@pytest.fixture
def sample_text() -> str:
    """提供示例测试文本"""
    return "The quick brown fox jumps over the lazy dog."


@pytest.fixture
def sample_weak_keys() -> list:
    """提供示例薄弱按键列表"""
    return ["q", "z", "x"]
