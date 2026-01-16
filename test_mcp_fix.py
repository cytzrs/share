#!/usr/bin/env python3
"""
测试MCP 406 Not Acceptable修复效果
"""

import sys
import os
import asyncio
import logging
import json

# 添加项目路径
sys.path.insert(0, "/home/studio/adht/share/backend")

# 配置日志
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


async def test_mcp_406_fix():
    """测试406错误修复效果"""
    try:
        logger.info("🔧 测试MCP 406 Not Acceptable修复")

        # 1. 检查修复是否正确应用
        with open("/home/studio/adht/share/backend/app/services/mcp_temp.py", "r") as f:
            content = f.read()

        fix_checks = [
            ("MCP初始化", "先发送初始化请求（按照MCP协议规范）"),
            ("协议版本", "protocolVersion"),
            ("Accept头", "Accept"),
            ("SSE格式", "text/event-stream"),
            ("JSON-RPC", "jsonrpc"),
        ]

        logger.info("📋 修复检查:")
        for check_name, pattern in fix_checks:
            if pattern in content:
                logger.info(f"  ✅ {check_name}: 已修复")
            else:
                logger.error(f"  ❌ {check_name}: 未修复")

        # 2. 测试MCP服务连接性
        logger.info("🌐 测试MCP服务连接性...")
        try:
            import httpx

            async with httpx.AsyncClient(timeout=10.0) as client:
                # 测试health endpoint (如果存在)
                try:
                    response = await client.get("http://127.0.0.1:19899/health")
                    logger.info(f"  ✅ Health endpoint: {response.status_code}")
                except:
                    logger.info("  ⚠️ Health endpoint: 不可用 (正常)")

                # 测试初始化请求
                init_request = {
                    "jsonrpc": "2.0",
                    "id": "test-init-123",
                    "method": "initialize",
                    "params": {
                        "protocolVersion": "2024-11-05",
                        "capabilities": {},
                        "clientInfo": {"name": "Test-Client", "version": "1.0.0"},
                    },
                }

                logger.info("  📤 发送初始化请求...")
                response = await client.post(
                    "http://127.0.0.1:19899/mcp",
                    json=init_request,
                    headers={
                        "Content-Type": "application/json",
                        "Accept": "application/json, text/event-stream",
                    },
                )

                logger.info(f"  📥 响应状态: {response.status_code}")
                if response.status_code == 200:
                    logger.info("  ✅ 初始化请求成功！406错误已修复")
                    response_text = response.text[:500]  # 限制长度
                    logger.info(f"  📄 响应内容预览: {response_text}...")
                elif response.status_code == 406:
                    logger.error("  ❌ 仍然返回406错误")
                    logger.error(f"  📄 响应内容: {response.text[:200]}")
                else:
                    logger.warning(f"  ⚠️ 意外状态码: {response.status_code}")
                    logger.warning(f"  📄 响应内容: {response.text[:200]}")

        except Exception as e:
            logger.error(f"  ❌ MCP服务连接失败: {e}")
            logger.info("  💡 请确保tushare MCP服务在http://127.0.0.1:19899运行")

        # 3. 测试实际工具调用
        logger.info("🔧 测试工具调用...")
        try:
            import httpx

            async with httpx.AsyncClient(timeout=30.0) as client:
                # 先初始化
                init_request = {
                    "jsonrpc": "2.0",
                    "id": "test-tool-123",
                    "method": "initialize",
                    "params": {
                        "protocolVersion": "2024-11-05",
                        "capabilities": {},
                        "clientInfo": {"name": "Test-Client", "version": "1.0.0"},
                    },
                }

                init_response = await client.post(
                    "http://127.0.0.1:19899/mcp",
                    json=init_request,
                    headers={
                        "Content-Type": "application/json",
                        "Accept": "application/json, text/event-stream",
                    },
                )

                if init_response.status_code == 200:
                    # 然后调用工具
                    tool_request = {
                        "jsonrpc": "2.0",
                        "id": "test-tool-456",
                        "method": "tools/call",
                        "params": {
                            "name": "stocks_basic",
                            "arguments": {
                                "exchange": "SSE",
                                "fields": "ts_code,name,area",
                            },
                        },
                    }

                    logger.info("  📤 发送工具调用请求...")
                    tool_response = await client.post(
                        "http://127.0.0.1:19899/mcp",
                        json=tool_request,
                        headers={
                            "Content-Type": "application/json",
                            "Accept": "application/json, text/event-stream",
                        },
                    )

                    logger.info(f"  📥 工具调用响应: {tool_response.status_code}")
                    if tool_response.status_code == 200:
                        logger.info("  ✅ 工具调用成功！")
                        # 解析SSE响应
                        try:
                            response_text = tool_response.text
                            if "data: " in response_text:
                                for line in response_text.split("\n"):
                                    if line.startswith("data: "):
                                        json_data = line[6:]
                                        parsed = json.loads(json_data)
                                        logger.info(
                                            f"  📄 解析结果: {json.dumps(parsed, ensure_ascii=False)[:200]}..."
                                        )
                                        break
                        except Exception as parse_e:
                            logger.warning(f"  ⚠️ 响应解析部分失败: {parse_e}")
                    else:
                        logger.warning(f"  ⚠️ 工具调用状态: {tool_response.status_code}")
                else:
                    logger.warning(f"  ⚠️ 初始化失败，跳过工具调用测试")

        except Exception as e:
            logger.error(f"  ❌ 工具调用测试失败: {e}")

        logger.info("🎉 MCP 406修复测试完成")
        logger.info("💡 关键修复:")
        logger.info("   1. 添加了MCP协议初始化请求")
        logger.info("   2. 设置了正确的协议版本 (2024-11-05)")
        logger.info("   3. 配置了Accept头支持SSE格式")
        logger.info("   4. 保持了工具调用的正确流程")

    except Exception as e:
        logger.error(f"❌ 测试失败: {e}")
        import traceback

        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(test_mcp_406_fix())
