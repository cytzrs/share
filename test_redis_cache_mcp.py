#!/usr/bin/env python3
"""
测试Redis缓存MCP数据功能
"""

import asyncio
import sys
import os
from datetime import datetime

# 添加backend路径
sys.path.insert(0, "/home/studio/adht/share/backend")

from app.core.cache import cache_service, CacheKeys, CacheTTL
from app.services.mcp_temp import MCPAgentIntegration
from app.db.session import SessionLocal


async def test_redis_cache_mcp():
    """测试Redis缓存MCP数据功能"""
    print("🧪 测试Redis缓存MCP数据功能...")

    db = SessionLocal()

    try:
        print("\n1️⃣ 测试基础Redis连接...")
        # 测试Redis连接
        redis_available = cache_service._is_available()
        print(f"   Redis可用: {redis_available}")

        if not redis_available:
            print("   ⚠️ Redis不可用，跳过缓存测试")
            return

        print("\n2️⃣ 测试MCP数据缓存和获取...")
        # 测试数据
        test_agent_id = "test-agent-123"
        test_placeholder = "market_overview"
        test_data = {
            "timestamp": datetime.now().isoformat(),
            "data": {
                "000001.SH": {
                    "name": "上证指数",
                    "close": 3200.50,
                    "change": 15.20,
                    "volume": 1000000,
                }
            },
        }

        # 清理可能存在的测试缓存
        print(f"   清理Agent {test_agent_id} 的MCP缓存...")
        cache_service.clear_agent_mcp_cache(test_agent_id)

        # 测试缓存数据
        print(f"   设置MCP数据: {test_placeholder}")
        success = cache_service.set_mcp_data(test_agent_id, test_placeholder, test_data)
        print(f"   缓存设置结果: {success}")

        # 获取缓存数据
        print(f"   获取MCP数据: {test_placeholder}")
        cached_data = cache_service.get_mcp_data(test_agent_id, test_placeholder)
        print(f"   缓存获取结果: {cached_data is not None}")

        if cached_data:
            print(f"   数据匹配: {cached_data == test_data}")
            print(f"   数据内容: {cached_data}")

        print("\n3️⃣ 测试MCP集成服务缓存...")
        # 创建MCP集成实例
        mcp_integration = MCPAgentIntegration(db)
        print("   MCP集成实例创建成功")

        # 测试占位符
        test_placeholders = ["{{market_overview}}", "{{hot_stocks}}"]
        test_context = {
            "cash": "20000",
            "positions": [],
            "total_assets": "20000",
            "return_rate": "0",
        }

        print(f"   占位符: {test_placeholders}")

        # 第一次调用（应该调用MCP API并缓存）
        print(f"\n   📞 第一次MCP调用（预期：调用API并缓存）...")
        result1 = await mcp_integration.call_smart_mcp_for_placeholders(
            agent_id=test_agent_id,
            placeholders=test_placeholders,
            context_data=test_context,
        )

        print(f"   第一次调用结果: {result1.get('success', False)}")
        print(f"   第一次调用统计: {result1.get('summary', {})}")

        # 第二次调用（应该使用缓存）
        print(f"\n   📞 第二次MCP调用（预期：使用Redis缓存）...")
        result2 = await mcp_integration.call_smart_mcp_for_placeholders(
            agent_id=test_agent_id,
            placeholders=test_placeholders,
            context_data=test_context,
        )

        print(f"   第二次调用结果: {result2.get('success', False)}")
        print(f"   第二次调用统计: {result2.get('summary', {})}")

        print("\n4️⃣ 验证缓存效果...")
        # 检查是否生成了缓存键
        all_keys = cache_service.redis.keys(f"{CacheKeys.MCP_DATA}{test_agent_id}:*")
        print(f"   生成的缓存键数量: {len(all_keys)}")
        print(f"   缓存键: {all_keys[:5]}...")  # 显示前5个键

        print("\n✅ 测试完成!")

    except Exception as e:
        print(f"\n❌ 测试失败: {str(e)}")
        import traceback

        traceback.print_exc()

    finally:
        try:
            db.close()
        except:
            pass


async def test_cache_fallback():
    """测试缓存回退机制"""
    print("\n🔄 测试缓存回退机制...")

    test_agent_id = "test-fallback-agent"

    # 先设置一些测试缓存数据
    test_data = {
        "fallback_data": True,
        "timestamp": datetime.now().isoformat(),
        "source": "cache",
    }

    # 模拟MCP服务器不可用的情况，通过缓存回退
    success = cache_service.set_mcp_data(test_agent_id, "market_overview", test_data)
    print(f"   预置缓存数据: {success}")

    # 尝试获取缓存数据作为回退
    cached_fallback = cache_service.get_mcp_data(test_agent_id, "market_overview")
    print(f"   缓存回退数据: {cached_fallback}")

    # 清理测试缓存
    cache_service.clear_agent_mcp_cache(test_agent_id)
    print("   测试缓存已清理")


if __name__ == "__main__":
    asyncio.run(test_redis_cache_mcp())
    asyncio.run(test_cache_fallback())
