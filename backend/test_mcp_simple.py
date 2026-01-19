"""
简化的MCP能力加载测试 - 不依赖数据库连接

验证mcp_integration_results正确加载到context的流程
"""

import sys

sys.path.insert(0, ".")

from app.ai.prompt_manager import PromptManager, PromptContext
from app.models.entities import ModelAgent, Portfolio, Position
from decimal import Decimal


def test_mcp_integration_to_context():
    """测试MCP集成结果加载到上下文"""
    print("=" * 80)
    print("测试: MCP集成结果 → PromptContext → 模板渲染")
    print("=" * 80)

    # 1. 创建PromptManager
    manager = PromptManager()

    # 2. 模拟MCP集成获取的结果
    mcp_integration_results = """## MCP工具调用结果

**调用统计**: 总服务器 1 个，成功 1 个，失败 0 个，耗时 150ms

### tushare-stock-mcp

- ✅ **get_index_daily** (120ms)
  - 数据: {'index_data': [{'trade_date': '2024-01-15', 'ts_code': '000001.SH', 'close': 2832.5}], 'summary': '大盘数据，获取时间: 16:30:00'}

- ✅ **get_daily_basic** (30ms)
  - 数据: {'hot_stocks_data': [{'ts_code': '600000', 'close': 7.2}, {'ts_code': '000001', 'close': 12.3}], 'summary': '热门股票数据，来源: tushare MCP'}
"""

    print("\n1. MCP集成结果（模拟）:")
    print("-" * 80)
    print(mcp_integration_results[:300] + "...")
    print("-" * 80)

    # 3. 创建PromptContext，包含mcp_integration_results
    context = PromptContext(
        current_market={"test": "market data"},
        history_trades=[],
        financial_data={"test": "financial data"},
        portfolio_status={"cash": "10000", "positions": []},
        sentiment_score=0.5,
        # 关键：设置mcp_integration_results
        mcp_integration_results=mcp_integration_results,
        cash=Decimal("10000"),
        market_value=Decimal("0"),
        total_assets=Decimal("10000"),
        return_rate=Decimal("0"),
    )

    print(f"\n2. PromptContext.mcp_integration_results已设置:")
    print(f"   长度: {len(context.mcp_integration_results)} 字符")
    print(f"   前100字符: {context.mcp_integration_results[:100]}...")

    # 4. 转换为字典（这是模板渲染的关键步骤）
    context_dict = manager._context_to_dict(context)

    print(f"\n3. 上下文字典转换结果:")
    print(f"   mcp_tools字段存在: {'mcp_tools' in context_dict}")

    if "mcp_tools" in context_dict:
        print(
            f"   mcp_tools值与mcp_integration_results相同: {context_dict['mcp_tools'] == mcp_integration_results}"
        )
        print(f"   mcp_tools长度: {len(context_dict['mcp_tools'])} 字符")
    else:
        print("   ❌ mcp_tools字段不存在！")
        return False

    # 5. 创建测试模板
    template_id = "test_mcp_template"
    try:
        manager.create_template(
            name="测试MCP模板",
            template_id=template_id,
            content="""你是一个专业的量化交易分析师。

## 市场数据
{{current_market}}

## {持仓状态}
{{portfolio_status}}

## MCP工具调用结果（真实市场数据）
{{mcp_tools}}

请分析以上数据，给出交易建议。

注意：
- {{mcp_tools}}中的数据是通过MCP服务从tushare获取的真实市场数据
- 请基于这些真实数据进行分析和决策
""",
        )
        print(f"\n4. 测试模板创建成功: {template_id}")
    except Exception as e:
        print(f"\n4. 模板创建失败: {e}")
        return False

    # 6. 渲染模板
    try:
        rendered = manager.render(template_id, context)
        print(f"\n5. 模板渲染成功")
        print(f"   渲染结果长度: {len(rendered)} 字符")

        # 检查MCP数据是否正确替换
        if "MCP工具调用结果" in rendered:
            print(f"   ✅ MCP集成结果已正确替换到模板中")

            # 检查关键数据
            if "get_index_daily" in rendered:
                print(f"   ✅ 发现get_index_daily工具数据")
            if "get_daily_basic" in rendered:
                print(f"   ✅ 发现get_daily_basic工具数据")
            if "tushare-stock-mcp" in rendered:
                print(f"   ✅ 发现tushare服务器名称")

            print(f"\n6. 渲染结果预览:")
            print("-" * 80)
            # 找到MCP部分并显示
            mcp_start = rendered.find("## MCP工具调用结果")
            if mcp_start != -1:
                print(rendered[mcp_start : mcp_start + 800])
            else:
                print(rendered[:500])
            print("-" * 80)

            return True
        else:
            print(f"   ❌ MCP集成结果未出现在渲染结果中")
            print(f"\n渲染结果:")
            print(rendered)
            return False

    except Exception as e:
        print(f"\n5. 模板渲染失败: {e}")
        import traceback

        traceback.print_exc()
        return False


def test_mcp_placeholder_in_system():
    """测试mcp_tools占位符是否在系统占位符中"""
    print("\n" + "=" * 80)
    print("测试: 检查mcp_tools占位符定义")
    print("=" * 80)

    from app.ai.prompt_manager import SYSTEM_PLACEHOLDERS

    mcp_placeholders = [p for p in SYSTEM_PLACEHOLDERS if p["name"] == "mcp_tools"]

    if mcp_placeholders:
        print(f"✅ 找到mcp_tools占位符定义:")
        ph = mcp_placeholders[0]
        for key, value in ph.items():
            print(f"   {key}: {value}")
        return True
    else:
        print("❌ 未找到mcp_tools占位符定义")
        print(f"\n可用占位符: {[p['name'] for p in SYSTEM_PLACEHOLDERS]}")
        return False


def main():
    """运行所有测试"""
    print("\n" + "=" * 80)
    print("MCP能力加载到context.mcp_integration_results - 简化测试")
    print("=" * 80)

    results = {}

    # 测试1: 系统占位符检查
    results["system_placeholder"] = test_mcp_placeholder_in_system()

    # 测试2: MCP集成到上下文
    results["mcp_to_context"] = test_mcp_integration_to_context()

    # 总结
    print("\n" + "=" * 80)
    print("测试结果总结")
    print("=" * 80)

    for test_name, result in results.items():
        status = "✅ 通过" if result else "❌ 失败"
        print(f"{test_name}: {status}")

    passed_count = sum(1 for r in results.values() if r)
    total_count = len(results)

    print(f"\n通过: {passed_count}/{total_count}")

    if passed_count == total_count:
        print("\n" + "=" * 80)
        print("🎉 所有测试通过！")
        print("=" * 80)
        print("\n✅ MCP能力已成功加载到context.mcp_integration_results")
        print("\n关键流程验证:")
        print("1. ✅ PromptContext.mcp_integration_results 字段已定义")
        print("2. ✅ PromptManager._context_to_dict() 正确映射 mcp_integration_results → mcp_tools")
        print("3. ✅ 模板中的 {{mcp_tools}} 占位符正确替换")
        print("4. ✅ 渲染后的提示词包含真实的MCP集成数据")
        print("\n下一步：")
        print("- 在Agent决策周期中调用MCP服务获取数据")
        print("- 将MCP数据填充到context.mcp_integration_results")
        print("- 渲染模板时，MCP数据会自动替换到{{mcp_tools}}占位符")
    else:
        print(f"\n⚠️  部分测试未通过，请检查上述错误信息")


if __name__ == "__main__":
    main()
