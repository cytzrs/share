#!/usr/bin/env python3
"""
正确的tushare MCP测试 - 包含会话管理
"""

import asyncio
import httpx
import json
import re
from datetime import datetime


async def test_mcp_with_session():
    """使用正确会话管理的MCP测试"""
    print("🔧 测试正确会话管理的tushare MCP")
    print("=" * 60)

    mcp_url = "http://127.0.0.1:19899/mcp"

    async with httpx.AsyncClient(timeout=15.0) as client:
        # 1. 初始化获取session ID
        print("1. 初始化MCP会话...")
        init_request = {
            "jsonrpc": "2.0",
            "id": "test_init",
            "method": "initialize",
            "params": {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {"name": "AI-Agent", "version": "1.0.0"},
            },
        }

        init_response = await client.post(
            mcp_url,
            json=init_request,
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json, text/event-stream",
            },
        )

        print(f"初始化状态: {init_response.status_code}")
        print(f"响应头: {dict(init_response.headers)}")

        # 提取session ID
        session_id = None
        if "mcp-session-id" in init_response.headers:
            session_id = init_response.headers["mcp-session-id"]
            print(f"获取到Session ID: {session_id}")
        else:
            print("❌ 未找到Session ID")
            return False

        # 2. 使用session ID测试工具调用
        print("\n2. 使用Session ID测试工具调用...")

        test_cases = [
            {
                "name": "hot_stocks (get_stock_basic_info)",
                "tool": "get_stock_basic_info",
                "args": {
                    "exchange": "SSE,SZSE",
                    "list_status": "L",
                    # 移除limit参数，因为该API不支持
                },
            },
            {
                "name": "market_overview (get_index_daily)",
                "tool": "get_index_daily",
                "args": {
                    "ts_code": "000001.SH",
                    "start_date": "20260110",
                    "end_date": "20260116",
                },
            },
            {
                "name": "positions_quotes (get_daily_data)",
                "tool": "get_daily_data",
                "args": {
                    "ts_code": "000001.SH,600036.SH,600519.SH",
                    "start_date": "20260110",
                    "end_date": "20260116",
                },
            },
        ]

        results = []

        for i, case in enumerate(test_cases, 1):
            print(f"\n{i}. 测试 {case['name']}")
            print(f"   工具: {case['tool']}")
            print(f"   参数: {json.dumps(case['args'], ensure_ascii=False)}")

            # 构建请求
            request = {
                "jsonrpc": "2.0",
                "id": f"test_{i}",
                "method": "tools/call",
                "params": {
                    "name": case["tool"],
                    "arguments": case["args"],
                    # 注意：sessionId不放在params中，而是放在HTTP header中
                },
            }

            try:
                # 发送请求
                response = await client.post(
                    mcp_url,
                    json=request,
                    headers={
                        "Content-Type": "application/json",
                        "Accept": "application/json, text/event-stream",
                        "mcp-session-id": session_id,  # 使用正确的header名称
                    },
                )

                print(f"   响应状态: {response.status_code}")

                if response.status_code == 200:
                    content = response.text
                    print(f"   响应长度: {len(content)} 字符")

                    # 解析SSE格式响应
                    if content.startswith("event: "):
                        lines = content.strip().split("\n")
                        data_line = None
                        for line in lines:
                            if line.startswith("data: "):
                                data_line = line[6:]
                                break

                        if data_line:
                            try:
                                data = json.loads(data_line)
                                print(
                                    f"   响应数据: {json.dumps(data, ensure_ascii=False)[:200]}..."
                                )

                                if data.get("error"):
                                    error_msg = data["error"]
                                    if isinstance(error_msg, str):
                                        if "未找到相关数据" in error_msg:
                                            results.append(
                                                f"⚠️ {case['name']}: 参数正确但无数据"
                                            )
                                            print(f"   警告: {error_msg}")
                                        else:
                                            results.append(
                                                f"❌ {case['name']}: {error_msg}"
                                            )
                                            print(f"   错误: {error_msg}")
                                    else:
                                        results.append(f"❌ {case['name']}: 参数错误")
                                        print(f"   错误: 参数格式错误")

                                elif data.get("result", {}).get("content"):
                                    results.append(f"✅ {case['name']}: 成功")
                                    print(f"   成功: MCP调用成功")

                                else:
                                    results.append(f"⚠️ {case['name']}: 格式未知")
                                    print(f"   警告: 响应格式未知")

                            except json.JSONDecodeError:
                                results.append(f"❌ {case['name']}: JSON解析失败")
                                print(f"   错误: JSON解析失败")

                        else:
                            results.append(f"❌ {case['name']}: SSE格式异常")
                            print(f"   错误: SSE格式异常")

                    else:
                        # 标准JSON响应
                        try:
                            data = json.loads(content)
                            print(
                                f"   JSON响应: {json.dumps(data, ensure_ascii=False)[:200]}..."
                            )

                            if data.get("error"):
                                results.append(f"❌ {case['name']}: {data['error']}")
                                print(f"   错误: {data['error']}")
                            else:
                                results.append(f"✅ {case['name']}: 成功")
                                print(f"   成功: 正常响应")

                        except json.JSONDecodeError:
                            results.append(f"❌ {case['name']}: JSON解析失败")
                            print(f"   错误: JSON解析失败")

                else:
                    results.append(f"❌ {case['name']}: HTTP {response.status_code}")
                    print(f"   错误: HTTP状态 {response.status_code}")
                    print(f"   响应: {response.text[:200]}...")

            except Exception as e:
                results.append(f"❌ {case['name']}: {str(e)}")
                print(f"   异常: {e}")

        # 总结结果
        print("\n" + "=" * 60)
        print("🎯 测试结果总结")
        print("=" * 60)

        for result in results:
            print(f"  {result}")

        success_count = sum(1 for r in results if "✅" in r)
        no_data_count = sum(1 for r in results if "⚠️" in r and "无数据" in r)
        total_count = len(results)

        print(f"\n总计: {success_count}成功, {no_data_count}无数据, {total_count}总计")

        if success_count > 0:
            print("🎉 Session ID问题已修复！MCP调用现在能正常工作")
            if no_data_count > 0:
                print("💡 部分工具调用成功但无数据，这可能是参数或数据问题")
            return True
        else:
            print("⚠️ Session ID已修复，但可能还有参数或数据问题")
            return False


async def main():
    """主函数"""
    print("🚀 测试tushare MCP hot_stocks问题完整修复")
    print(f"测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()

    try:
        success = await test_mcp_with_session()
        return success
    except Exception as e:
        print(f"❌ 测试异常: {e}")
        import traceback

        traceback.print_exc()
        return False


if __name__ == "__main__":
    asyncio.run(main())
