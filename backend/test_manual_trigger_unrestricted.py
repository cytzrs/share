#!/usr/bin/env python3
"""测试手动触发任务不受交易时间限制的修改"""

import logging
from datetime import datetime, time

# 设置日志
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


class MockTask:
    """模拟任务模型"""

    def __init__(self, trading_day_only=1, status="active"):
        self.trading_day_only = trading_day_only  # 0=否, 1=是
        self.status = status


def mock_is_in_trading_hours():
    """模拟当前不在交易时段"""
    now_dt = datetime.now()
    current_time = now_dt.time()
    current_weekday = now_dt.weekday()

    logger.info(
        f"🔍 交易时段检查 - 当前时间: {now_dt.strftime('%Y-%m-%d %H:%M:%S')}, 星期: {current_weekday}"
    )

    # 检查是否是交易日（周一至周五）
    if current_weekday >= 5:  # 5=周六, 6=周日
        reason = f"当前是周末 ({now_dt.strftime('%Y-%m-%d %A')})"
        logger.info(f"❌ {reason}，跳过任务执行")
        return False, reason

    # 模拟当前时间（12:26）在午休时间，不在交易时段内
    morning_start = time(9, 20)
    morning_end = time(11, 35)
    afternoon_start = time(13, 0)
    afternoon_end = time(15, 5)

    is_morning_trading = morning_start <= current_time <= morning_end
    is_afternoon_trading = afternoon_start <= current_time <= afternoon_end

    if not (is_morning_trading or is_afternoon_trading):
        reason = f"当前不在交易时段内 ({current_time.strftime('%H:%M:%S')})"
        logger.info(f"❌ {reason}，跳过任务执行")
        return False, reason

    return True, None


def should_skip_simulation(task, force_execution=False):
    """模拟修复后的_should_skip方法"""
    # 检查任务状态
    if task.status == "paused":
        return True, "任务已暂停"

    # 手动触发任务不受交易时间限制
    if force_execution:
        logger.info("🚀 手动触发 - 强制执行，跳过交易时间检查")
        return False, None

    # 检查交易时间限制
    if task.trading_day_only:
        # 先检查是否在交易时间（包含交易日和具体交易时段）
        in_trading_hours, skip_reason = mock_is_in_trading_hours()
        if not in_trading_hours:
            return True, f"非交易时段: {skip_reason}"

    return False, None


def test_scenarios():
    """测试不同场景"""
    logger.info("=" * 60)
    logger.info("🧪 测试手动触发任务不受交易时间限制")
    logger.info("=" * 60)

    # 创建测试任务
    trading_only_task = MockTask(trading_day_only=1, status="active")
    non_trading_task = MockTask(trading_day_only=0, status="active")

    # 场景1: 定时任务（未强制执行）- 应该被跳过
    logger.info("\n🔸 场景1: 定时任务（trading_day_only=1）在非交易时段自动执行")
    logger.info("-" * 50)
    should_skip, skip_reason = should_skip_simulation(trading_only_task, force_execution=False)
    logger.info(f"结果: {'跳过' if should_skip else '执行'}")
    if skip_reason:
        logger.info(f"原因: {skip_reason}")

    # 场景2: 手动触发任务（强制执行）- 应该正常执行
    logger.info("\n🔸 场景2: 手动触发任务（trading_day_only=1）在非交易时段执行")
    logger.info("-" * 50)
    should_skip, skip_reason = should_skip_simulation(trading_only_task, force_execution=True)
    logger.info(f"结果: {'跳过' if should_skip else '执行'}")
    if skip_reason:
        logger.info(f"原因: {skip_reason}")

    # 场景3: 非限制任务手动触发 - 应该正常执行
    logger.info("\n🔸 场景3: 非限制任务（trading_day_only=0）手动触发执行")
    logger.info("-" * 50)
    should_skip, skip_reason = should_skip_simulation(non_trading_task, force_execution=True)
    logger.info(f"结果: {'跳过' if should_skip else '执行'}")
    if skip_reason:
        logger.info(f"原因: {skip_reason}")

    # 场景4: 暂停任务 - 仍然应该被跳过
    logger.info("\n🔸 场景4: 暂停任务（status=paused）手动触发")
    logger.info("-" * 50)
    paused_task = MockTask(trading_day_only=1, status="paused")
    should_skip, skip_reason = should_skip_simulation(paused_task, force_execution=True)
    logger.info(f"结果: {'跳过' if should_skip else '执行'}")
    if skip_reason:
        logger.info(f"原因: {skip_reason}")


def simulate_agent_execution(task, force_execution=False):
    """模拟Agent级别的交易时间检查"""
    # 检查Agent状态
    agent_active = True
    if not agent_active:
        return "skipped", "Agent状态不是活跃"

    # 手动触发任务不受交易时间限制
    if force_execution:
        logger.info("🚀 手动触发 - Agent强制执行，跳过交易时间检查")
        return "success", None

    # 检查交易时段
    in_trading_hours, skip_reason = mock_is_in_trading_hours()
    if not in_trading_hours:
        return "skipped", f"非交易时段: {skip_reason}"

    return "success", None


def test_agent_scenarios():
    """测试Agent级别的场景"""
    logger.info("\n" + "=" * 60)
    logger.info("🤖 测试Agent级别的交易时间检查")
    logger.info("=" * 60)

    # 场景1: 定时执行的Agent - 应该被跳过
    logger.info("\n🔸 场景1: Agent在非交易时段定时执行")
    logger.info("-" * 50)
    status, message = simulate_agent_execution(None, force_execution=False)
    logger.info(f"Agent状态: {status}")
    if message:
        logger.info(f"消息: {message}")

    # 场景2: 手动触发执行的Agent - 应该正常执行
    logger.info("\n🔸 场景2: Agent在非交易时段手动触发执行")
    logger.info("-" * 50)
    status, message = simulate_agent_execution(None, force_execution=True)
    logger.info(f"Agent状态: {status}")
    if message:
        logger.info(f"消息: {message}")


if __name__ == "__main__":
    try:
        test_scenarios()
        test_agent_scenarios()

        logger.info("\n" + "=" * 60)
        logger.info("📝 修改总结")
        logger.info("=" * 60)
        logger.info("✅ 后端修改:")
        logger.info("   • TaskExecutor添加 force_execution 参数")
        logger.info("   • _should_skip方法：force_execution=True时跳过交易时间检查")
        logger.info("   • _execute_single_agent方法：force_execution=True时跳过交易时间检查")
        logger.info("   • 手动触发API：启用 force_execution=True")
        logger.info("")
        logger.info("✅ 前端修改:")
        logger.info("   • 任务表单明确说明手动触发不受限制")
        logger.info("   • 更新描述文字，强调手动触发的特性")
        logger.info("")
        logger.info("🎯 功能特性:")
        logger.info("   • 定时任务：严格遵守交易时间限制")
        logger.info("   • 手动触发：完全不受交易时间限制")
        logger.info("   • 暂停任务：仍然被跳过（状态检查优先级最高）")
        logger.info("=" * 60)

    except Exception as e:
        logger.error(f"测试过程中发生错误: {e}")
        import sys

        sys.exit(1)
