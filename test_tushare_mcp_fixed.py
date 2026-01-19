#!/usr/bin/env python3
"""
测试修正后的tushare MCP参数格式
按照tushare_mcp.md文档验证参数调用
"""

import asyncio
import httpx
import json
from datetime import datetime


async def test_corrected_tushare_mcp_params():
    """测试修正后的tushare MCP参数格式"""
    print("🔧 测试修正后的tushare MCP参数格式")
    print("=" * 60)

    try:
        # MCP服务地址
        mcp_url = "http://127.0.0.1:19899/mcp"

        async with httpx.AsyncClient(timeout=10.0) as client:
            # 1. 先初始化会话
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
            if init_response.status_code != 200:
                print(f"初始化失败: {init_response.text}")
                return False

            # 2. 测试修正后的参数格式
            test_cases = [
                {
                    "name": "market_overview (get_index_daily)",
                    "tool": "get_index_daily",
                    "params": {
                        "ts_code": "000001.SH",
                        "start_date": "20250101",
                        "end_date": "20250116",
                    },
                },
                {
                    "name": "hot_stocks (get_daily_basic)",
                    "tool": "get_daily_basic",
                    "params": {
                        "ts_code": "000001.SH,000002.SH,600036.SH,600519.SH",
                        "start_date": "20250101",
                        "end_date": "20250116",
                    },
                },
                {
                    "name": "positions_quotes (get_daily_data)",
                    "tool": "get_daily_data",
                    "params": {
                        "ts_code": "000001.SH,600036.SH",
                        "start_date": "20250101",
                        "end_date": "20250116",
                    },
                },
                {
                    "name": "financial_data (get_income_statement)",
                    "tool": "get_income_statement",
                    "params": {
                        "ts_code": "000001.SH",
                        "period": "20240630",
                        "report_type": "1",
                    },
                },
                {
                    "name": "financial_indicator (get_financial_indicators)",
                    "tool": "get_financial_indicators",
                    "params": {"ts_code": "000001.SH", "period": "20240630"},
                },
                {
                    "name": "news_sentiment (get_news)",
                    "tool": "get_news",
                    "params": {
                        "ts_code": "000001.SH",
                        "start_date": "20250101",
                        "end_date": "20250116",
                        "limit": 20,
                    },
                },
            ]

            successful_calls = 0
            total_calls = len(test_cases)

            for i, test_case in enumerate(test_cases, 1):
                print(f"\n{i}. 测试 {test_case['name']}...")
                print(f"   工具: {test_case['tool']}")
                print(f"   参数: {test_case['params']}")

                # 构建MCP工具调用请求
                tool_request = {
                    "jsonrpc": "2.0",
                    "id": f"test_tool_{i}",
                    "method": "tools/call",
                    "params": {
                        "name": test_case["tool"],
                        "arguments": test_case["params"],
                    },
                }

                try:
                    tool_response = await client.post(
                        mcp_url,
                        json=tool_request,
                        headers={
                            "Content-Type": "application/json",
                            "Accept": "application/json, text/event-stream",
                        },
                    )

                    print(f"   响应状态: {tool_response.status_code}")

                    if tool_response.status_code == 200:
                        response_text = tool_response.text
                        print(f"   响应长度: {len(response_text)} 字符")

                        # 简单检查响应内容
                        if "error" in response_text.lower():
                            print("   ⚠️  响应中包含错误信息")
                        elif "data" in response_text or "result" in response_text:
                            print("   ✅ 调用成功")
                            successful_calls += 1
                        else:
                            print("   ❓ 响应格式未知")
                    else:
                        print(f"   ❌ 调用失败: {tool_response.status_code}")
                        print(f"   错误内容: {tool_response.text[:200]}")

                except Exception as e:
                    print(f"   ❌ 调用异常: {e}")

            # 3. 总结结果
            print("\n" + "=" * 60)
            print("📊 测试结果总结")
            print("=" * 60)
            print(f"总测试用例: {total_calls}")
            print(f"成功调用: {successful_calls}")
            print(f"失败调用: {total_calls - successful_calls}")
            print(f"成功率: {successful_calls / total_calls * 100:.1f}%")

            if successful_calls == total_calls:
                print("\n🎉 所有tushare MCP参数格式修正成功！")
                return True
            elif successful_calls > 0:
                print(f"\n⚠️  部分参数格式需要进一步调整")
                return True
            else:
                print("\n❌ 所有tushare MCP调用都失败了")
                return False

    except Exception as e:
        print(f"❌ 测试过程出现异常: {e}")
        import traceback

        traceback.print_exc()
        return False


async def main():
    """主函数"""
    print("🚀 开始测试tushare MCP参数修正")
    print(f"测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()

    success = await test_corrected_tushare_mcp_params()

    print("\n" + "=" * 60)
    if success:
        print("✅ 修正验证完成")
    else:
        print("❌ 修正验证失败")


if __name__ == "__main__":
    asyncio.run(main())
