#!/usr/bin/env python3
"""
深度诊断Agent MCP调用流程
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


async def diagnose_mcp_call_flow():
    """深度诊断MCP调用流程"""
    try:
        logger.info("🔍 深度诊断Agent MCP调用流程...")

        # 1. 检查MCP集成的条件判断逻辑
        logger.info("📋 检查MCP集成的初始化条件...")

        # 模拟检查agent_manager.py中的MCP调用逻辑
        with open("/home/studio/adht/share/backend/app/ai/agent_manager.py", "r") as f:
            content = f.read()

        # 找到MCP调用的关键代码段
        mcp_call_start = content.find("# 【关键】调用MCP集成获取真实市场数据")
        if mcp_call_start != -1:
            mcp_call_section = content[mcp_call_start : mcp_call_start + 1000]
            logger.info("📄 MCP调用逻辑代码:")
            lines = mcp_call_section.split("\n")[:15]  # 前15行
            for i, line in enumerate(lines, 1):
                logger.info(f"    {i:2d}: {line}")

        # 检查条件判断
        if "if self.mcp_integration:" in content:
            logger.info("✅ 找到MCP集成条件判断")
        else:
            logger.error("❌ 未找到MCP集成条件判断")

        # 2. 检查数据库会话和MCP初始化
        logger.info("📋 检查数据库会话和MCP初始化...")

        # 检查get_agent_manager逻辑
        with open("/home/studio/adht/share/backend/app/api/agents.py", "r") as f:
            agents_content = f.read()

        # 找到get_agent_manager函数
        get_manager_start = agents_content.find("def get_agent_manager")
        get_manager_end = agents_content.find("def ", get_manager_start + 1)
        if get_manager_end == -1:
            get_manager_end = len(agents_content)
        get_manager_section = agents_content[get_manager_start:get_manager_end]

        logger.info("📄 get_agent_manager函数:")
        lines = get_manager_section.split("\n")
        for i, line in enumerate(lines, 1):
            if line.strip():
                logger.info(f"    {i:2d}: {line}")

        # 3. 检查MCP服务配置
        logger.info("📋 检查MCP服务配置...")

        with open("/home/studio/adht/share/backend/app/services/mcp_temp.py", "r") as f:
            mcp_content = f.read()

        # 检查数据库查询逻辑
        if (
            "MCPServerModel" in mcp_content
            and "filter(MCPServerModel.is_enabled == 1)" in mcp_content
        ):
            logger.info("✅ 找到MCP服务器查询逻辑")

            # 检查具体查询代码
            query_lines = []
            lines = mcp_content.split("\n")
            for i, line in enumerate(lines):
                if "MCPServerModel" in line and "is_enabled" in line:
                    query_lines.append((i + 1, line.strip()))

            if query_lines:
                logger.info("📄 MCP服务器查询代码:")
                for line_num, line in query_lines[:3]:  # 显示前3个匹配行
                    logger.info(f"    Line {line_num}: {line}")
        else:
            logger.error("❌ 未找到MCP服务器查询逻辑")

        # 4. 检查MCP工具调用逻辑
        logger.info("📋 检查MCP工具调用逻辑...")

        if "_call_single_tool" in mcp_content:
            logger.info("✅ 找到MCP工具调用方法")

            # 检查工具调用的HTTP请求部分
            if "httpx.AsyncClient" in mcp_content:
                logger.info("✅ 找到HTTP客户端调用")

                # 查找实际的HTTP请求代码
                httpx_lines = []
                lines = mcp_content.split("\n")
                for i, line in enumerate(lines):
                    if "await client.post" in line:
                        httpx_lines.append((i + 1, line.strip()))

                if httpx_lines:
                    logger.info("📄 HTTP请求代码:")
                    for line_num, line in httpx_lines:
                        logger.info(f"    Line {line_num}: {line}")
            else:
                logger.error("❌ 未找到HTTP客户端调用")
        else:
            logger.error("❌ 未找到MCP工具调用方法")

        # 5. 模拟Agent决策周期流程
        logger.info("📋 模拟Agent决策周期流程...")

        # 创建模拟的数据库和MCP集成
        class MockDB:
            def query(self, model):
                return self

            def filter(self, condition):
                return self

            def all(self):
                # 模拟返回空的MCP服务器列表
                return []

        try:
            # 尝试创建MCP集成对象
            from app.services.mcp_temp import MCPAgentIntegration

            mock_db = MockDB()
            mcp_integration = MCPAgentIntegration(mock_db)
            logger.info("✅ MCP集成对象创建成功")

            # 测试MCP调用
            test_context = {
                "cash": "20000.00",
                "positions": [],
                "total_assets": "20000.00",
                "return_rate": "0.00",
            }

            logger.info("📤 测试MCP工具调用...")

            # 模拟MCP调用流程
            result = await mcp_integration.call_mcp_tools_for_agent(
                agent_id="test-agent", agent_type="trading", context_data=test_context
            )

            logger.info(f"📥 MCP调用结果: {result}")

        except Exception as e:
            logger.error(f"❌ MCP调用测试失败: {e}")
            import traceback

            traceback.print_exc()

        # 6. 检查可能阻止MCP调用的因素
        logger.info("📋 分析阻止MCP调用的可能因素...")

        blocking_factors = []

        # 检查MCP集成是否被初始化
        if "self.mcp_integration = MCPAgentIntegration(db)" not in agents_content:
            blocking_factors.append("❌ get_agent_manager中MCP集成初始化逻辑缺失")
        else:
            blocking_factors.append("✅ get_agent_manager中MCP集成初始化逻辑存在")

        # 检查数据库会话传递
        db_pass_count = agents_content.count("get_agent_manager(db=db)")
        if db_pass_count < 2:
            blocking_factors.append(f"❌ 数据库会话传递次数不足: {db_pass_count}")
        else:
            blocking_factors.append(f"✅ 数据库会话传递次数: {db_pass_count}")

        # 检查MCP调用条件
        if "if self.mcp_integration:" not in content:
            blocking_factors.append("❌ MCP调用条件判断缺失")
        else:
            blocking_factors.append("✅ MCP调用条件判断存在")

        # 检查HTTP客户端
        if "httpx.AsyncClient" not in mcp_content:
            blocking_factors.append("❌ HTTP客户端代码缺失")
        else:
            blocking_factors.append("✅ HTTP客户端代码存在")

        logger.info("🔍 阻塞因素分析:")
        for factor in blocking_factors:
            logger.info(f"  {factor}")

        # 7. 提供调试建议
        logger.info("💡 调试建议:")
        logger.info("  1. 检查Agent是否真的在执行决策周期")
        logger.info("  2. 验证数据库连接和MCP服务器配置")
        logger.info("  3. 添加更多调试日志到MCP调用代码")
        logger.info("  4. 检查Agent状态是否为ACTIVE")
        logger.info("  5. 验证数据库中是否有启用的MCP服务器")

        logger.info("🎯 诊断完成")

    except Exception as e:
        logger.error(f"❌ 诊断失败: {e}")
        import traceback

        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(diagnose_mcp_call_flow())
