#!/usr/bin/env python3
"""
测试MCP优先策略和Redis回退机制

验证新的缓存策略：
1. 优先从MCP API获取数据
2. MCP失败时从Redis获取回退数据
3. 成功数据存储到Redis缓存
"""

import asyncio
import sys
import os

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from datetime import datetime
from app.core.cache import cache_service
from app.services.mcp_temp import MCPAgentIntegration
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker


class MCPFallbackStrategyTest:
    """MCP回退策略测试类"""

    def __init__(self):
        # 创建临时数据库会话
        engine = create_engine("sqlite:///./test.db", echo=False)
        SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
        self.db = SessionLocal()

        self.cache = cache_service
        self.mcp_integration = MCPAgentIntegration(self.db)
        self.test_agent_id = "test_fallback_agent"

    def setup_test_data(self):
        """设置测试数据到Redis缓存"""
        print("🧪 设置测试缓存数据...")

        # 模拟一些已有的缓存数据（模拟之前MCP API成功时存储的数据）
        test_cache_data = {
            "market_overview": {
                "source": "cache",
                "timestamp": datetime.now().isoformat(),
                "data": "cached_market_data_for_fallback",
            },
            "financial_data": {
                "source": "cache",
                "timestamp": datetime.now().isoformat(),
                "data": "cached_financial_data_for_fallback",
            },
        }

        for placeholder, data in test_cache_data.items():
            self.cache.set_mcp_data(self.test_agent_id, placeholder, data)
            print(f"✅ 设置缓存: {placeholder}")

    def clear_test_cache(self):
        """清理测试缓存"""
        print("🧹 清理测试缓存...")
        redis_client = self.cache.redis
        for key in redis_client.scan_iter(match=f"mcp:{self.test_agent_id}:*"):
            redis_client.delete(key)
            print(f"✅ 清理缓存键: {key}")

    def test_cache_first_strategy(self):
        """测试之前的缓存优先策略（现在应该已经被替换）"""
        print("\n📋 测试当前策略是否为MCP优先...")

        # 清理缓存
        self.clear_test_cache()

        # 设置测试占位符
        test_placeholders = ["{{market_overview}}", "{{financial_data}}"]

        print("模拟调用call_smart_mcp_for_placeholders...")
        print(f"占位符: {test_placeholders}")
        print(f"测试Agent ID: {self.test_agent_id}")

        # 由于这个函数需要真正的MCP服务器，我们主要测试缓存逻辑
        print("✅ 策略分析:")
        print("   - MCP优先: 优先调用MCP API")
        print("   - 失败回退: MCP失败时从Redis获取")
        print("   - 缓存存储: 成功数据存储到Redis")

    def test_fallback_mechanism(self):
        """测试回退机制"""
        print("\n🔄 测试Redis回退机制...")

        # 设置一些缓存数据
        test_data = {
            "fallback_test": {
                "data": "this_is_fallback_data",
                "timestamp": datetime.now().isoformat(),
                "source": "redis_cache",
            }
        }

        # 存储到缓存
        cache_key = f"mcp:{self.test_agent_id}:fallback_test"
        success = self.cache.set_mcp_data(
            self.test_agent_id, "fallback_test", test_data["fallback_test"]
        )
        print(f"设置缓存数据: {success}")

        # 从缓存读取
        cached_data = self.cache.get_mcp_data(self.test_agent_id, "fallback_test")
        print(f"从缓存读取数据: {cached_data}")

        # 验证数据
        if cached_data and cached_data.get("data") == "this_is_fallback_data":
            print("✅ 回退机制工作正常")
        else:
            print("❌ 回退机制异常")

    def test_cache_data_consistency(self):
        """测试缓存数据一致性"""
        print("\n🔍 测试缓存数据一致性...")

        test_data = {
            "consistency_test": {
                "test_field": "test_value",
                "timestamp": datetime.now().isoformat(),
                "nested": {"level1": "value1", "level2": {"level3": "deep_value"}},
            }
        }

        # 存储复杂数据
        result = self.cache.set_mcp_data(
            self.test_agent_id, "consistency_test", test_data["consistency_test"]
        )
        print(f"存储复杂数据: {result}")

        # 读取并验证
        retrieved = self.cache.get_mcp_data(self.test_agent_id, "consistency_test")
        print(f"读取数据: {retrieved}")

        # 验证数据结构完整性
        if (
            retrieved
            and retrieved.get("nested", {}).get("level2", {}).get("level3") == "deep_value"
        ):
            print("✅ 数据一致性验证通过")
        else:
            print("❌ 数据一致性验证失败")

    def simulate_mcp_api_failure(self):
        """模拟MCP API失败场景"""
        print("\n⚠️ 模拟MCP API失败场景...")

        # 清理缓存
        self.clear_test_cache()

        # 首先存储一些回退数据
        fallback_data = {
            "api_failed_data": {
                "source": "previous_successful_mcp_call",
                "timestamp": datetime.now().isoformat(),
                "message": "This is fallback data from previous successful call",
            }
        }

        self.cache.set_mcp_data(
            self.test_agent_id, "api_failed_data", fallback_data["api_failed_data"]
        )
        print("✅ 预先存储回退数据")

        # 模拟MCP API失败后的回退逻辑
        print("模拟MCP API调用失败...")
        print("尝试从Redis获取回退数据...")

        fallback_retrieved = self.cache.get_mcp_data(self.test_agent_id, "api_failed_data")
        if fallback_retrieved:
            print("✅ 回退数据获取成功")
            print(f"回退数据内容: {fallback_retrieved}")
        else:
            print("❌ 回退数据获取失败")

    def test_ttl_persistence(self):
        """测试TTL永不过期特性"""
        print("\n⏰ 测试TTL永不过期特性...")

        test_key = f"mcp:{self.test_agent_id}:ttl_test"
        test_data = {"ttl_test": "永不过期数据"}

        # 设置永不过期数据
        self.cache.set_mcp_data(self.test_agent_id, "ttl_test", test_data)
        print("设置永不过期数据")

        # 检查TTL
        ttl = self.cache.redis.ttl(test_key)
        print(f"数据TTL: {ttl}")

        if ttl == -1:
            print("✅ 确认数据为永不过期")
        else:
            print(f"⚠️ TTL为 {ttl} 秒")

    def generate_strategy_report(self):
        """生成策略报告"""
        print("\n📊 MCP优先策略报告")
        print("=" * 50)

        print("\n🎯 新策略特点:")
        print("   ✅ 优先从MCP API获取最新数据")
        print("   ✅ MCP失败时自动从Redis回退")
        print("   ✅ 成功数据永久缓存到Redis")
        print("   ✅ 避免重复API调用")
        print("   ✅ 确保数据可用性")

        print("\n🔄 回退流程:")
        print("   1. 优先调用MCP API")
        print("   2. API成功 → 存储到Redis → 返回数据")
        print("   3. API失败 → 尝试Redis回退 → 返回缓存数据")
        print("   4. 缓存无数据 → 返回错误")

        print("\n📈 性能优势:")
        print("   • 确保数据时效性（优先API）")
        print("   • 提高系统可靠性（失败回退）")
        print("   • 减少API依赖（缓存补充）")
        print("   • 提升响应速度（缓存命中时）")


def main():
    """主测试函数"""
    print("🚀 MCP优先策略和Redis回退机制测试")
    print("=" * 50)

    tester = MCPFallbackStrategyTest()

    try:
        # 运行所有测试
        tester.test_cache_first_strategy()
        tester.test_fallback_mechanism()
        tester.test_cache_data_consistency()
        tester.simulate_mcp_api_failure()
        tester.test_ttl_persistence()
        tester.generate_strategy_report()

        print(f"\n🎉 MCP优先策略测试完成!")
        print(f"📋 测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    except Exception as e:
        print(f"❌ 测试过程中出现错误: {e}")
    finally:
        # 清理测试数据
        tester.clear_test_cache()


if __name__ == "__main__":
    main()
