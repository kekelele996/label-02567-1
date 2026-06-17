"""
Hypothesis 生成器

提供属性测试所需的数据生成器。
"""

from hypothesis import strategies as st
from hypothesis.strategies import composite
from typing import List


# 可打印字符策略
printable_chars = st.sampled_from(list("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 .,!?"))

# 小写字母策略
lowercase_chars = st.sampled_from(list("abcdefghijklmnopqrstuvwxyz"))

# QWERTY 键盘字符策略
qwerty_chars = st.sampled_from(list("qwertyuiopasdfghjklzxcvbnm"))


@composite
def keystroke_records(draw, min_size: int = 1, max_size: int = 100):
    """
    生成随机按键记录列表
    
    用于测试指标计算和按键分析功能。
    """
    # 延迟导入以避免循环依赖
    from keyboard_trainer.models import KeystrokeRecord, KeystrokeStatus
    
    size = draw(st.integers(min_value=min_size, max_value=max_size))
    records = []
    
    for i in range(size):
        expected = draw(lowercase_chars)
        # 80% 概率输入正确
        actual = draw(st.sampled_from([expected] * 4 + list("abcdefghijklmnopqrstuvwxyz")))
        timestamp = draw(st.floats(min_value=float(i * 100), max_value=float((i + 1) * 100)))
        response_time = draw(st.floats(min_value=50.0, max_value=2000.0))
        status = KeystrokeStatus.CORRECT if expected == actual else KeystrokeStatus.INCORRECT
        
        records.append(KeystrokeRecord(
            expected_char=expected,
            actual_char=actual,
            timestamp=timestamp,
            response_time=response_time,
            status=status
        ))
    
    return records


@composite
def key_statistics(draw):
    """
    生成随机按键统计数据
    
    用于测试薄弱按键识别功能。
    """
    from keyboard_trainer.models import KeyStatistics
    
    key = draw(lowercase_chars)
    total_attempts = draw(st.integers(min_value=1, max_value=100))
    correct_attempts = draw(st.integers(min_value=0, max_value=total_attempts))
    accuracy = correct_attempts / total_attempts if total_attempts > 0 else 0.0
    average_response_time = draw(st.floats(min_value=50.0, max_value=1500.0))
    
    return KeyStatistics(
        key=key,
        total_attempts=total_attempts,
        correct_attempts=correct_attempts,
        accuracy=accuracy,
        average_response_time=average_response_time
    )


@composite
def weak_keys_list(draw, min_size: int = 1, max_size: int = 10):
    """
    生成随机薄弱按键列表
    
    用于测试薄弱按键排序功能。
    """
    from keyboard_trainer.models import WeakKey
    
    size = draw(st.integers(min_value=min_size, max_value=max_size))
    keys = draw(st.lists(
        lowercase_chars,
        min_size=size,
        max_size=size,
        unique=True
    ))
    
    weak_keys = []
    for key in keys:
        accuracy = draw(st.floats(min_value=0.0, max_value=0.89))
        avg_response_time = draw(st.floats(min_value=100.0, max_value=1500.0))
        # 严重程度评分：准确率越低、响应时间越长，评分越高
        severity_score = (1.0 - accuracy) * 0.6 + (avg_response_time / 1500.0) * 0.4
        
        weak_keys.append(WeakKey(
            key=key,
            accuracy=accuracy,
            average_response_time=avg_response_time,
            severity_score=severity_score
        ))
    
    return weak_keys


@composite
def test_results(draw):
    """
    生成随机测试结果
    
    用于测试数据持久化和报告生成功能。
    """
    from keyboard_trainer.models import TestResult, TestType, KeyStatistics
    from datetime import datetime
    import uuid
    
    test_type = draw(st.sampled_from(list(TestType)))
    duration = draw(st.floats(min_value=10.0, max_value=600.0))
    total_characters = draw(st.integers(min_value=10, max_value=1000))
    correct_characters = draw(st.integers(min_value=0, max_value=total_characters))
    
    accuracy = correct_characters / total_characters if total_characters > 0 else 0.0
    wpm = (correct_characters / 5) / (duration / 60) if duration > 0 else 0.0
    cpm = correct_characters / (duration / 60) if duration > 0 else 0.0
    
    # 生成按键统计
    key_stats = {}
    for key in draw(st.lists(lowercase_chars, min_size=1, max_size=26, unique=True)):
        stats = draw(key_statistics())
        key_stats[key] = KeyStatistics(
            key=key,
            total_attempts=stats.total_attempts,
            correct_attempts=stats.correct_attempts,
            accuracy=stats.accuracy,
            average_response_time=stats.average_response_time
        )
    
    return TestResult(
        id=str(uuid.uuid4()),
        test_type=test_type,
        timestamp=datetime.now(),
        duration=duration,
        total_characters=total_characters,
        correct_characters=correct_characters,
        wpm=wpm,
        cpm=cpm,
        accuracy=accuracy,
        key_statistics=key_stats,
        keystrokes=[]
    )


@composite
def file_paths(draw, valid_format: bool = True):
    """
    生成随机文件路径
    
    用于测试文件格式验证功能。
    """
    filename = draw(st.text(
        alphabet=st.sampled_from(list("abcdefghijklmnopqrstuvwxyz0123456789_-")),
        min_size=1,
        max_size=20
    ))
    
    if valid_format:
        extension = ".txt"
    else:
        extension = draw(st.sampled_from([".pdf", ".doc", ".docx", ".rtf", ".md", ".html", ""]))
    
    return f"/path/to/{filename}{extension}"


@composite
def text_content(draw, min_length: int = 0, max_length: int = 100000):
    """
    生成随机文本内容
    
    用于测试内容长度验证功能。
    """
    length = draw(st.integers(min_value=min_length, max_value=max_length))
    return draw(st.text(
        alphabet=st.sampled_from(list("abcdefghijklmnopqrstuvwxyz ")),
        min_size=length,
        max_size=length
    ))
