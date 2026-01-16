#!/usr/bin/env python3
"""
诊断为什么Agent没有实际调用MCP服务
"""

import sys
import os
import asyncio
import logging

# 添加项目路径
sys.path.insert(0, "/home/studio/adht/share/backend")

# 配置详细日志
logging.basicConfig(
    level=logging.DEBUG, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


async def diagnose_mcp_integration():
    """诊断MCP集成问题"""
    try:
        logger.info("🔍 开始诊断MCP集成问题...")

        # 1. 检查ModelAgentManager的MCP集成状态
        from app.ai.agent_manager import ModelAgentManager
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker
        from app.core.config import settings

        # 创建数据库连接
        database_url = f"mysql+pymysql://{settings.mysql_user}:{settings.mysql_password}@{settings.mysql_host}:{settings.mysql_port}/{settings.mysql_database}"
        engine = create_engine(database_url)
        SessionLocal = sessionmaker(bind=engine)
        db = SessionLocal()

        logger.info("✅ 数据库连接成功")

        # 测试ModelAgentManager初始化
        manager = ModelAgentManager(db=db)
        logger.info(f"📊 ModelAgentManager初始化完成")
        logger.info(f"  - MCP集成对象: {manager.mcp_integration}")
        logger.info(f"  - 数据库会话: {manager.db}")

        # 2. 检查MCP集成对象的具体状态
        if manager.mcp_integration:
            mcp = manager.mcp_integration
            logger.info("🔧 MCP集成对象状态:")
            logger.info(f"  - 对象类型: {type(mcp)}")
            logger.info(f"  - 数据库会话: {mcp.db}")

            # 3. 检查数据库中的MCP配置
            from app.db.models import MCPServerModel, MCPConnectionModel, MCPToolModel

            servers = (
                db.query(MCPServerModel).filter(MCPServerModel.is_enabled == 1).all()
            )
            logger.info(f"📡 启用的MCP服务器数量: {len(servers)}")

            for server in servers:
                connections = (
                    db.query(MCPConnectionModel)
                    .filter(MCPConnectionModel.server_id == server.server_id)
                    .all()
                )
                tools = (
                    db.query(MCPToolModel)
                    .filter(MCPToolModel.server_id == server.server_id)
                    .all()
                )
                logger.info(
                    f"  - 服务器: {server.display_name} (ID: {server.server_id})"
                )
                logger.info(f"    连接数: {len(connections)}")
                logger.info(f"    工具数: {len(tools)}")

                if connections:
                    conn = connections[0]
                    logger.info(f"    连接类型: {conn.connection_type}")
                    logger.info(f"    连接地址: {conn.command}")

                # 显示前3个工具
                for tool in tools[:3]:
                    logger.info(f"    工具: {tool.name} - {tool.description}")

            # 4. 模拟Agent决策周期调用MCP
            logger.info("🚀 测试MCP集成调用...")

            # 获取第一个活跃Agent进行测试
            from app.models.entities import ModelAgent
            from app.models.enums import AgentStatus

            active_agents = (
                db.query(ModelAgent)
                .filter(ModelAgent.status == AgentStatus.ACTIVE)
                .limit(1)
                .all()
            )

            if not active_agents:
                logger.warning("⚠️ 没有找到活跃的Agent进行测试")
            else:
                agent = active_agents[0]
                logger.info(f"✅ 找到测试Agent: {agent.name} ({agent.agent_id})")

                # 测试MCP调用
                try:
                    test_context = {
                        "cash": "20000.00",
                        "positions": [],
                        "total_assets": "20000.00",
                        "return_rate": "0.00",
                    }

                    logger.info("📤 调用MCP集成方法...")
                    mcp_results = (
                        await manager.mcp_integration.call_mcp_tools_for_agent(
                            agent_id=agent.agent_id,
                            agent_type="trading",
                            context_data=test_context,
                        )
                    )

                    logger.info("📥 MCP调用结果:")
                    logger.info(f"  - 结果类型: {type(mcp_results)}")
                    logger.info(f"  - 结果内容: {mcp_results}")

                    if mcp_results:
                        call_summary = mcp_results.get("call_summary", {})
                        if call_summary:
                            logger.info(f"  - 调用统计: {call_summary}")
                        else:
                            logger.warning("  ⚠️ 缺少调用统计信息")
                    else:
                        logger.error("  ❌ MCP调用返回空结果")

                except Exception as mcp_e:
                    logger.error(f"❌ MCP调用异常: {mcp_e}")
                    import traceback

                    traceback.print_exc()
        else:
            logger.error("❌ MCP集成对象为None！")
            logger.error("💡 可能的原因:")
            logger.error("  1. MCPAgentIntegration初始化失败")
            logger.error("  2. 数据库中没有配置的MCP服务器")
            logger.error("  3. 会话传递问题")

        db.close()
        logger.info("🎯 诊断完成")

    except Exception as e:
        logger.error(f"❌ 诊断过程失败: {e}")
        import traceback

        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(diagnose_mcp_integration())
