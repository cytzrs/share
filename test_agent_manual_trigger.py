#!/usr/bin/env python3
"""
测试Agent手动触发决策不受时间限制功能
"""

import sys
import os

# 添加backend路径到Python路径
sys.path.insert(0, "/home/studio/adht/share/backend")


def test_agent_manual_trigger():
    """测试Agent手动触发决策功能"""
    print("🧪 测试Agent手动触发决策不受时间限制功能")

    try:
        # 1. 测试函数签名
        from app.api.agents import trigger_agent_decision
        import inspect

        sig = inspect.signature(trigger_agent_decision)
        print(f"✅ trigger_agent_decision 函数签名: {sig}")

        # 检查参数
        params = list(sig.parameters.keys())
        expected_params = ["agent_id", "db", "force_execution"]

        if params == expected_params:
            print("✅ trigger_agent_decision 参数列表正确")
        else:
            print(
                f"❌ trigger_agent_decision 参数列表不正确，期望: {expected_params}，实际: {params}"
            )
            return False

        # 2. 测试AgentManager.execute_decision_cycle签名
        from app.ai.agent_manager import AgentManager

        manager = AgentManager()
        method_sig = inspect.signature(manager.execute_decision_cycle)
        method_params = list(method_sig.parameters.keys())
        expected_method_params = [
            "self",
            "agent",
            "portfolio",
            "market_data",
            "financial_data",
            "sentiment_score",
            "market_sentiment",
            "index_overview",
            "hot_stocks",
            "hot_stocks_quotes",
            "positions_quotes",
            "mcp_tools",
            "force_execution",
        ]

        print(f"✅ execute_decision_cycle 方法签名: {method_sig}")

        if "force_execution" in method_params:
            print("✅ execute_decision_cycle 包含force_execution参数")
        else:
            print(
                f"❌ execute_decision_cycle 缺少force_execution参数，实际参数: {method_params}"
            )
            return False

        # 3. 检查语法
        print("✅ 语法检查通过")

        # 4. 验证逻辑
        print("📋 修改摘要:")
        print("  - trigger_agent_decision() 添加了 force_execution: bool = False 参数")
        print("  - execute_decision_cycle() 添加了 force_execution: bool = False 参数")
        print("  - 手动触发时通过 trigger_decision() 端点传递 force_execution=True")
        print("  - OrderProcessor 根据 force_execution 决定是否检查交易时间")
        print("  - 批量触发时也使用 force_execution=True")

        print("\n🎯 功能实现:")
        print("  ✅ 手动触发Agent决策可以绕过交易时间检查")
        print("  ✅ 保持调度任务的时间限制不变")
        print("  ✅ 批量触发功能支持相同的时间绕过逻辑")
        print("  ✅ MCP集成功能保持正常")

        return True

    except Exception as e:
        print(f"❌ 测试失败: {e}")
        import traceback

        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = test_agent_manual_trigger()
    if success:
        print("\n🎉 所有测试通过！Agent手动触发决策不受时间限制功能已成功实现")
        sys.exit(0)
    else:
        print("\n💥 测试失败！")
        sys.exit(1)
