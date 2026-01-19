#!/usr/bin/env python3
"""
测试Redis MCP缓存策略：验证全局缓存和Agent特定缓存的正确性
"""

import asyncio
import sys
import os

sys.path.append("/home/studio/adht/share/backend")

from app.core.cache import cache_service
from app.services.mcp_temp import _get_cache_strategy


def test_cache_strategy():
    """测试缓存策略分类"""
    print("🧪 测试缓存策略分类\n")

    # 测试全局缓存占位符
    global_placeholders = [
        "market_overview",
        "sector_flow",
        "index_daily",
        "market_sentiment",
        "mcp_tools",
        "mcp_get_index_daily",
        "mcp_get_fund_daily",
    ]

    print("📊 全局共享数据占位符:")
    for placeholder in global_placeholders:
        strategy = _get_cache_strategy(placeholder)
        status = "✅ 全局共享" if strategy == "global" else "❌ 错误（应该是全局）"
        print(f"  {placeholder:25} -> {status}")

    print("\n🔐 Agent特定数据占位符:")
    agent_placeholders = [
        "positions",
        "market_data",
        "tech_indicators",
        "current_time",
        "mcp_get_stock_basic_info",
        "mcp_get_daily_data",
    ]

    for placeholder in agent_placeholders:
        strategy = _get_cache_strategy(placeholder)
        status = "✅ Agent特定" if strategy == "agent" else "❌ 错误（应该是Agent特定）"
        print(f"  {placeholder:25} -> {status}")


def test_global_cache():
    """测试全局缓存功能"""
    print("\n🧪 测试全局缓存功能\n")

    # 模拟测试数据
    test_data = {
        "market_overview": {
            "sh_index": {"value": 3150.25, "change_pct": 0.85},
            "sz_index": {"value": 10250.36, "change_pct": 1.12},
        },
        "sector_flow": {
            "银行": {"net_inflow": 5.6, "change_pct": 1.2},
            "科技": {"net_inflow": -2.3, "change_pct": -0.5},
        },
    }

    print("📝 测试数据:")
    for key, value in test_data.items():
        print(f"  {key}: {value}")

    print("\n💾 存储到全局缓存...")

    # 存储到全局缓存
    for key, value in test_data.items():
        result = cache_service.set_mcp_global_data(key, value)
        if result:
            print(f"  ✅ {key} 存储成功")
        else:
            print(f"  ❌ {key} 存储失败")

    print("\n📖 从全局缓存读取...")

    # 从全局缓存读取
    for key, value in test_data.items():
        cached_data = cache_service.get_mcp_global_data(key)
        if cached_data == value:
            print(f"  ✅ {key} 读取成功，数据一致")
        else:
            print(f"  ❌ {key} 读取失败，数据不一致")
            print(f"     期望: {value}")
            print(f"     实际: {cached_data}")


def test_agent_cache():
    """测试Agent特定缓存功能"""
    print("\n🧪 测试Agent特定缓存功能\n")

    # 模拟两个不同的Agent
    agents = ["agent_001", "agent_002"]
    test_data = {
        "positions": [
            {"stock_code": "600000", "shares": 100},
            {"stock_code": "000001", "shares": 200},
        ],
        "portfolio_status": {"cash": 15000, "total_assets": 25000},
    }

    # 为每个Agent存储特定数据（使用不同的数据确保隔离测试）
    for i, agent_id in enumerate(agents):
        print(f"🤖 为Agent {agent_id} 存储数据...")
        # 为不同Agent使用不同的测试数据
        agent_specific_data = {
            "positions": [
                {"stock_code": "600000", "shares": 100 * (i + 1)},  # 不同持股数量
                {"stock_code": "000001", "shares": 200 * (i + 1)},
            ],
            "portfolio_status": {
                "cash": 15000 + (i * 1000),  # 不同现金余额
                "total_assets": 25000 + (i * 1000),
            },
        }
        for placeholder, data in agent_specific_data.items():
            result = cache_service.set_mcp_data(agent_id, placeholder, data)
            if result:
                print(f"  ✅ {placeholder} 存储成功")
            else:
                print(f"  ❌ {placeholder} 存储失败")

    # 验证Agent之间的数据隔离
    print("\n🔐 验证数据隔离...")
    agent1_data = cache_service.get_mcp_data(agents[0], "positions")
    agent2_data = cache_service.get_mcp_data(agents[1], "positions")

    print(f"     Agent1 positions: {agent1_data}")
    print(f"     Agent2 positions: {agent2_data}")

    # 验证数据确实不同
    if agent1_data and agent2_data:
        agent1_shares = [pos["shares"] for pos in agent1_data if "shares" in pos]
        agent2_shares = [pos["shares"] for pos in agent2_data if "shares" in pos]

        print(f"     Agent1 shares: {agent1_shares}")
        print(f"     Agent2 shares: {agent2_shares}")

        if agent1_shares != agent2_shares:
            print("  ✅ Agent之间数据隔离正常")
        else:
            print("  ❌ Agent之间数据隔离异常：数据相同")
    else:
        print("  ❌ Agent之间数据隔离异常：一个或多个Agent数据为空")

        # 进一步验证缓存键
        agent1_key = f"mcp:{agents[0]}:positions"
        agent2_key = f"mcp:{agents[1]}:positions"
        print(f"     Agent1缓存键: {agent1_key}")
        print(f"     Agent2缓存键: {agent2_key}")

        # 检查Redis中的实际键
        all_keys = cache_service.redis.keys("mcp:agent_*")
        print(f"     Redis中的Agent缓存键: {all_keys}")

    # 清理测试缓存
    print("\n🧹 清理测试缓存...")
    for agent_id in agents:
        result = cache_service.clear_agent_mcp_cache(agent_id)
        if result:
            print(f"  ✅ Agent {agent_id} 缓存清理成功")
        else:
            print(f"  ❌ Agent {agent_id} 缓存清理失败")


def main():
    """主测试函数"""
    print("🚀 开始Redis MCP缓存策略测试\n")

    try:
        # 测试缓存策略分类
        test_cache_strategy()

        # 测试全局缓存功能
        test_global_cache()

        # 测试Agent特定缓存功能
        test_agent_cache()

        print("\n🎉 所有测试完成!")

    except Exception as e:
        print(f"\n❌ 测试过程中出现错误: {e}")
        import traceback

        traceback.print_exc()


if __name__ == "__main__":
    main()
