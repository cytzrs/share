#!/usr/bin/env python3
"""
简单MCP集成测试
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


async def test_mcp_simple():
    """简单测试MCP集成"""
    try:
        logger.info("🚀 开始简单MCP集成测试")

        # 1. 检查MCP集成文件是否存在
        mcp_file = "/home/studio/adht/share/backend/app/services/mcp_temp.py"
        if os.path.exists(mcp_file):
            logger.info("✅ MCP集成文件存在")
        else:
            logger.error("❌ MCP集成文件不存在")
            return

        # 2. 检查agent_manager.py中的MCP集成代码
        agent_manager_file = "/home/studio/adht/share/backend/app/ai/agent_manager.py"
        with open(agent_manager_file, "r") as f:
            content = f.read()

        # 检查关键代码是否存在
        checks = [
            (
                "MCPAgentIntegration 导入",
                "from app.services.mcp_temp import MCPAgentIntegration",
            ),
            ("MCP初始化", "self.mcp_integration = MCPAgentIntegration(db)"),
            ("MCP调用", "call_mcp_tools_for_agent"),
            ("MCP结果格式化", "format_mcp_results_for_agent"),
            ("MCP结果添加到上下文", "mcp_integration_results=mcp_integration_results"),
            ("MCP错误处理", "MCP集成调用失败"),
        ]

        for check_name, check_code in checks:
            if check_code in content:
                logger.info(f"✅ {check_name}: 存在")
            else:
                logger.error(f"❌ {check_name}: 不存在")

        # 3. 尝试导入MCP集成模块
        try:
            from app.services.mcp_temp import MCPAgentIntegration

            logger.info("✅ MCP集成模块导入成功")
        except Exception as e:
            logger.error(f"❌ MCP集成模块导入失败: {e}")
            return

        # 4. 检查PromptContext是否支持mcp_integration_results
        try:
            from app.models.entities import PromptContext

            logger.info("✅ PromptContext导入成功")

            # 检查是否有mcp_integration_results字段
            if hasattr(PromptContext, "__annotations__"):
                annotations = PromptContext.__annotations__
                if "mcp_integration_results" in annotations:
                    logger.info("✅ PromptContext支持mcp_integration_results字段")
                else:
                    logger.warning("⚠️ PromptContext不支持mcp_integration_results字段")
        except Exception as e:
            logger.warning(f"⚠️ PromptContext检查失败: {e}")

        # 5. 检查默认提示词是否包含MCP逻辑
        default_prompt_checks = [
            "mcp_integration_results",
            "MCP集成数据（真实市场数据）",
            "tushare获取的真实市场数据",
        ]

        prompt_integration_found = False
        for check in default_prompt_checks:
            if check in content:
                logger.info(f"✅ 提示词包含MCP逻辑: {check}")
                prompt_integration_found = True

        if not prompt_integration_found:
            logger.warning("⚠️ 提示词中没有找到MCP相关逻辑")

        logger.info("🎉 MCP集成部署检查完成")

    except Exception as e:
        logger.error(f"❌ MCP集成测试失败: {e}")
        import traceback

        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(test_mcp_simple())
