#!/usr/bin/env python3
"""
综合测试Agent决策中MCP缓存功能
"""

import asyncio
import sys
import os
from datetime import datetime

# 添加backend路径
sys.path.insert(0, "/home/studio/adht/share/backend")

from app.db.session import SessionLocal
from app.api.agents import trigger_agent_decision
from app.db.models import ModelAgentModel
from app.core.cache import cache_service


async def test_agent_mcp_cache_comprehensive():
    """综合测试Agent决策中MCP缓存功能"""
    print("🔍 综合测试Agent决策中MCP缓存功能...")

    db = SessionLocal()

    try:
        # 获取一个活跃的Agent
        active_agent = (
            db.query(ModelAgentModel).filter(ModelAgentModel.status == "active").first()
        )

        if not active_agent:
            print("❌ 没有找到活跃的Agent")
            return

        agent_id = active_agent.agent_id
        print(f"✅ 测试Agent: {active_agent.name} (ID: {agent_id})")

        # 清理Agent的MCP缓存
        print(f"\n🧹 清理Agent {agent_id} 的MCP缓存...")
        cache_service.clear_agent_mcp_cache(agent_id)

        # 检查Redis可用性
        redis_available = cache_service._is_available()
        print(f"   Redis可用: {redis_available}")

        if not redis_available:
            print("   ⚠️ Redis不可用，跳过缓存测试")
            return

        print(f"\n📊 第一次Agent决策 (预期: 调用MCP API并缓存数据)...")
        result1 = await trigger_agent_decision(
            agent_id=agent_id, db=db, force_execution=True
        )

        print(f"   第一次决策结果: {result1.get('success', False)}")
        print(f"   执行订单数: {result1.get('executed_count', 0)}")

        if result1.get("error_message"):
            print(f"   错误信息: {result1['error_message']}")

        # 等待处理完成
        print(f"\n⏳ 等待MCP数据处理完成...")
        await asyncio.sleep(3)

        # 检查缓存状态
        print(f"\n📋 检查缓存状态 (第一次调用后)...")
        cache_keys = cache_service.redis.keys(f"mcp:{agent_id}:*")
        print(f"   缓存键数量: {len(cache_keys)}")
        print(f"   缓存键示例: {cache_keys[:3]}")

        # 读取一些缓存数据进行验证
        for key in cache_keys[:2]:
            try:
                cached_data = cache_service.get(key)
                if cached_data:
                    placeholder = key.split(":")[-1]
                    print(f"   {placeholder}: {len(cached_data)} 字符")
            except Exception as e:
                print(f"   读取缓存 {key} 失败: {e}")

        print(f"\n📊 第二次Agent决策 (预期: 使用Redis缓存)...")
        result2 = await trigger_agent_decision(
            agent_id=agent_id, db=db, force_execution=True
        )

        print(f"   第二次决策结果: {result2.get('success', False)}")
        print(f"   执行订单数: {result2.get('executed_count', 0)}")

        # 检查缓存状态
        print(f"\n📋 检查缓存状态 (第二次调用后)...")
        cache_keys_after = cache_service.redis.keys(f"mcp:{agent_id}:*")
        print(f"   缓存键数量: {len(cache_keys_after)}")

        # 比较缓存数量变化
        if len(cache_keys_after) == len(cache_keys):
            print(f"   ✅ 缓存键数量相同 (预期: 缓存被重复使用)")
        else:
            print(f"   ⚠️ 缓存键数量变化: {len(cache_keys)} → {len(cache_keys_after)}")

        print(f"\n🎯 测试缓存命中效果...")
        # 模拟一个占位符的缓存命中测试
        test_placeholder = "market_overview"
        cached_data = cache_service.get_mcp_data(agent_id, test_placeholder)
        if cached_data:
            print(f"   ✅ {test_placeholder} 缓存数据存在")
            print(f"   数据长度: {len(str(cached_data))} 字符")
            print(f"   数据类型: {type(cached_data)}")

            # 检查数据是否包含真实市场数据
            data_str = str(cached_data)
            if (
                "000001" in data_str
                or "上证" in data_str
                or "market" in data_str.lower()
            ):
                print(f"   ✅ 包含真实市场数据")
            else:
                print(f"   ⚠️ 未检测到明显市场数据关键词")
        else:
            print(f"   ❌ {test_placeholder} 缓存数据不存在")

        print(f"\n✅ 综合测试完成!")
        print(f"   📊 第一次决策: {'✅' if result1.get('success') else '❌'}")
        print(f"   📊 第二次决策: {'✅' if result2.get('success') else '❌'}")
        print(f"   💾 缓存功能: {'✅' if cached_data else '❌'}")
        print(f"   🚀 MCP集成: {'✅' if len(cache_keys) > 0 else '❌'}")

    except Exception as e:
        print(f"\n❌ 测试失败: {str(e)}")
        import traceback

        traceback.print_exc()

    finally:
        try:
            db.close()
        except:
            pass


if __name__ == "__main__":
    asyncio.run(test_agent_mcp_cache_comprehensive())
