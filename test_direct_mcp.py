#!/usr/bin/env python3
"""
直接测试MCP集成是否工作
"""

import asyncio
import sys
import os
from datetime import datetime

# 添加backend路径
sys.path.insert(0, "/home/studio/adht/share/backend")

from app.services.mcp_temp import MCPAgentIntegration
from app.db.session import SessionLocal


async def test_mcp_directly():
    """直接测试MCP集成"""
    print("🧪 直接测试MCP集成...")

    db = SessionLocal()

    try:
        # 创建MCP集成实例
        mcp_integration = MCPAgentIntegration(db)
        print("✅ MCP集成实例创建成功")

        # 测试占位符
        test_placeholders = ["{{market_overview}}", "{{hot_stocks}}"]
        test_context = {
            "cash": "20000",
            "positions": [],
            "total_assets": "20000",
            "return_rate": "0",
        }

        print(f"📋 测试占位符: {test_placeholders}")
        print(f"📋 测试上下文: {test_context}")

        # 调用智能MCP
        result = await mcp_integration.call_smart_mcp_for_placeholders(
            agent_id="test-agent",
            placeholders=test_placeholders,
            context_data=test_context,
        )

        print(f"\n📊 MCP调用结果:")
        print(f"   成功: {result.get('success', False)}")
        print(f"   数据: {result.get('data', {})}")
        print(f"   总结: {result.get('summary', {})}")

        if result.get("error_message"):
            print(f"   错误: {result['error_message']}")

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
    asyncio.run(test_mcp_directly())
