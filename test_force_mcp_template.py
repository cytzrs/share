#!/usr/bin/env python3
"""
强制为Agent添加MCP占位符模板并测试MCP调用
"""

import asyncio
import sys
import os
from datetime import datetime

# 添加backend路径
sys.path.insert(0, "/home/studio/adht/share/backend")

from app.db.session import SessionLocal
from app.api.agents import trigger_agent_decision
from app.db.models import ModelAgentModel, PromptTemplateModel
from app.models.enums import AgentStatus


async def force_agent_mcp_template():
    """强制为Agent添加包含MCP占位符的模板"""
    print("🧪 强制为Agent添加MCP占位符模板...")

    db = SessionLocal()

    try:
        # 1. 创建一个包含MCP占位符的测试模板
        print("\n1️⃣ 创建包含MCP占位符的模板...")

        mcp_template_content = """
你是一个专业的股票交易AI助手。请基于以下信息做出交易决策：

## 当前投资组合状况
当前现金：{{cash}}
总资产：{{total_assets}}
收益率：{{return_rate}}%
持仓情况：
{{#positions}}
- {{stock_code}}: {{shares}}股，成本价{{avg_cost}}
{{/positions}}

## 实时市场数据（MCP服务获取）
{{mcp_integration_results}}

## 市场概况
当前市场走势：{{current_market}}
情绪分数：{{sentiment_score}}

请基于以上信息进行股票交易决策，如果决定买入或卖出，请提供：
1. 具体的股票代码
2. 买卖操作（buy/sell/hold）
3. 交易数量
4. 目标价格
5. 决策理由（必须包含对MCP数据的分析和解释）
"""

        # 检查是否已存在测试模板
        existing_template = (
            db.query(PromptTemplateModel)
            .filter(PromptTemplateModel.name == "MCP测试模板")
            .first()
        )

        if existing_template:
            print(f"   ✅ 使用现有模板: {existing_template.template_id}")
            template_id = existing_template.template_id
        else:
            # 创建新模板
            import uuid

            template_id = str(uuid.uuid4())

            template = PromptTemplateModel(
                template_id=template_id,
                name="MCP测试模板",
                content=mcp_template_content,
                version=1,
                created_at=datetime.now(),
                updated_at=datetime.now(),
            )
            db.add(template)
            db.commit()
            db.refresh(template)
            print(f"   ✅ 新模板创建成功: {template_id}")

        # 2. 为一个Agent强制应用这个模板
        print("\n2️⃣ 为Agent强制应用MCP模板...")

        active_agent = (
            db.query(ModelAgentModel).filter(ModelAgentModel.status == "active").first()
        )

        if not active_agent:
            print("❌ 没有找到活跃的Agent")
            return

        # 保存原始模板ID
        original_template_id = active_agent.template_id

        # 强制应用MCP模板
        active_agent.template_id = template_id
        db.commit()

        print(f"   ✅ Agent {active_agent.name} 已强制应用MCP模板")
        print(f"      原模板ID: {original_template_id}")
        print(f"      新模板ID: {template_id}")

        # 3. 重新触发Agent决策
        print("\n3️⃣ 重新触发Agent决策测试...")

        result = await trigger_agent_decision(
            agent_id=active_agent.agent_id, db=db, force_execution=True
        )

        print(f"\n📊 决策执行结果:")
        print(f"   成功: {result.get('success', False)}")
        print(f"   执行订单数: {result.get('executed_count', 0)}")

        if result.get("error_message"):
            print(f"   错误信息: {result['error_message']}")

        if result.get("success"):
            print(f"   ✅ Agent决策成功执行")
        else:
            print(f"   ❌ Agent决策失败")

        # 4. 恢复原始模板
        print("\n4️⃣ 恢复原始模板...")

        active_agent.template_id = original_template_id
        db.commit()

        print(f"   ✅ Agent模板已恢复")

        print(f"\n💡 检查后端日志以确认MCP调用")
        print(
            f"   查看日志命令: python3 -c \"import logging; logging.basicConfig(level=logging.INFO); from app.api.agents import trigger_agent_decision; from app.db.session import SessionLocal; db = SessionLocal(); import asyncio; asyncio.run(trigger_agent_decision('AGENT_ID', db, True))\""
        )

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
    asyncio.run(force_agent_mcp_template())
