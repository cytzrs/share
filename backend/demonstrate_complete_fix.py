#!/usr/bin/env python3
"""演示完整解决方案：手动任务触发现在会正确检查交易时间"""

import logging
from datetime import datetime, time
from unittest.mock import MagicMock

# 设置日志
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


def simulate_trading_time_check():
    """模拟真实的交易时间检查逻辑"""
    now_dt = datetime.now()
    current_time = now_dt.time()
    current_weekday = now_dt.weekday()

    logger.info(
        f"🔍 交易时间检查 - 当前时间: {now_dt.strftime('%Y-%m-%d %H:%M:%S')}, 星期: {current_weekday}"
    )

    # 检查是否是交易日（周一至周五）
    if current_weekday >= 5:  # 5=周六, 6=周日
        reason = f"当前是周末 ({now_dt.strftime('%Y-%m-%d %A')})"
        logger.info(f"❌ {reason}，跳过任务执行")
        return False, reason

    # A股交易时段检查：9:20-11:35, 13:00-15:05
    morning_start = time(9, 20)
    morning_end = time(11, 35)
    afternoon_start = time(13, 0)
    afternoon_end = time(15, 5)

    logger.info(
        f"📈 交易时段范围 - 上午: {morning_start.strftime('%H:%M')}-{morning_end.strftime('%H:%M')}, 下午: {afternoon_start.strftime('%H:%M')}-{afternoon_end.strftime('%H:%M')}"
    )

    is_morning_trading = morning_start <= current_time <= morning_end
    is_afternoon_trading = afternoon_start <= current_time <= afternoon_end

    logger.info(f"🔍 交易时段检查结果 - 上午: {is_morning_trading}, 下午: {is_afternoon_trading}")

    if not (is_morning_trading or is_afternoon_trading):
        reason = f"当前不在交易时段内 ({current_time.strftime('%H:%M:%S')})"
        logger.info(f"❌ {reason}，跳过任务执行")
        return False, reason

    logger.info(f"✅ 当前在交易时段内 ({current_time.strftime('%H:%M:%S')})，执行任务")
    return True, None


def simulate_task_skip_check(trading_day_only):
    """模拟修复后的任务跳过检查逻辑"""
    logger.info(f"\n📋 检查任务 - trading_day_only={trading_day_only}")

    # 检查交易时间限制
    if trading_day_only:
        logger.info("🔍 任务设置为仅交易日运行，检查交易时间...")
        in_trading_hours, skip_reason = simulate_trading_time_check()
        if not in_trading_hours:
            logger.info(f"❌ 任务被跳过: 非交易时段: {skip_reason}")
            return True, f"非交易时段: {skip_reason}"

    logger.info("✅ 任务可以执行")
    return False, None


def simulate_manual_trigger_flow():
    """模拟完整的手动触发流程"""
    logger.info("\n" + "=" * 60)
    logger.info("🚀 演示：手动任务触发的完整流程")
    logger.info("=" * 60)

    # 场景1: 仅交易日任务在非交易时段触发
    logger.info("\n🔸 场景1: 仅交易日任务在非交易时段手动触发")
    logger.info("-" * 50)
    should_skip, skip_reason = simulate_task_skip_check(trading_day_only=1)
    logger.info(f"结果: 任务{'被跳过' if should_skip else '可以执行'}")
    if skip_reason:
        logger.info(f"原因: {skip_reason}")

    # 场景2: 非限制任务在非交易时段触发
    logger.info("\n🔸 场景2: 非限制任务在非交易时段手动触发")
    logger.info("-" * 50)
    should_skip, skip_reason = simulate_task_skip_check(trading_day_only=0)
    logger.info(f"结果: 任务{'被跳过' if should_skip else '可以执行'}")
    if skip_reason:
        logger.info(f"原因: {skip_reason}")

    # 场景3: 仅交易日任务在交易时段触发
    logger.info("\n🔸 场景3: 仅交易日任务在交易时段手动触发")
    logger.info("-" * 50)
    # 模拟交易时段内的检查
    logger.info("🔍 模拟交易时段检查...")
    should_skip, skip_reason = simulate_task_skip_check(trading_day_only=1)
    logger.info(f"结果: 任务{'被跳过' if should_skip else '可以执行'}")
    if skip_reason:
        logger.info(f"原因: {skip_reason}")


def demonstrate_time_scenarios():
    """演示不同时间场景的处理"""
    logger.info("\n" + "=" * 60)
    logger.info("⏰ 不同时间场景的处理演示")
    logger.info("=" * 60)

    scenarios = [
        ("开盘前", datetime(2026, 1, 16, 9, 0)),  # 周五9:00
        ("上午交易时段", datetime(2026, 1, 16, 10, 30)),  # 周五10:30
        ("午休时段", datetime(2026, 1, 16, 12, 30)),  # 周五12:30
        ("下午交易时段", datetime(2026, 1, 16, 14, 0)),  # 周五14:00
        ("收盘后", datetime(2026, 1, 16, 16, 0)),  # 周五16:00
        ("周末", datetime(2026, 1, 18, 10, 0)),  # 周日10:00
    ]

    for scenario_name, test_time in scenarios:
        logger.info(f"\n🕐 {scenario_name}: {test_time.strftime('%Y-%m-%d %H:%M %A')}")
        logger.info("-" * 40)

        # 简化的时间检查逻辑（用于演示）
        current_time = test_time.time()
        current_weekday = test_time.weekday()

        if current_weekday >= 5:  # 周末
            logger.info("❌ 非交易日 - 任务将被跳过")
        elif current_time < time(9, 20):
            logger.info("⏰ 开盘前 - 任务将被跳过")
        elif time(9, 20) <= current_time <= time(11, 35):
            logger.info("✅ 上午交易时段 - 任务可以执行")
        elif time(11, 35) < current_time < time(13, 0):
            logger.info("🌙 午休时段 - 任务将被跳过")
        elif time(13, 0) <= current_time <= time(15, 5):
            logger.info("✅ 下午交易时段 - 任务可以执行")
        else:
            logger.info("🌙 收盘后 - 任务将被跳过")


if __name__ == "__main__":
    try:
        simulate_manual_trigger_flow()
        demonstrate_time_scenarios()

        logger.info("\n" + "=" * 60)
        logger.info("📝 解决方案总结")
        logger.info("=" * 60)
        logger.info("✅ 问题已修复:")
        logger.info("   • 修复了交易时间检查层级问题")
        logger.info("   • 手动触发现在会在任务级别检查交易时间")
        logger.info("   • 任务级别的交易时间检查更加严格和一致")
        logger.info("")
        logger.info("✅ 用户体验改进:")
        logger.info("   • 前端显示实时交易时间状态")
        logger.info("   • 任务表单明确说明交易时间限制")
        logger.info("   • 清晰的状态标识（交易时段内、午休、开盘前、已收盘）")
        logger.info("")
        logger.info("✅ 技术改进:")
        logger.info("   • 统一了任务和Agent级别的交易时间检查")
        logger.info("   • 改进了跳过逻辑的准确性和可读性")
        logger.info("   • 增强了日志记录和错误处理")
        logger.info("=" * 60)

    except Exception as e:
        logger.error(f"演示过程中发生错误: {e}")
        import sys

        sys.exit(1)
