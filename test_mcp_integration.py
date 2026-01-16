#!/usr/bin/env python3
"""
测试MCP集成是否正常工作
"""

import sys
import os
import asyncio
import logging
from datetime import datetime, timezone, timedelta

# 添加项目路径
sys.path.insert(0, "/home/studio/adht/share/backend")

# 配置日志
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


async def test_mcp_integration():
    """测试MCP集成功能"""
    try:
        # 直接导入并测试MCP集成
        from app.services.mcp_temp import MCPAgentIntegration
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker
        from app.core.config import settings

        # 创建数据库连接
        database_url = f"mysql+pymysql://{settings.mysql_user}:{settings.mysql_password}@{settings.mysql_host}:{settings.mysql_port}/{settings.mysql_database}"
        engine = create_engine(database_url)
        SessionLocal = sessionmaker(bind=engine)
        db = SessionLocal()

        logger.info("✅ 数据库连接成功")

        # 创建MCP集成对象
        mcp_integration = MCPAgentIntegration(db)
        logger.info("✅ MCPAgentIntegration创建成功")

        # 测试MCP工具调用
        logger.info("🚀 开始测试MCP工具调用...")

        # 模拟Agent上下文数据
        context_data = {
            "cash": "20000.00",
            "positions": [],
            "total_assets": "20000.00",
            "return_rate": "0.00",
        }

        # 调用MCP工具
        mcp_results = await mcp_integration.call_mcp_tools_for_agent(
            agent_id="test-agent",
            agent_type="trading",
            context_data=context_data,
        )

        if mcp_results:
            logger.info("✅ MCP工具调用成功")
            call_summary = mcp_results.get("call_summary", {})
            if call_summary:
                logger.info(
                    f"📊 MCP调用统计 - "
                    f"服务器: {call_summary.get('total_servers', 0)}, "
                    f"成功: {call_summary.get('successful_calls', 0)}, "
                    f"失败: {call_summary.get('failed_calls', 0)}, "
                    f"耗时: {call_summary.get('total_duration_ms', 0)}ms"
                )

            # 格式化结果为Agent可读文本
            formatted_results = mcp_integration.format_mcp_results_for_agent(
                mcp_results
            )
            if formatted_results:
                logger.info(f"✅ MCP结果格式化成功，数据长度: {len(formatted_results)}")
                logger.info("📄 MCP结果预览（前200字符）:")
                logger.info(
                    formatted_results[:200] + "..."
                    if len(formatted_results) > 200
                    else formatted_results
                )
        else:
            logger.warning("⚠️ MCP工具调用返回空结果")

        db.close()
        logger.info("🎉 MCP集成测试完成")

    except Exception as e:
        logger.error(f"❌ MCP集成测试失败: {e}")
        import traceback

        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(test_mcp_integration())
