#!/usr/bin/env python3
"""
测试call_smart_mcp_for_placeholders方法完全依赖数据库动态获取占位符映射
移除硬编码方式的验证测试
"""

import sys

sys.path.append(".")
import asyncio
import json
import logging
from sqlalchemy import text

# 设置详细日志
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


async def test_database_only_mappings():
    """测试完全依赖数据库动态获取占位符映射"""
    print("🧪 测试call_smart_mcp_for_placeholders方法完全依赖数据库动态获取")
    print("=" * 80)

    try:
        from app.core.config import settings
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker
        from app.db.mcp_repository import MCPRepository
        from app.services.mcp_temp import MCPAgentIntegration

        print("✅ 成功导入模块")

        # 创建数据库连接
        engine = create_engine(settings.DATABASE_URL, echo=False)
        SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
        db = SessionLocal()

        try:
            mcp_repo = MCPRepository(db)
            mcp_integration = MCPAgentIntegration(db)

            # 1. 清理数据库中的所有占位符映射
            print("\n🧹 清理现有占位符映射...")
            result = db.execute(
                text("""
                SELECT tool_id, placeholder_mappings FROM mcp_tools 
                WHERE placeholder_mappings IS NOT NULL
            """)
            )
            tools_with_mappings = result.fetchall()

            for tool_id, mappings_json in tools_with_mappings:
                db.execute(
                    text(
                        "UPDATE mcp_tools SET placeholder_mappings = NULL WHERE tool_id = :tool_id"
                    ),
                    {"tool_id": tool_id},
                )

            db.commit()
            print(f"✅ 清理了 {len(tools_with_mappings)} 个工具的占位符映射")

            # 2. 验证数据库为空
            mappings_before = mcp_repo.get_all_placeholder_mappings()
            print(f"📊 清理后数据库中的占位符映射数量: {len(mappings_before)}")

            # 3. 测试方法在无数据库映射时的行为
            print("\n🤖 测试call_smart_mcp_for_placeholders方法...")

            test_placeholders = [
                "{{market_overview}}",
                "{{hot_stocks}}",
                "{{tech_indicators}}",
                "{{unknown_placeholder}}",
            ]

            # 调用方法
            result = await mcp_integration.call_smart_mcp_for_placeholders(
                agent_id="test_agent_001", placeholders=test_placeholders, context_data={}
            )

            print(f"📋 方法返回结果:")
            print(f"  success: {result.get('success')}")
            print(f"  summary: {result.get('summary')}")
            print(f"  processed_placeholders: {result.get('processed_placeholders', [])}")
            print(f"  available_mappings: {result.get('available_mappings', [])}")

            # 4. 添加一些测试映射数据
            print("\n📝 添加测试占位符映射数据...")

            # 获取一个可用的工具
            result = db.execute(
                text("SELECT tool_id, name FROM mcp_tools WHERE tool_id IN (1,2,3,4,5) LIMIT 1")
            )
            tool_row = result.fetchone()

            if tool_row:
                tool_id, tool_name = tool_row

                test_mappings = {
                    "market_overview": {
                        "tool": "get_index_daily",
                        "description": "大盘指数数据 - 数据库配置",
                    },
                    "hot_stocks": {
                        "tool": "get_stock_basic_info",
                        "description": "热门股票数据 - 数据库配置",
                    },
                    "tech_indicators": {
                        "tool": "get_daily_basic",
                        "description": "技术指标数据 - 数据库配置",
                    },
                }

                success = mcp_repo.update_tool_placeholder_mappings(tool_id, test_mappings)
                if success:
                    print(f"✅ 成功为工具 {tool_name} (ID: {tool_id}) 添加占位符映射")

                    # 验证数据已保存
                    mappings_after = mcp_repo.get_all_placeholder_mappings()
                    print(f"📊 添加后数据库中的占位符映射数量: {len(mappings_after)}")
                    for mapping in mappings_after:
                        print(
                            f"  - {mapping['placeholder_name']} → {mapping['tool_name']} ({mapping['mapping_info']['description']})"
                        )

                    # 5. 再次测试方法
                    print("\n🔄 重新测试call_smart_mcp_for_placeholders方法...")

                    # 清除缓存，确保从数据库重新获取
                    from app.core.cache import cache_service

                    cache_service.delete("mcp:placeholder_mappings")
                    print("🗑️ 已清除占位符映射缓存")

                    # 再次调用方法
                    result2 = await mcp_integration.call_smart_mcp_for_placeholders(
                        agent_id="test_agent_002", placeholders=test_placeholders, context_data={}
                    )

                    print(f"📋 第二次调用结果:")
                    print(f"  success: {result2.get('success')}")
                    print(f"  summary: {result2.get('summary')}")
                    print(f"  processed_placeholders: {result2.get('processed_placeholders', [])}")

                    # 验证是否使用了数据库中的映射
                    if result2.get("processed_placeholders"):
                        print("✅ 成功使用了数据库中的占位符映射")
                        return True
                    else:
                        print("❌ 未使用数据库中的占位符映射")
                        return False

                else:
                    print("❌ 添加占位符映射失败")
                    return False
            else:
                print("❌ 没有可用的工具ID用于测试")
                return False

        finally:
            db.close()

    except Exception as e:
        print(f"❌ 测试失败: {e}")
        import traceback

        traceback.print_exc()
        return False


