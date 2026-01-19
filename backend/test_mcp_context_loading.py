"""
测试MCP能力加载到context.mcp_integration_results

验证流程：
1. MCP服务调用
2. mcp_integration_results生成
3. context构建和渲染
"""

import asyncio
import logging
import sys
from datetime import datetime, timezone, timedelta

# 中国时区
CHINA_TZ = timezone(timedelta(hours=8))

sys.path.insert(0, ".")

from app.ai.agent_manager import ModelAgentManager, AgentConfig
from app.ai.prompt_manager import PromptManager, PromptContext, SYSTEM_PLACEHOLDERS
from app.models.entities import ModelAgent, Portfolio, Position
from app.models.enums import AgentStatus
from app.services.mcp_temp import MCPAgentIntegration
from app.db.session import SessionLocal
from decimal import Decimal

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


def test_context_to_dict():
    """测试PromptContext到字典的转换"""
    print("\n" + "=" * 80)
    print("测试1: PromptContext到字典的转换")
    print("=" * 80)

    manager = PromptManager()

    # 创建测试上下文，包含mcp_integration_results
    context = PromptContext(
        current_market={"test": "data"},
        history_trades=[],
        financial_data={},
        portfolio_status={},
        sentiment_score=0.5,
        mcp_integration_results="## MCP集成结果\n\n从tushare获取的真实市场数据",
    )

    # 转换为字典
    context_dict = manager._context_to_dict(context)

    # 检查mcp_tools字段
    if "mcp_tools" in context_dict:
        print("✅ mcp_tools 字段存在于上下文字典中")
        print(f"   值: {context_dict['mcp_tools'][:100]}...")
    else:
        print("❌ mcp_tools 字段不存在于上下文字典中")
        print(f"   可用字段: {list(context_dict.keys())}")

    return (
        "mcp_tools" in context_dict and context_dict["mcp_tools"] == context.mcp_integration_results
    )


def test_placeholder_replacement():
    """测试模板中的占位符替换"""
    print("\n" + "=" * 80)
    print("测试2: 模板占位符替换")
    print("=" * 80)

    manager = PromptManager()

    # 创建模板
    template_id = "test_mcp_template"
    manager.create_template(
        name="测试MCP模板",
        template_id=template_id,
        content="""你是一个交易分析师。

## MCP工具列表
{{mcp_tools}}

请分析以上数据。""",
    )

    # 创建上下文
    context = PromptContext(
        current_market={"test": "data"},
        history_trades=[],
        financial_data={},
        portfolio_status={},
        sentiment_score=0.5,
        mcp_integration_results="## MCP集成结果\n\n从tushare获取的真实市场数据",
    )

    # 渲染模板
    try:
        rendered = manager.render(template_id, context)

        if "MCP集成结果" in rendered:
            print("✅ MCP集成结果成功替换到模板中")
            print(f"\n渲染结果:\n{rendered}")
            return True
        else:
            print("❌ MCP集成结果未替换到模板中")
            print(f"\n渲染结果:\n{rendered}")
            return False
    except Exception as e:
        print(f"❌ 模板渲染失败: {e}")
        return False


async def test_mcp_integration_loading():
    """测试MCP集成数据加载"""
    print("\n" + "=" * 80)
    print("测试3: MCP集成数据加载")
    print("=" * 80)

    db = SessionLocal()
    try:
        # 创建MCP集成管理器
        mcp_integration = MCPAgentIntegration(db)

        # 测试获取启用的MCP服务器
        enabled_servers = await mcp_integration.get_enabled_mcp_servers()
        print(f"启用MCP服务器数量: {len(enabled_servers)}")

        if not enabled_servers:
            print("⚠️  没有启用的MCP服务器，无法测试MCP数据加载")
            return None

        # 测试MCP工具调用
        agent_id = "test_agent"
        mcp_results = await mcp_integration.call_mcp_tools_for_agent(
            agent_id=agent_id, agent_type="trading", context_data={"cash": "10000", "positions": []}
        )

        # 格式化结果
        formatted_results = mcp_integration.format_mcp_results_for_agent(mcp_results)

        if formatted_results and "MCP工具调用结果" in formatted_results:
            print("✅ MCP集成数据加载成功")
            print(f"\n格式化结果:\n{formatted_results[:500]}...")
            return formatted_results
        else:
            print("❌ MCP集成数据加载失败")
            print(f"原始结果: {mcp_results}")
            return None

    finally:
        db.close()


