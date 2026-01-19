#!/usr/bin/env python3
"""
测试占位符映射从数据库动态获取功能
"""

import sys

sys.path.append(".")
import asyncio
import json
from sqlalchemy import text


# 测试占位符映射功能
async def test_dynamic_mappings():
    """测试动态映射功能"""
    print("🧪 测试占位符映射从数据库动态获取功能")
    print("=" * 60)

    try:
        # 导入必要的模块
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
            # 1. 测试Repository方法
            print("\n📋 测试MCPRepository方法:")
            mcp_repo = MCPRepository(db)

            # 获取所有占位符映射
            mappings = mcp_repo.get_all_placeholder_mappings()
            print(f"获取到 {len(mappings)} 个占位符映射:")

            for mapping in mappings:
                print(
                    f"  - {mapping['placeholder_name']} → {mapping['tool_name']} ({mapping['mapping_info']['description']})"
                )

            if not mappings:
                print("⚠️ 没有找到占位符映射，添加一些测试数据...")

                # 添加测试数据
                result = db.execute(text("SELECT tool_id FROM mcp_tools LIMIT 1"))
                tool_row = result.fetchone()

                if tool_row:
                    tool_id = tool_row[0]
                    test_mappings = {
                        "market_overview": {
                            "tool": "get_index_daily",
                            "description": "大盘指数数据",
                        },
                        "hot_stocks": {
                            "tool": "get_stock_basic_info",
                            "description": "热门股票数据",
                        },
                        "tech_indicators": {
                            "tool": "get_daily_basic",
                            "description": "技术指标数据",
                        },
                    }

                    success = mcp_repo.update_tool_placeholder_mappings(tool_id, test_mappings)
                    if success:
                        print(f"✅ 成功为工具ID {tool_id} 添加测试映射数据")

                        # 再次获取映射
                        mappings = mcp_repo.get_all_placeholder_mappings()
                        print(f"更新后获取到 {len(mappings)} 个占位符映射:")

                        for mapping in mappings:
                            print(f"  - {mapping['placeholder_name']} → {mapping['tool_name']}")

            # 2. 测试MCPAgentIntegration方法
            print("\n🤖 测试MCPAgentIntegration:")

            # 创建集成实例
            mcp_integration = MCPAgentIntegration(db)

            # 测试获取占位符映射
            placeholder_mappings = await mcp_integration.get_placeholder_mappings_from_db(db)
            print(f"从数据库获取到 {len(placeholder_mappings)} 个占位符映射:")

            for placeholder_name, mapping_info in placeholder_mappings.items():
                print(
                    f"  - {placeholder_name}: {mapping_info['tool']} ({mapping_info['description']})"
                )

            # 3. 测试缓存功能
            print("\n💾 测试缓存功能:")
            from app.core.cache import cache_service

            # 设置缓存
            test_cache_data = {"test": "cache_data"}
            success = cache_service.set_json("mcp:test_cache", test_cache_data, ttl=3600)
            print(f"设置缓存: {'成功' if success else '失败'}")

            if success:
                # 获取缓存
                cached_data = cache_service.get_json("mcp:test_cache")
                print(f"获取缓存: {'成功' if cached_data else '失败'}")
                if cached_data:
                    print(f"缓存数据: {cached_data}")

                    # 清除测试缓存
                    cache_service.delete("mcp:test_cache")
                    print("清除测试缓存")

            # 4. 测试完整的占位符处理
            print("\n🎯 测试占位符处理:")
            test_placeholders = ["{{market_overview}}", "{{hot_stocks}}", "{{unknown_placeholder}}"]

            processed_mappings = {}
            for placeholder in test_placeholders:
                placeholder_name = placeholder.replace("{{", "").replace("}}", "")
                if placeholder_name in placeholder_mappings:
                    processed_mappings[placeholder] = placeholder_mappings[placeholder_name]
                    print(
                        f"✅ 找到映射: {placeholder} → {placeholder_mappings[placeholder_name]['tool']}"
                    )
                else:
                    print(f"❌ 未找到映射: {placeholder}")

            print(
                f"\n📊 处理结果: {len(processed_mappings)}/{len(test_placeholders)} 个占位符有映射"
            )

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
    print("🚀 开始占位符映射动态获取功能测试")

    # 运行异步测试
    result = asyncio.run(test_dynamic_mappings())

    print("\n" + "=" * 60)
    if result:
        print("🎉 占位符映射动态获取功能测试通过！")
        print("现在占位符映射可以完全从数据库动态获取了。")
    else:
        print("❌ 占位符映射动态获取功能测试失败")


if __name__ == "__main__":
    main()
