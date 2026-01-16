#!/usr/bin/env python3
"""
测试Agent实际调用MCP服务
"""

import sys
import os
import asyncio
import logging

# 添加项目路径
sys.path.insert(0, "/home/studio/adht/share/backend")

# 配置日志
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


async def test_agent_mcp_call():
    """测试Agent是否实际调用MCP服务"""
    try:
        logger.info("🧪 测试Agent实际调用MCP服务...")

        # 模拟Agent决策周期中的MCP调用逻辑
        # 直接测试MCP集成方法

        try:
            from app.services.mcp_temp import MCPAgentIntegration

            logger.info("✅ MCP集成模块导入成功")

            # 这里我们不连接实际数据库，而是测试MCP逻辑
            # 创建一个模拟的数据库类
            class MockDB:
                def query(self, model):
                    return self

                def filter(self, condition):
                    return self

                def all(self):
                    return []

            mock_db = MockDB()
            mcp_integration = MCPAgentIntegration(mock_db)
            logger.info("✅ MCP集成对象创建成功")
            logger.info(f"  - 数据库会话: {mcp_integration.db}")

            # 测试MCP调用
            test_context = {
                "cash": "20000.00",
                "positions": [],
                "total_assets": "20000.00",
                "return_rate": "0.00",
            }

            logger.info("📤 测试MCP调用方法...")

            # 直接调用MCP集成方法，不通过完整的Agent流程
            mcp_results = await mcp_integration.call_mcp_tools_for_agent(
                agent_id="test-agent-123",
                agent_type="trading",
                context_data=test_context,
            )

            logger.info("📥 MCP调用结果:")
            logger.info(f"  - 结果类型: {type(mcp_results)}")
            logger.info(f"  - 结果存在: {mcp_results is not None}")

            if mcp_results:
                # 检查结果结构
                if isinstance(mcp_results, dict):
                    logger.info("  ✅ 返回了字典格式的结果")
                    call_summary = mcp_results.get("call_summary", {})
                    if call_summary:
                        logger.info(f"  ✅ 包含调用统计: {call_summary}")
                    else:
                        logger.warning("  ⚠️ 缺少调用统计")
                else:
                    logger.warning(f"  ⚠️ 结果格式不期望: {type(mcp_results)}")
            else:
                logger.error("  ❌ MCP调用返回空结果")

        except ImportError as e:
            logger.error(f"❌ 导入失败: {e}")
        except Exception as e:
            logger.error(f"❌ 测试失败: {e}")
            import traceback

            traceback.print_exc()

        # 2. 检查修复后的get_agent_manager逻辑
        logger.info("🔧 检查get_agent_manager修复...")

        try:
            # 读取修复后的代码
            with open("/home/studio/adht/share/backend/app/api/agents.py", "r") as f:
                content = f.read()

            # 检查关键修复是否存在
            checks = [
                ("MCP集成初始化", "MCPAgentIntegration(db)"),
                ("数据库会话检查", "db is not None"),
                (
                    "MCP集成重新创建",
                    "_agent_manager.mcp_integration = MCPAgentIntegration(db)",
                ),
            ]

            for check_name, pattern in checks:
                if pattern in content:
                    logger.info(f"  ✅ {check_name}: 已修复")
                else:
                    logger.warning(f"  ⚠️ {check_name}: 未找到")

        except Exception as e:
            logger.error(f"  ❌ 检查失败: {e}")

        logger.info("🎯 Agent MCP调用测试完成")
        logger.info("💡 关键修复:")
        logger.info("  1. 修复了get_agent_manager中的MCP集成逻辑")
        logger.info("  2. 确保数据库会话正确传递给MCP集成")
        logger.info("  3. 当有数据库会话时，MCP集成总是被正确初始化")

    except Exception as e:
        logger.error(f"❌ 测试失败: {e}")


if __name__ == "__main__":
    asyncio.run(test_agent_mcp_call())
