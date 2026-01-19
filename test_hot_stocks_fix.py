#!/usr/bin/env python3
"""
专门测试hot_stocks MCP调用问题修复
"""

import asyncio
import httpx
import json
from datetime import datetime


async def test_hot_stocks_fix():
    """测试hot_stocks调用修复效果"""
    print("🔧 测试hot_stocks MCP调用修复效果")
    print("=" * 60)

    mcp_url = "http://127.0.0.1:19899/mcp"

    async with httpx.AsyncClient(timeout=10.0) as client:
        # 1. 初始化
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
        print(f"初始化响应: {init_response.text[:200]}...")

        # 解析初始化响应获取会话ID
        init_data = init_response.json()
        session_id = None
        if "result" in init_data and "capabilities" in init_data["result"]:
            # MCP协议中会通过 capabilities 返回会话信息
            session_id = "test_session"

        print(f"获取到会话ID: {session_id}")

        # 2. 测试新的hot_stocks调用 (使用get_stock_basic_info)
        print("\n2. 测试修复后的hot_stocks调用...")
        hot_stocks_request = {
            "jsonrpc": "2.0",
            "id": "test_hot_stocks",
            "method": "tools/call",
            "params": {
                "name": "get_stock_basic_info",
                "arguments": {"exchange": "SSE,SZSE", "list_status": "L", "limit": 50},
            },
        }

        # 添加会话ID到请求头
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
        }
        if session_id:
            headers["X-MCP-Session"] = session_id

        print("请求参数:")
        print(
            json.dumps(
                hot_stocks_request["params"]["arguments"], indent=2, ensure_ascii=False
            )
        )

        hot_stocks_response = await client.post(
            mcp_url,
            json=hot_stocks_request,
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json, text/event-stream",
            },
        )
        print(f"响应状态: {hot_stocks_response.status_code}")
        print(f"响应内容: {hot_stocks_response.text[:500]}...")

        # 3. 同时测试market_overview确保没有破坏现有功能
        print("\n3. 测试market_overview调用...")
        market_request = {
            "jsonrpc": "2.0",
            "id": "test_market",
            "method": "tools/call",
            "params": {
                "name": "get_index_daily",
                "arguments": {
                    "ts_code": "000001.SH",
                    "start_date": "20260106",
                    "end_date": "20260116",
                },
            },
        }

        market_response = await client.post(
            mcp_url,
            json=market_request,
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json, text/event-stream",
            },
        )
        print(f"大盘数据响应状态: {market_response.status_code}")
        print(f"大盘数据响应长度: {len(market_response.text)} 字符")

        # 4. 测试原始的get_daily_basic调用，看看是否还有问题
        print("\n4. 对比测试get_daily_basic...")
        daily_basic_request = {
            "jsonrpc": "2.0",
            "id": "test_daily_basic",
            "method": "tools/call",
            "params": {
                "name": "get_daily_basic",
                "arguments": {
                    "ts_code": "000001.SH,600036.SH,600519.SH",
                    "start_date": "20260106",
                    "end_date": "20260116",
                },
            },
        }

        daily_basic_response = await client.post(
            mcp_url,
            json=daily_basic_request,
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json, text/event-stream",
            },
        )
        print(f"daily_basic响应状态: {daily_basic_response.status_code}")

        # 5. 解析和比较结果
        print("\n5. 结果分析...")

        def analyze_response(response, name):
            try:
                if response.status_code == 200:
                    content = response.text
                    if "error" in content.lower():
                        return f"❌ {name}: 包含错误信息"
                    elif len(content) < 50:
                        return f"❌ {name}: 响应内容过短"
                    else:
                        # 尝试解析JSON
                        try:
                            data = json.loads(content)
                            if data.get("data"):
                                return f"✅ {name}: 成功获取数据"
                            else:
                                return f"⚠️ {name}: 无数据但响应正常"
                        except:
                            return f"⚠️ {name}: 响应格式异常"
                else:
                    return f"❌ {name}: HTTP状态 {response.status_code}"
            except Exception as e:
                return f"❌ {name}: 异常 {e}"

        results = [
            analyze_response(hot_stocks_response, "hot_stocks(get_stock_basic_info)"),
            analyze_response(market_response, "market_overview(get_index_daily)"),
            analyze_response(daily_basic_response, "get_daily_basic"),
        ]

        for result in results:
            print(f"  {result}")

        return results


async def main():
    """主函数"""
    print("🚀 测试tushare MCP修复效果")
    print(f"测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()

    try:
        results = await test_hot_stocks_fix()

        print("\n" + "=" * 60)
        print("🎯 修复验证总结")
        print("=" * 60)

        success_count = sum(1 for r in results if "✅" in r)
        if success_count >= len(results) * 0.6:  # 60%以上成功
            print("🎉 修复成功！大部分MCP调用现在可以正常工作")
            return True
        else:
            print("⚠️ 修复部分生效，可能需要进一步调整")
            return False

    except Exception as e:
        print(f"❌ 测试过程异常: {e}")
        import traceback

        traceback.print_exc()
        return False


if __name__ == "__main__":
    asyncio.run(main())
