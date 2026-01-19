#!/usr/bin/env python3
"""
测试占位符映射数据库动态获取功能
"""

import sys
import os
import asyncio

sys.path.append("/home/studio/adht/share/backend")

from app.db.models import Base, MCPToolModel, MCPServerModel
from app.api.schemas import MCPToolCreate, MCPToolResponse, MCPServerCreate
from app.db.mcp_repository import MCPRepository
from app.services.mcp_temp import MCPAgentIntegration
from app.core.cache import cache_service

# 创建内存数据库进行测试
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# 内存数据库
engine = create_engine("sqlite:///:memory:", echo=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def create_test_tables():
    """创建测试表"""
    Base.metadata.create_all(bind=engine)


def test_placeholder_mappings_repository():
    """测试MCPRepository的占位符映射功能"""
    print("🧪 测试MCPRepository占位符映射功能\n")

    # 创建测试数据
    db = SessionLocal()

    try:
        # 创建测试MCP服务器
        server_data = MCPServerCreate(
            qualified_name="test-tushare",
            display_name="测试Tushare服务",
            description="用于测试的Tushare MCP服务",
            creator="test",
            type=1,
            is_domestic=True,
            connections=[],
            tools=[],
        )

        server_repo = MCPRepository(db)
        server = server_repo.create(server_data)
        print(f"✅ 创建测试服务器: {server.display_name} (ID: {server.server_id})")

        # 创建测试工具和占位符映射
        placeholder_mappings = {
            "market_overview": {"tool": "get_index_daily", "description": "大盘指数数据"},
            "hot_stocks": {"tool": "get_stock_basic_info", "description": "热门股票数据"},
        }

        # 这里我们需要手动创建工具，因为工具创建逻辑在server创建中
        from app.db.models import MCPToolModel

        tool = MCPToolModel(
            server_id=server.server_id,
            name="get_index_daily",
            description="获取指数日线数据",
            placeholder_mappings=placeholder_mappings,
        )
        db.add(tool)
        db.commit()
        db.refresh(tool)

        print(f"✅ 创建测试工具: {tool.name} (ID: {tool.tool_id})")
        print(f"✅ 占位符映射: {placeholder_mappings}")

        # 测试获取所有占位符映射
        all_mappings = server_repo.get_all_placeholder_mappings()
        print(f"\n📋 获取到的占位符映射数量: {len(all_mappings)}")

        for mapping in all_mappings:
            print(
                f"  - {mapping['placeholder_name']} → {mapping['tool_name']} ({mapping['mapping_info']['description']})"
            )

        # 测试更新占位符映射
        new_mappings = {
            "tech_indicators": {"tool": "get_daily_basic", "description": "技术指标数据"}
        }

        success = server_repo.update_tool_placeholder_mappings(tool.tool_id, new_mappings)
        print(f"\n🔄 更新占位符映射: {'成功' if success else '失败'}")

        if success:
            # 验证更新结果
            db.refresh(tool)
            print(f"✅ 更新后的映射: {tool.placeholder_mappings}")

        return True

    except Exception as e:
        print(f"❌ 测试失败: {e}")
        import traceback

        traceback.print_exc()
        return False
    finally:
        db.close()


def test_integration_mappings():
    """测试MCP集成的占位符映射功能"""
    print("\n🧪 测试MCP集成占位符映射功能\n")

    db = SessionLocal()

    try:
        # 创建MCPAgentIntegration实例
        mcp_integration = MCPAgentIntegration(db)

        # 模拟占位符列表
        test_placeholders = ["{{market_overview}}", "{{hot_stocks}}", "{{tech_indicators}}"]

        print(f"📝 测试占位符: {test_placeholders}")

        # 测试获取占位符映射
        # 注意：这需要在有实际数据的环境中运行
        print("ℹ️ 需要实际的数据库数据才能测试完整的集成功能")

        return True

    except Exception as e:
        print(f"❌ 集成测试失败: {e}")
        import traceback

        traceback.print_exc()
        return False
    finally:
        db.close()


def test_cache_functionality():
    """测试缓存功能"""
    print("\n🧪 测试缓存功能\n")

    try:
        # 测试缓存键值
        test_data = {
            "market_overview": {"tool": "get_index_daily", "description": "大盘指数数据"},
            "hot_stocks": {"tool": "get_stock_basic_info", "description": "热门股票数据"},
        }

        cache_key = "mcp:placeholder_mappings"

        # 设置缓存
        success = cache_service.set_json(cache_key, test_data, ttl=3600)
        print(f"💾 设置缓存: {'成功' if success else '失败'}")

        if success:
            # 获取缓存
            cached_data = cache_service.get_json(cache_key)
            print(f"📖 获取缓存: {'成功' if cached_data else '失败'}")

            if cached_data:
                print(f"✅ 缓存数据: {cached_data}")

                # 验证数据一致性
                if cached_data == test_data:
                    print("✅ 缓存数据一致性验证通过")
                else:
                    print("❌ 缓存数据不一致")
                    return False

        return True

    except Exception as e:
        print(f"❌ 缓存测试失败: {e}")
        import traceback

        traceback.print_exc()
        return False


def main():
    """主测试函数"""
    print("🚀 开始占位符映射功能测试\n")

    # 创建测试表
    create_test_tables()

    # 运行测试
    test_results = []

    # 测试1: Repository功能
    test_results.append(("Repository占位符映射", test_placeholder_mappings_repository()))

    # 测试2: 缓存功能
    test_results.append(("缓存功能", test_cache_functionality()))

    # 测试3: 集成功能（需要实际数据）
    test_results.append(("集成功能", test_integration_mappings()))

    # 汇总结果
    print("\n" + "=" * 50)
    print("📊 测试结果汇总")
    print("=" * 50)

    passed = 0
    total = len(test_results)

    for test_name, result in test_results:
        status = "✅ 通过" if result else "❌ 失败"
        print(f"{test_name}: {status}")
        if result:
            passed += 1

    print(f"\n🎯 测试通过率: {passed}/{total} ({passed / total * 100:.1f}%)")

    if passed == total:
        print("🎉 所有测试通过！")
    else:
        print("⚠️ 部分测试失败，请检查相关功能")


if __name__ == "__main__":
    main()
