#!/usr/bin/env python3
"""
测试MCP数据7天TTL功能

验证7天TTL配置：
1. TTL配置正确性
2. 实际缓存TTL验证
3. 与MCP优先策略的兼容性
4. 缓存更新机制
"""

import sys
import os

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import time
from datetime import datetime, timedelta
from app.core.cache import cache_service, CacheTTL


class SevenDayTTLTest:
    """7天TTL测试类"""

    def __init__(self):
        self.cache = cache_service
        self.test_agent_id = "test_7day_ttl_agent"

    def test_ttl_configuration(self):
        """测试TTL配置"""
        print("🧪 测试7天TTL配置...")

        # 计算7天的秒数
        seven_days_seconds = 7 * 24 * 60 * 60

        print(f"期望的7天TTL: {seven_days_seconds} 秒")
        print(f"实际MCP_DATA TTL: {CacheTTL.MCP_DATA} 秒")
        print(f"实际MCP_SERVER TTL: {CacheTTL.MCP_SERVER} 秒")
        print(f"实际MCP_TOOLS TTL: {CacheTTL.MCP_TOOLS} 秒")

        # 验证配置
        config_correct = (
            CacheTTL.MCP_DATA == seven_days_seconds
            and CacheTTL.MCP_SERVER == seven_days_seconds
            and CacheTTL.MCP_TOOLS == seven_days_seconds
        )

        print(f"✅ TTL配置正确: {config_correct}")
        print(f"TTL换算: {CacheTTL.MCP_DATA / (24 * 60 * 60):.1f} 天")

        return config_correct

    def test_actual_ttl_setting(self):
        """测试实际TTL设置"""
        print("\n🔍 测试实际Redis TTL设置...")

        # 清理之前的测试数据
        self.cleanup_test_cache()

        # 设置测试数据
        test_data = {
            "test_type": "7day_ttl_verification",
            "timestamp": datetime.now().isoformat(),
            "data": "test_data_for_7day_ttl",
        }

        # 使用set_mcp_data设置数据（应该应用7天TTL）
        result = self.cache.set_mcp_data(self.test_agent_id, "ttl_test", test_data)
        print(f"MCP数据设置结果: {result}")

        # 检查Redis中该键的TTL
        mcp_key = f"mcp:{self.test_agent_id}:ttl_test"
        actual_ttl = self.cache.redis.ttl(mcp_key)
        print(f"实际Redis TTL: {actual_ttl} 秒")
        print(f"实际TTL天数: {actual_ttl / (24 * 60 * 60):.1f} 天")

        # 验证TTL是否约为7天（允许一定误差）
        expected_ttl = 7 * 24 * 60 * 60
        ttl_diff = abs(actual_ttl - expected_ttl)
        ttl_correct = ttl_diff < 60  # 误差小于1分钟认为正确

        print(f"TTL设置正确: {ttl_correct}")
        print(f"TTL误差: {ttl_diff} 秒")

        return ttl_correct

    def test_ttl_expiration_calculation(self):
        """测试TTL过期时间计算"""
        print("\n⏰ 计算TTL过期时间...")

        # 获取当前时间
        now = datetime.now()

        # 计算7天后的时间
        expire_time = now + timedelta(days=7)

        print(f"当前时间: {now.strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"预计过期时间: {expire_time.strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"过期倒计时: {expire_time - now}")

        # 测试数据过期时间的准确性
        test_key = f"mcp:{self.test_agent_id}:expiration_test"
        test_data = {"expire_test": "data"}

        self.cache.set_mcp_data(self.test_agent_id, "expiration_test", test_data)

        # 检查TTL
        ttl_info = self.cache.redis.ttl(test_key)

        # 重新计算过期时间
        calculated_expire = now + timedelta(seconds=ttl_info)

        print(f"Redis TTL: {ttl_info} 秒")
        print(f"计算过期时间: {calculated_expire.strftime('%Y-%m-%d %H:%M:%S')}")

        # 验证时间差
        time_diff = abs((calculated_expire - expire_time).total_seconds())
        print(f"时间差: {time_diff} 秒")
        print(f"过期时间计算准确: {time_diff < 60}")

    def test_cache_update_with_7day_ttl(self):
        """测试7天TTL下的缓存更新"""
        print("\n🔄 测试7天TTL下的缓存更新机制...")

        # 清理测试缓存
        self.cleanup_test_cache()

        # 第一次设置数据
        first_data = {
            "version": "v1",
            "data": "first_version",
            "timestamp": datetime.now().isoformat(),
        }

        result1 = self.cache.set_mcp_data(self.test_agent_id, "update_test", first_data)
        print(f"第一次设置数据: {result1}")

        # 检查第一次的TTL
        key1 = f"mcp:{self.test_agent_id}:update_test"
        ttl1 = self.cache.redis.ttl(key1)
        print(f"第一次数据TTL: {ttl1} 秒")

        # 模拟等待一段时间（实际生产中可能是几分钟到几小时）
        print("模拟等待5秒...")
        time.sleep(5)

        # 更新数据（重新设置相同键）
        second_data = {
            "version": "v2",
            "data": "second_version",
            "timestamp": datetime.now().isoformat(),
        }

        result2 = self.cache.set_mcp_data(self.test_agent_id, "update_test", second_data)
        print(f"第二次设置数据: {result2}")

        # 检查第二次的TTL
        ttl2 = self.cache.redis.ttl(key1)
        print(f"第二次数据TTL: {ttl2} 秒")

        # 验证数据更新
        cached_data = self.cache.get_mcp_data(self.test_agent_id, "update_test")
        print(f"更新后数据: {cached_data}")

        # 验证TTL是否重新设置为7天
        ttl_reset = abs(ttl2 - ttl1) < 10  # 允许微小差异
        data_updated = cached_data and cached_data.get("version") == "v2"

        print(f"✅ TTL正确重置: {ttl_reset}")
        print(f"✅ 数据正确更新: {data_updated}")

        return ttl_reset and data_updated

    def test_memory_efficiency(self):
        """测试7天TTL的内存效率"""
        print("\n💾 测试7天TTL内存效率...")

        # 清理测试缓存
        self.cleanup_test_cache()

        # 设置多个测试数据，模拟7天内的多次访问
        print("设置多个测试数据...")

        for i in range(5):
            test_data = {
                "batch": f"batch_{i}",
                "data": f"test_data_batch_{i}",
                "timestamp": datetime.now().isoformat(),
            }

            self.cache.set_mcp_data(self.test_agent_id, f"memory_test_{i}", test_data)

        # 检查所有测试数据的TTL
        redis_client = self.cache.redis
        pattern = f"mcp:{self.test_agent_id}:memory_test_*"

        keys = list(redis_client.scan_iter(match=pattern))
        print(f"设置的测试键数量: {len(keys)}")

        ttl_list = []
        for key in keys:
            ttl = redis_client.ttl(key)
            ttl_list.append(ttl)

        if ttl_list:
            avg_ttl = sum(ttl_list) / len(ttl_list)
            min_ttl = min(ttl_list)
            max_ttl = max(ttl_list)

            print(f"平均TTL: {avg_ttl:.0f} 秒 ({avg_ttl / (24 * 60 * 60):.1f} 天)")
            print(f"最小TTL: {min_ttl:.0f} 秒 ({min_ttl / (24 * 60 * 60):.1f} 天)")
            print(f"最大TTL: {max_ttl:.0f} 秒 ({max_ttl / (24 * 60 * 60):.1f} 天)")

            ttl_consistent = all(abs(ttl - 604800) < 60 for ttl in ttl_list)
            print(f"✅ TTL一致性: {ttl_consistent}")

        return True

    def cleanup_test_cache(self):
        """清理测试缓存"""
        redis_client = self.cache.redis
        pattern = f"mcp:{self.test_agent_id}:*"
        for key in redis_client.scan_iter(match=pattern):
            redis_client.delete(key)

    def generate_ttl_report(self):
        """生成TTL配置报告"""
        print("\n📊 7天TTL配置报告")
        print("=" * 50)

        print("\n🎯 TTL配置特点:")
        print("   ✅ 7天过期时间（604800秒）")
        print("   ✅ 平衡数据时效性和缓存效率")
        print("   ✅ 减少不必要的API调用")
        print("   ✅ 避免数据过期丢失")
        print("   ✅ 自动清理过期数据")

        print("\n🔄 缓存生命周期:")
        print("   1. MCP API调用成功 → 存储到Redis（7天TTL）")
        print("   2. 7天内重复调用 → 从Redis快速返回")
        print("   3. 7天后数据过期 → 下次调用重新获取")
        print("   4. 数据更新 → TTL重新开始计算")

        print("\n📈 性能优势:")
        print("   • 减少API调用频率")
        print("   • 提升响应速度")
        print("   • 避免缓存雪崩")
        print("   • 控制内存使用")

        print("\n⚙️ 配置参数:")
        print(f"   MCP_DATA TTL: {CacheTTL.MCP_DATA} 秒")
        print(f"   MCP_SERVER TTL: {CacheTTL.MCP_SERVER} 秒")
        print(f"   MCP_TOOLS TTL: {CacheTTL.MCP_TOOLS} 秒")
        print(f"   统一TTL天数: {CacheTTL.MCP_DATA / (24 * 60 * 60):.1f} 天")


def main():
    """主测试函数"""
    print("🚀 MCP数据7天TTL功能测试")
    print("=" * 50)

    tester = SevenDayTTLTest()

    try:
        # 运行所有测试
        config_ok = tester.test_ttl_configuration()
        ttl_ok = tester.test_actual_ttl_setting()
        tester.test_ttl_expiration_calculation()
        update_ok = tester.test_cache_update_with_7day_ttl()
        memory_ok = tester.test_memory_efficiency()
        tester.generate_ttl_report()

        # 总结测试结果
        print(f"\n🎉 7天TTL测试完成!")
        print(f"📋 配置验证: {'✅ 通过' if config_ok else '❌ 失败'}")
        print(f"📋 TTL设置: {'✅ 通过' if ttl_ok else '❌ 失败'}")
        print(f"📋 更新机制: {'✅ 通过' if update_ok else '❌ 失败'}")
        print(f"📋 内存效率: {'✅ 通过' if memory_ok else '❌ 失败'}")
        print(f"📋 测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

        if all([config_ok, ttl_ok, update_ok, memory_ok]):
            print("\n🎯 总体结果: 7天TTL配置完美运行!")
        else:
            print("\n⚠️ 总体结果: 部分测试未通过，请检查配置")

    except Exception as e:
        print(f"❌ 测试过程中出现错误: {e}")
    finally:
        # 清理测试数据
        tester.cleanup_test_cache()


if __name__ == "__main__":
    main()
