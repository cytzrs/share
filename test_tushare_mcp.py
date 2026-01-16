#!/usr/bin/env python3
"""测试Tushare MCP服务连接和工具发现"""

import httpx
import json
import asyncio


async def test_tushare_mcp():
    """测试Tushare MCP服务"""
    async with httpx.AsyncClient() as client:
        # 设置请求头
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
        }

        # 1. 初始化会话
        print("1. 初始化会话...")
        init_data = {
            "jsonrpc": "2.0",
            "method": "initialize",
            "params": {
                "protocolVersion": "2024-01-22",
                "clientInfo": {"name": "test-client", "version": "1.0.0"},
                "capabilities": {},
                "instructions": "",
                "temperature": 0.7,
            },
            "id": 1,
        }

        response = await client.post(
            "http://127.0.0.1:19899/mcp", json=init_data, headers=headers
        )
        print(f"初始化响应状态: {response.status_code}")
        print(f"初始化响应内容: {response.text}")

        # 2. 获取工具列表
        print("\n2. 获取工具列表...")
        tools_data = {"jsonrpc": "2.0", "method": "tools/list", "id": 2}

        response = await client.post(
            "http://127.0.0.1:19899/mcp", json=tools_data, headers=headers
        )
        print(f"工具列表响应状态: {response.status_code}")
        print(f"工具列表响应内容: {response.text}")


if __name__ == "__main__":
    asyncio.run(test_tushare_mcp())