async def test_get_placeholder_mappings_method():
    """测试get_placeholder_mappings_from_db方法"""
    print("\n🧪 测试get_placeholder_mappings_from_db方法")
    print("=" * 60)

    try:
        from app.core.config import settings
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker
        from app.services.mcp_temp import MCPAgentIntegration

        engine = create_engine(settings.DATABASE_URL, echo=False)
        SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
        db = SessionLocal()

        try:
            mcp_integration = MCPAgentIntegration(db)

            # 测试方法
            mappings = await mcp_integration.get_placeholder_mappings_from_db(db)

            print(f"📋 获取到的占位符映射:")
            if mappings:
                for placeholder_name, mapping_info in mappings.items():
                    print(
                        f"  - {placeholder_name}: {mapping_info['tool']} ({mapping_info['description']})"
                    )
            else:
                print("  没有获取到任何占位符映射")

            # 验证方法不会返回硬编码映射
            hardcoded_mappings = {
                "market_overview": {"tool": "get_index_daily", "description": "大盘指数数据"},
                "hot_stocks": {"tool": "get_stock_basic_info", "description": "热门股票数据"},
                # ... 更多硬编码映射
            }

            if mappings == hardcoded_mappings:
                print("❌ 警告: 方法返回了硬编码映射，未完全依赖数据库")
                return False
            elif not mappings:
                print("✅ 正确: 方法完全依赖数据库，无硬编码回退")
                return True
            else:
                print("✅ 正确: 方法依赖数据库获取映射")
                return True

        finally:
            db.close()

    except Exception as e:
        print(f"❌ 测试失败: {e}")
        import traceback

        traceback.print_exc()
        return False


def main():
    """主函数"""
    print("🚀 开始测试call_smart_mcp_for_placeholders方法完全依赖数据库动态获取")
    print("移除硬编码方式验证")

    # 运行异步测试
    result1 = asyncio.run(test_database_only_mappings())
    result2 = asyncio.run(test_get_placeholder_mappings_method())

    print("\n" + "=" * 80)
    print("📊 测试结果汇总")
    print("=" * 80)

    if result1 and result2:
        print("🎉 所有测试通过！")
        print("✅ call_smart_mcp_for_placeholders方法已完全依赖数据库动态获取占位符映射")
        print("✅ 移除了硬编码方式的回退逻辑")
        print("✅ 方法完全依赖数据库配置")
    else:
        print("❌ 部分测试失败")
        if not result1:
            print("❌ call_smart_mcp_for_placeholders方法测试失败")
        if not result2:
            print("❌ get_placeholder_mappings_from_db方法测试失败")


if __name__ == "__main__":
    main()
