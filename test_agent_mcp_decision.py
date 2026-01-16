#!/usr/bin/env python3
"""
测试Agent决策时是否调用MCP服务
"""

import asyncio
import sys
import os
from datetime import datetime

# 添加backend路径
sys.path.insert(0, "/home/studio/adht/share/backend")

from app.db.session import SessionLocal
from app.api.agents import trigger_agent_decision
from app.db.models import ModelAgentModel


async def test_agent_decision_mcp_call():
    """测试Agent决策时是否会调用MCP"""
    print("🧪 测试Agent决策时的MCP调用...")

    db = SessionLocal()

    try:
        # 获取一个活跃的Agent
        active_agent = (
            db.query(ModelAgentModel).filter(ModelAgentModel.status == "active").first()
        )

        if not active_agent:
            print("❌ 没有找到活跃的Agent")
            return

        print(f"✅ 测试Agent: {active_agent.name} (ID: {active_agent.agent_id})")
        print(f"   模板ID: {active_agent.template_id}")

        # 手动触发Agent决策
        print(f"\n🚀 触发Agent决策 (强制执行)...")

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

        print(f"\n💡 检查后端日志以确认是否调用了MCP服务")
        print(f"   查看日志命令: tail -f /home/studio/adht/share/backend/logs/app.log")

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
    asyncio.run(test_agent_decision_mcp_call())