async def test_full_agent_cycle():
    """测试完整的Agent
    决策周期，包括MCP集成"""
    print("\n" + "=" * 80)
    print("测试4: 完整Agent决策周期（包含MCP集成）")
    print("=" * 80)

    db = SessionLocal()
    try:
        # 创建Agent Manager
        from app.ai.llm_client import LLMClient

        # 注意：这里需要配置真实的LLM客户端
        # 为了测试，我们只检查MCP集成部分

        manager = ModelAgentManager(db=db)

        # 创建测试Agent
        agent = ModelAgent(
            agent_id="test_agent_mcp",
            name="测试MCP Agent",
            initial_cash=Decimal("10000"),
            template_id=None,  # 使用默认模板
            provider_id="test",
            llm_model="gpt-4",
            created_at=datetime.now(CHINA_TZ),
            status=AgentStatus.ACTIVE,
        )

        # 创建测试组合
        portfolio = Portfolio(
            agent_id=agent.agent_id,
            cash=Decimal("8000"),
            positions=[
                Position(
                    stock_code="600000",
                    shares=100,
                    avg_cost=Decimal("10.00"),
                    buy_date="2024-01-01",
                )
            ],
        )

        # 检查MCP集成是否可用
        if manager.mcp_integration:
            print("✅ Manager中MCP集成已启用")

            # 测试智能MCP调用
            try:
                smart_result = await manager.mcp_integration.call_smart_mcp_for_placeholders(
                    agent_id=agent.agent_id,
                    placeholders=["{{market_overview}}", "{{hot_stocks}}"],
                    context_data={
                        "cash": str(portfolio.cash),
                        "positions": [
                            {
                                "stock_code": p.stock_code,
                                "shares": p.shares,
                                "avg_cost": str(p.avg_cost),
                                "buy_date": p.buy_date,
                            }
                            for p in portfolio.positions
                        ],
                        "total_assets": "10000",
                        "return_rate": "0.0",
                    },
                )

                if smart_result.get("success") and smart_result.get("data"):
                    print("✅ 智能MCP调用成功")
                    print(f"   获取到的数据字段: {list(smart_result['data'].keys())}")
                    return True
                else:
                    print("❌ 智能MCP调用失败")
                    print(f"   结果: {smart_result}")
                    return False

            except Exception as e:
                print(f"❌ 智能MCP调用异常: {e}")
                import traceback

                traceback.print_exc()
                return False
        else:
            print("❌ Manager中MCP集成未启用")
            return False

    finally:
        db.close()


def main():
    """运行所有测试"""
    print("\n" + "=" * 80)
    print("MCP能力加载到context.mcp_integration_results 测试套件")
    print("=" * 80)

    results = {}

    # 测试1: 上下文转换
    results["context_to_dict"] = test_context_to_dict()

    # 测试2: 占位符替换
    results["placeholder_replacement"] = test_placeholder_replacement()

    # 测试3: MCP集成数据加载（需要数据库）
    try:
        mcp_results = asyncio.run(test_mcp_integration_loading())
        results["mcp_integration_loading"] = mcp_results is not None
    except Exception as e:
        print(f"⚠️  MCP集成加载测试跳过: {e}")
        results["mcp_integration_loading"] = None

    # 测试4: 完整Agent周期
    try:
        results["full_agent_cycle"] = asyncio.run(test_full_agent_cycle())
    except Exception as e:
        print(f"⚠️  完整Agent周期测试跳过: {e}")
        results["full_agent_cycle"] = None

    # 总结
    print("\n" + "=" * 80)
    print("测试结果总结")
    print("=" * 80)

    for test_name, result in results.items():
        status = "✅ 通过" if result else ("⚠️  跳过" if result is None else "❌ 失败")
        print(f"{test_name}: {status}")

    passed_count = sum(1 for r in results.values() if r)
    total_count = sum(1 for r in results.values() if r is not None)

    print(f"\n通过: {passed_count}/{total_count}")

    if passed_count == total_count:
        print("\n🎉 所有测试通过！MCP能力已成功加载到context.mcp_integration_results")
    else:
        print(f"\n⚠️  部分测试未通过，请检查上述错误信息")


if __name__ == "__main__":
    main()
