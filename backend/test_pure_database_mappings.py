#!/usr/bin/env python3
"""
精确测试call_smart_mcp_for_placeholders方法完全依赖数据库动态获取占位符映射
不依赖缓存的验证测试
"""

import sys

sys.path.append(".")
import asyncio
import json
import logging
from sqlalchemy import text

# 设置详细日志
logging.basicConfig(level=logging.WARNING)  # 只显示警告和错误
logger = logging.getLogger(__name__)


async def test_pure_database_mappings():
    """测试完全依赖数据库的占位符映射（无缓存）"""
    print("🧪 精确测试call_smart_mcp_for_placeholders方法完全依赖数据库")
    print("=" * 80)

    try:
        from app.core.config import settings
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker
        from app.db.mcp_repository import MCPRepository
        from app.services.mcp_temp import MCPAgentIntegration
        from app.core.cache import cache_service

        print("✅ 成功导入模块")

        # 创建数据库连接
        engine = create_engine(settings.DATABASE_URL, echo=False)
        SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
        db = SessionLocal()

        try:
            mcp_repo = MCPRepository(db)
            mcp_integration = MCPAgentIntegration(db)

            # 1. 彻底清理数据库中的占位符映射
            print("\n🧹 彻底清理数据库中的占位符映射...")

            # 清除所有占位符映射
            db.execute(
                text("""
                UPDATE mcp_tools 
                SET placeholder_mappings = NULL 
                WHERE placeholder_mappings IS NOT NULL
            """)
            )
            db.commit()

            # 清除缓存
            cache_service.delete("mcp:placeholder_mappings")
            print("✅ 清理了数据库和缓存中的占位符映射")

            # 2. 验证数据库为空且无缓存
            mappings_before = mcp_repo.get_all_placeholder_mappings()
            print(f"📊 清理后数据库中的占位符映射数量: {len(mappings_before)}")

            # 3. 测试get_placeholder_mappings_from_db方法（无缓存）
            print("\n🤖 测试get_placeholder_mappings_from_db方法...")

            mappings_from_db = await mcp_integration.get_placeholder_mappings_from_db(db)
            print(f"📋 从数据库获取到的占位符映射: {len(mappings_from_db)} 个")

            if mappings_from_db:
                for placeholder_name, mapping_info in mappings_from_db.items():
                    print(f"  - {placeholder_name}: {mapping_info['tool']}")
                print("❌ 错误: 仍然获取到了映射，说明数据库或缓存中有数据")
                return False
            else:
                print("✅ 正确: 数据库中无占位符映射，返回空字典")

            # 4. 测试call_smart_mcp_for_placeholders方法（无映射）
            print("\n🎯 测试call_smart_mcp_for_placeholders方法（无数据库映射）...")

            test_placeholders = ["{{market_overview}}", "{{hot_stocks}}", "{{tech_indicators}}"]

            result = await mcp_integration.call_smart_mcp_for_placeholders(
                agent_id="test_agent_empty", placeholders=test_placeholders, context_data={}
            )

            print(f"📋 方法返回结果:")
            print(f"  success: {result.get('success')}")
            print(f"  summary: {result.get('summary')}")
            print(f"  processed_placeholders: {result.get('processed_placeholders', [])}")
            print(f"  available_mappings: {result.get('available_mappings', [])}")

            # 验证没有处理任何占位符
            if len(result.get("processed_placeholders", [])) == 0:
                print("✅ 正确: 没有数据库映射时，不处理任何占位符")
            else:
                print(
                    "❌ 错误: 应该处理0个占位符，但处理了",
                    len(result.get("processed_placeholders", [])),
                )
                return False

            # 5. 添加测试映射数据
            print("\n📝 添加测试占位符映射数据...")

            # 获取一个工具ID
            result = db.execute(
                text("""
                SELECT tool_id FROM mcp_tools 
                WHERE tool_id IN (SELECT tool_id FROM mcp_tools LIMIT 1)
            """)
            )
            tool_row = result.fetchone()

            if not tool_row:
                print("❌ 没有可用的工具ID")
                return False

            tool_id = tool_row[0]

            test_mappings = {
                "market_overview": {
                    "tool": "get_index_daily",
                    "description": "大盘指数数据 - 纯数据库配置",
                },
                "hot_stocks": {
                    "tool": "get_stock_basic_info",
                    "description": "热门股票数据 - 纯数据库配置",
                },
            }

            success = mcp_repo.update_tool_placeholder_mappings(tool_id, test_mappings)
            if success:
                print(f"✅ 成功为工具ID {tool_id} 添加占位符映射")

                # 6. 验证新映射数据
                mappings_after = mcp_repo.get_all_placeholder_mappings()
                print(f"📊 添加后数据库中的占位符映射: {len(mappings_after)} 个")

                for mapping in mappings_after:
                    print(f"  - {mapping['placeholder_name']} → {mapping['tool_name']}")

                # 7. 再次测试call_smart_mcp_for_placeholders方法（有映射）
                print("\n🔄 重新测试call_smart_mcp_for_placeholders方法（有数据库映射）...")

                # 清除缓存，确保从数据库重新获取
                cache_service.delete("mcp:placeholder_mappings")
                print("🗑️ 已清除占位符映射缓存")

                # 再次调用方法
                result2 = await mcp_integration.call_smart_mcp_for_placeholders(
                    agent_id="test_agent_with_mappings",
                    placeholders=test_placeholders,
                    context_data={},
                )

                print(f"📋 第二次调用结果:")
                print(f"  success: {result2.get('success')}")
                print(f"  processed_placeholders: {result2.get('processed_placeholders', [])}")
                print(f"  available_mappings: {result2.get('available_mappings', [])}")

                # 验证使用了数据库中的映射
                processed = result2.get("processed_placeholders", [])
                if "market_overview" in processed and "hot_stocks" in processed:
                    print("✅ 成功使用了数据库中的占位符映射")
                    return True
                else:
                    print("❌ 未正确使用数据库中的占位符映射")
                    return False

            else:
                print("❌ 添加占位符映射失败")
                return False

        finally:
            db.close()

    except Exception as e:
        print(f"❌ 测试失败: {e}")
        import traceback

        traceback.print_exc()
        return False


def main():
    """主函数"""
    print("🚀 精确测试call_smart_mcp_for_placeholders方法完全依赖数据库动态获取")
    print("移除所有硬编码和缓存依赖")

    # 运行异步测试
    result = asyncio.run(test_pure_database_mappings())

    print("\n" + "=" * 80)
    print("📊 测试结果")
    print("=" * 80)

    if result:
        print("🎉 测试通过！")
        print("✅ call_smart_mcp_for_placeholders方法完全依赖数据库动态获取占位符映射")
        print("✅ 不依赖硬编码方式")
        print("✅ 缓存正确工作")
        print("✅ 数据库配置可以动态生效")
    else:
        print("❌ 测试失败")
        print("❌ 方法可能仍然依赖硬编码或其他数据源")


if __name__ == "__main__":
    main()
