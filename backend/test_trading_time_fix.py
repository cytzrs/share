#!/usr/bin/env python3
"""测试交易时间修复的效果"""

import logging
import sys
from datetime import datetime, time, date
from unittest.mock import MagicMock

# 设置日志
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


def mock_is_in_trading_hours():
    """模拟is_in_trading_hours函数返回非交易时段"""
    now_dt = datetime.now()
    current_time = now_dt.time()
    current_weekday = now_dt.weekday()

    logger.info(
        f"交易时段检查 - 当前时间: {now_dt.strftime('%Y-%m-%d %H:%M:%S')}, 星期: {current_weekday}"
    )

    # 模拟非交易时段
    if current_weekday >= 5:  # 5=周六, 6=周日
        reason = f"当前是周末 ({now_dt.strftime('%Y-%m-%d %A')})"
        logger.info(f"{reason}，跳过任务执行")
        return False, reason

    # 模拟交易时段检查（当前是12:23，不在交易时段内）
    morning_start = time(9, 20)
    morning_end = time(11, 35)
    afternoon_start = time(13, 0)
    afternoon_end = time(15, 5)

    is_morning_trading = morning_start <= current_time <= morning_end
    is_afternoon_trading = afternoon_start <= current_time <= afternoon_end

    if not (is_morning_trading or is_afternoon_trading):
        reason = f"当前不在交易时段内 ({current_time.strftime('%H:%M:%S')})"
        logger.info(f"{reason}，跳过任务执行")
        return False, reason

    return True, None


class MockTask:
    """模拟任务模型"""

    def __init__(self, trading_day_only=1, status="active"):
        self.trading_day_only = trading_day_only  # 0=否, 1=是
        self.status = status


def test_should_skip_logic():
    """测试修复后的_should_skip逻辑"""
    logger.info("=== 测试修复后的交易时间检查逻辑 ===")

    # 创建模拟任务
    task_with_trading_only = MockTask(trading_day_only=1)
    task_without_trading_only = MockTask(trading_day_only=0)
    task_paused = MockTask(trading_day_only=1, status="paused")

    # 测试场景1: 任务设置为仅交易日运行
    logger.info("\n--- 场景1: trading_day_only=1 (仅交易日运行) ---")
    should_skip, skip_reason = should_skip_simulation(task_with_trading_only)
    logger.info(f"结果: 应该跳过={should_skip}, 原因={skip_reason}")

    # 测试场景2: 任务未设置仅交易日运行
    logger.info("\n--- 场景2: trading_day_only=0 (不限制交易时间) ---")
    should_skip, skip_reason = should_skip_simulation(task_without_trading_only)
    logger.info(f"结果: 应该跳过={should_skip}, 原因={skip_reason}")

    # 测试场景3: 任务已暂停
    logger.info("\n--- 场景3: 任务已暂停 ---")
    should_skip, skip_reason = should_skip_simulation(task_paused)
    logger.info(f"结果: 应该跳过={should_skip}, 原因={skip_reason}")


def should_skip_simulation(task):
    """模拟修复后的_should_skip方法"""
    # 检查任务状态
    if task.status == "paused":
        return True, "任务已暂停"

    # 检查交易时间限制
    if task.trading_day_only:
        # 先检查是否在交易时间（包含交易日和具体交易时段）
        in_trading_hours, skip_reason = mock_is_in_trading_hours()
        if not in_trading_hours:
            return True, f"非交易时段: {skip_reason}"

    return False, None


def test_time_scenarios():
    """测试不同时间场景"""
    logger.info("\n=== 测试不同时间场景 ===")

    scenarios = [
        ("交易日交易时段内", datetime(2026, 1, 16, 10, 0)),  # 周五10:00
        ("交易日午休时间", datetime(2026, 1, 16, 12, 30)),  # 周五12:30
        ("交易日收盘后", datetime(2026, 1, 16, 16, 0)),  # 周五16:00
        ("周末", datetime(2026, 1, 18, 10, 0)),  # 周日10:00
    ]

    for scenario_name, test_time in scenarios:
        logger.info(f"\n--- {scenario_name}: {test_time} ---")

        # 模拟交易时段检查
        current_time = test_time.time()
        current_weekday = test_time.weekday()

        # 检查是否是交易日（周一至周五）
        if current_weekday >= 5:  # 5=周六, 6=周日
            reason = f"当前是周末 ({test_time.strftime('%Y-%m-%d %A')})"
            logger.info(f"交易时段检查: False, 原因: {reason}")
        else:
            # 检查是否在交易时间内
            morning_start = time(9, 20)
            morning_end = time(11, 35)
            afternoon_start = time(13, 0)
            afternoon_end = time(15, 5)

            is_morning_trading = morning_start <= current_time <= morning_end
            is_afternoon_trading = afternoon_start <= current_time <= afternoon_end

            if not (is_morning_trading or is_afternoon_trading):
                reason = f"当前不在交易时段内 ({current_time.strftime('%H:%M:%S')})"
                logger.info(f"交易时段检查: False, 原因: {reason}")
            else:
                logger.info(f"交易时段检查: True")


if __name__ == "__main__":
    try:
        test_should_skip_logic()
        test_time_scenarios()
        logger.info("\n=== 测试完成！ ===")
    except Exception as e:
        logger.error(f"测试过程中发生错误: {e}")
        sys.exit(1)
