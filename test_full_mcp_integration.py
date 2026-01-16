#!/usr/bin/env python3
"""
完整测试Agent决策中MCP数据的集成
"""

import asyncio
import sys
import os
from datetime import datetime

# 添加backend路径
sys.path.insert(0, "/home/studio/adht/share/backend")

from app.db.session import SessionLocal
from app.api.agents import trigger_agent_decision
from app.db.models import ModelAgentModel, DecisionLogModel


async def test_mcp_integration_in_agent_decision():
    """测试MCP数据是否真正集成到Agent决策中"""
    print("🔍 完整测试MCP集成到Agent决策...")

    db = SessionLocal()

    try:
        # 获取一个活跃的Agent
        active_agent = (
            db.query(ModelAgentModel).filter(ModelAgentModel.status == "active").first()
        )

        if not active_agent:
            print("❌ 没有找到活跃的Agent")
            return

        agent_id = active_agent.agent_id
        print(f"✅ 测试Agent: {active_agent.name} (ID: {agent_id})")

        # 检查决策日志中的最新决策
        latest_decision = (
            db.query(DecisionLogModel)
            .filter(DecisionLogModel.agent_id == agent_id)
            .order_by(DecisionLogModel.created_at.desc())
            .first()
        )

        print(f"📝 最新决策记录:")
        if latest_decision:
            print(f"   时间: {latest_decision.created_at}")
            print(f"   状态: {latest_decision.status}")
            print(f"   LLM响应长度: {len(latest_decision.llm_response or '')}")

            # 检查LLM响应是否包含真实市场数据
            llm_response = latest_decision.llm_response or ""
            if (
                "000001.SH" in llm_response
                or "上证" in llm_response
                or "market" in llm_response.lower()
            ):
                print(f"   ✅ 发现真实市场数据关键词")
            else:
                print(f"   ⚠️ 未发现明显的市场数据关键词")

            # 检查提示词内容
            prompt_content = latest_decision.prompt_content or ""
            if prompt_content:
                print(f"   📋 提示词长度: {len(prompt_content)}")
                if "{{" in prompt_content and "}}" in prompt_content:
                    print(f"   ✅ 提示词包含占位符")
                    # 提取占位符
                    import re

                    placeholders = re.findall(r"\{\{([^}]+)\}\}", prompt_content)
                    print(f"   📝 占位符: {placeholders[:10]}...")  # 显示前10个
                else:
                    print(f"   ❌ 提示词不包含占位符")

        print(f"\n🚀 触发新的Agent决策...")

        # 触发新的Agent决策
        result = await trigger_agent_decision(
            agent_id=agent_id, db=db, force_execution=True
        )

        print(f"\n📊 新决策执行结果:")
        print(f"   成功: {result.get('success', False)}")
        print(f"   执行订单数: {result.get('executed_count', 0)}")

        if result.get("error_message"):
            print(f"   错误信息: {result['error_message']}")

        # 等待一下，然后检查最新的决策日志
        print(f"\n⏳ 等待决策处理完成...")
        await asyncio.sleep(3)

        # 再次检查最新的决策日志
        new_latest_decision = (
            db.query(DecisionLogModel)
            .filter(DecisionLogModel.agent_id == agent_id)
            .order_by(DecisionLogModel.created_at.desc())
            .first()
        )

        if new_latest_decision and new_latest_decision.id != (
            latest_decision.id if latest_decision else None
        ):
            print(f"\n📊 新决策日志分析:")
            print(f"   时间: {new_latest_decision.created_at}")
            print(f"   状态: {new_latest_decision.status}")
            print(f"   提示词长度: {len(new_latest_decision.prompt_content or '')}")
            print(f"   LLM响应长度: {len(new_latest_decision.llm_response or '')}")

            # 检查提示词是否包含MCP数据
            prompt_content = new_latest_decision.prompt_content or ""
            if "## 智能MCP数据获取结果" in prompt_content:
                print(f"   ✅ 发现MCP数据集成标识")
                # 提取MCP数据部分
                mcp_start = prompt_content.find("## 智能MCP数据获取结果")
                mcp_end = prompt_content.find("\n\n", mcp_start)
                if mcp_end > mcp_start:
                    mcp_section = prompt_content[mcp_start:mcp_end]
                    print(f"   📈 MCP数据长度: {len(mcp_section)}")
                    if "000001.SH" in mcp_section or "market_overview" in mcp_section:
                        print(f"   ✅ 发现真实市场数据")
                    else:
                        print(f"   ⚠️ 未发现明显市场数据")
            else:
                print(f"   ❌ 未发现MCP数据集成标识")

            # 检查LLM响应是否引用了真实数据
            llm_response = new_latest_decision.llm_response or ""
            if llm_response:
                market_indicators = ["000001", "上证", "market", "index", "股票"]
                found_indicators = [
                    ind
                    for ind in market_indicators
                    if ind.lower() in llm_response.lower()
                ]
                if found_indicators:
                    print(f"   ✅ LLM响应包含市场数据关键词: {found_indicators}")
                else:
                    print(f"   ⚠️ LLM响应未包含明显市场数据")

        print(f"\n🎉 测试完成!")

    except Exception as e:
        print(f"\n❌ 测试失败: {str(e)}")
        import traceback

        traceback.print_exc()

    finally:
        try:
            db.close()
        except:
            pass


if __name__ == "__main__":
    asyncio.run(test_mcp_integration_in_agent_decision())
