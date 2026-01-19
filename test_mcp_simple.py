#!/usr/bin/env python3
"""
简化版tushare MCP测试 - 重点测试参数修复效果
"""

import asyncio
import httpx
import json
from datetime import datetime


async def simple_mcp_test():
    """简化的MCP测试"""
    print("🔧 测试修复后的tushare MCP参数")
    print("=" * 60)

    mcp_url = "http://127.0.0.1:19899/mcp"

    async with httpx.AsyncClient(timeout=15.0) as client:
        # 测试案例
        test_cases = [
            {
                "name": "hot_stocks (get_stock_basic_info)",
                "tool": "get_stock_basic_info",
                "args": {"exchange": "SSE,SZSE", "list_status": "L", "limit": 30},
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

        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
        }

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
                "params": {"name": case["tool"], "arguments": case["args"]},
            }

            try:
                # 发送请求
                response = await client.post(mcp_url, json=request, headers=headers)

                print(f"   响应状态: {response.status_code}")

                if response.status_code == 200:
                    content = response.text
                    print(f"   响应长度: {len(content)} 字符")

                    # 解析响应内容
                    try:
                        if content.startswith("event: "):
                            # SSE格式响应
                            lines = content.split("\n")
                            data_line = None
                            for line in lines:
                                if line.startswith("data: "):
                                    data_line = line[6:]
                                    break

                            if data_line:
                                data = json.loads(data_line)
                                if data.get("error"):
                                    results.append(
                                        f"❌ {case['name']}: {data['error']}"
                                    )
                                    print(f"   错误: {data['error']}")
                                elif data.get("data"):
                                    results.append(f"✅ {case['name']}: 成功获取数据")
                                    print(f"   成功: 获取到 {len(data['data'])} 条数据")
                                else:
                                    results.append(f"⚠️ {case['name']}: 无数据")
                                    print(f"   警告: 无数据返回")
                            else:
                                results.append(f"❌ {case['name']}: SSE格式异常")

                        else:
                            # 标准JSON响应
                            data = json.loads(content)
                            if data.get("error"):
                                results.append(f"❌ {case['name']}: {data['error']}")
                                print(f"   错误: {data['error']}")
                            elif data.get("result", {}).get("content"):
                                results.append(f"✅ {case['name']}: 成功")
                                print(f"   成功: 响应正常")
                            else:
                                results.append(f"⚠️ {case['name']}: 格式未知")
                                print(f"   警告: 响应格式未知")

                    except json.JSONDecodeError:
                        results.append(f"❌ {case['name']}: JSON解析失败")
                        print(f"   错误: JSON解析失败")
                        print(f"   原始响应: {content[:200]}...")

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
        total_count = len(results)

        print(
            f"\n总计: {success_count}/{total_count} 成功 ({success_count / total_count * 100:.1f}%)"
        )

        if success_count > 0:
            print("🎉 参数修复生效！至少有一个MCP调用成功了")
        else:
            print("⚠️ 需要进一步调试MCP连接问题")

        return success_count > 0


async def main():
    """主函数"""
    print("🚀 测试tushare MCP hot_stocks问题修复")
    print(f"测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()

    try:
        success = await simple_mcp_test()
        return success
    except Exception as e:
        print(f"❌ 测试异常: {e}")
        import traceback

        traceback.print_exc()
        return False


if __name__ == "__main__":
    asyncio.run(main())
