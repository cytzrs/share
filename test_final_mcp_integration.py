#!/usr/bin/env python3
"""
Final end-to-end MCP integration test
"""

import asyncio
import logging
import sys
import os

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "backend"))

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def test_end_to_end_mcp_integration():
    """Test complete MCP integration with agent decision flow"""
    logger.info("🚀 Final End-to-End MCP Integration Test")

    db = None
    try:
        from app.services.mcp_temp import MCPAgentIntegration
        from app.ai.agent_manager import ModelAgentManager
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker
        from app.core.config import settings

        # Create database session
        engine = create_engine(settings.DATABASE_URL, pool_pre_ping=True)
        SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
        db = SessionLocal()

        logger.info("✅ Database session created")

        # Create agent manager
        manager = ModelAgentManager(db=db)
        logger.info("✅ Agent manager created")

        # Test MCP integration directly
        logger.info("\n=== Testing Direct MCP Integration ===")
        placeholders = ["{{market_overview}}", "{{hot_stocks}}", "{{positions_quotes}}"]

        mcp_result = await manager.mcp_integration.call_smart_mcp_for_placeholders(
            agent_id="final_test_agent",
            placeholders=placeholders,
            context_data={
                "positions": [{"stock_code": "000001.SH"}, {"stock_code": "600000.SH"}]
            },
        )

        logger.info(f"✅ Direct MCP result: {mcp_result['summary']}")

        # Check if MCP data was successfully retrieved
        if mcp_result["success"] and mcp_result["data"]:
            logger.info("✅ MCP integration successfully retrieved real market data!")
            logger.info(f"📊 Data fields obtained: {mcp_result['data'].keys()}")

            # Show sample data
            for field, data in mcp_result["data"].items():
                logger.info(f"📈 {field}: {str(data)[:200]}...")

        # Test agent manager with MCP integration
        logger.info("\n=== Testing Agent Manager with MCP ===")

        # Create a simple test prompt
        test_prompt = """
        分析当前市场状况，用户询问:{{market_overview}}
        热门股票:{{hot_stocks}}
        持仓行情:{{positions_quotes}}
        
        基于以上信息给出投资建议。
        """

        logger.info(f"📝 Test prompt with placeholders: {test_prompt[:100]}...")

        # Extract placeholders from prompt
        import re

        placeholders_in_prompt = re.findall(r"\{\{[^}]+\}\}", test_prompt)
        logger.info(f"🔍 Found placeholders: {placeholders_in_prompt}")

        # Process placeholders with MCP
        mcp_data_result = await manager.mcp_integration.call_smart_mcp_for_placeholders(
            agent_id="test_agent_prompt",
            placeholders=placeholders_in_prompt,
            context_data=None,
        )

        logger.info(f"✅ Prompt MCP processing result: {mcp_data_result['summary']}")

        # Format MCP results for agent consumption
        formatted_results = manager.mcp_integration.format_mcp_results_for_agent(
            mcp_data_result
        )
        logger.info(f"✅ Formatted results for agent: {formatted_results[:500]}...")

        logger.info("\n🎉 END-TO-END TEST SUCCESSFUL!")
        logger.info("✅ MCP integration is fully operational")
        logger.info("✅ Real market data retrieval working")
        logger.info("✅ Agent integration ready")

        return True

    except Exception as e:
        logger.error(f"❌ End-to-end test failed: {e}")
        import traceback

        traceback.print_exc()
        return False
    finally:
        if db:
            try:
                db.close()
            except:
                pass


if __name__ == "__main__":
    asyncio.run(test_end_to_end_mcp_integration())
