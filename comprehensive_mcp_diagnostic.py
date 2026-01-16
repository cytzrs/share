#!/usr/bin/env python3
"""
Comprehensive MCP Integration Diagnostic Tool
This script tests all aspects of the MCP integration to identify where failures occur.
"""

import asyncio
import logging
import json
import sys
import os
from datetime import datetime

# Add the backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "backend"))

# Setup logging
logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler("/home/studio/adht/share/mcp_diagnostic.log"),
        logging.StreamHandler(),
    ],
)
logger = logging.getLogger(__name__)


async def test_database_queries():
    """Test database queries for MCP servers"""
    logger.info("=== Testing Database Queries ===")

    try:
        # Test basic database connection
        from app.core.config import settings
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker

        logger.info(f"Database URL: {settings.DATABASE_URL}")
        engine = create_engine(settings.DATABASE_URL, pool_pre_ping=True)
        SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

        db = SessionLocal()
        logger.info("✅ Database connection successful")

        # Test MCP server query using actual model
        from app.db.models import MCPServerModel
        from sqlalchemy import and_

        # Query for enabled MCP servers
        mcp_servers = (
            db.query(MCPServerModel)
            .filter(and_(MCPServerModel.is_enabled == 1, MCPServerModel.is_active == 1))
            .all()
        )

        logger.info(f"✅ Found {len(mcp_servers)} enabled MCP servers")

        for i, server in enumerate(mcp_servers):
            logger.info(f"MCP Server {i + 1}:")
            logger.info(f"  ID: {server.server_id}")
            logger.info(f"  Name: {server.server_name}")
            logger.info(f"  Display Name: {server.display_name}")
            logger.info(f"  URL: {server.url}")
            logger.info(f"  Protocol Version: {server.protocol_version}")
            logger.info(f"  Is Enabled: {server.is_enabled}")
            logger.info(f"  Is Active: {server.is_active}")

        db.close()
        return len(mcp_servers) > 0

    except Exception as e:
        logger.error(f"❌ Database query failed: {e}")
        import traceback

        traceback.print_exc()
        return False


async def test_direct_mcp_call():
    """Test direct MCP service call"""
    logger.info("=== Testing Direct MCP Call ===")

    db = None
    try:
        from app.services.mcp_temp import MCPAgentIntegration
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker
        from app.core.config import settings

        # Create database session
        engine = create_engine(settings.DATABASE_URL, pool_pre_ping=True)
        SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
        db = SessionLocal()

        # Create MCP integration service
        mcp_integration = MCPAgentIntegration(db)
        logger.info("✅ MCP integration initialized")
        logger.info(f"MCP integration type: {type(mcp_integration)}")

        # Test getting enabled MCP servers
        if hasattr(mcp_integration, "get_enabled_mcp_servers"):
            mcp_servers = await mcp_integration.get_enabled_mcp_servers()
            logger.info(
                f"✅ get_enabled_mcp_servers returned {len(mcp_servers)} servers"
            )
        else:
            logger.error("❌ get_enabled_mcp_servers method not found")
            return False

        if not mcp_servers:
            logger.warning("⚠️ No MCP servers returned - this might be the issue!")
            return False

        # Test smart MCP calls for placeholders
        if hasattr(mcp_integration, "call_smart_mcp_for_placeholders"):
            placeholders = [
                "{{market_overview}}",
                "{{hot_stocks}}",
                "{{positions_quotes}}",
            ]
            mcp_result = await mcp_integration.call_smart_mcp_for_placeholders(
                agent_id="test_agent", placeholders=placeholders, context_data=None
            )

            logger.info(f"✅ Smart MCP call result: {mcp_result}")
            return mcp_result.get("success", False)
        else:
            logger.error("❌ call_smart_mcp_for_placeholders method not found")
            return False

    except Exception as e:
        logger.error(f"❌ Direct MCP call failed: {e}")
        import traceback

        traceback.print_exc()
        return False
    finally:
        if db:
            try:
                db.close()
            except:
                pass


async def test_agent_manager_mcp():
    """Test Agent Manager MCP integration"""
    logger.info("=== Testing Agent Manager MCP Integration ===")

    try:
        # Test ModelAgentManager MCP integration
        from app.ai.agent_manager import ModelAgentManager
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker
        from app.core.config import settings

        # Create database session
        engine = create_engine(settings.DATABASE_URL, pool_pre_ping=True)
        SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
        db = SessionLocal()

        # Initialize agent manager with MCP integration
        manager = ModelAgentManager(db=db)
        logger.info("✅ ModelAgentManager initialized with MCP integration")

        # Check if MCP integration is available
        if hasattr(manager, "mcp_integration"):
            logger.info("✅ mcp_integration attribute exists")
            logger.info(f"MCP integration type: {type(manager.mcp_integration)}")

            # Test get_enabled_mcp_servers (correct method name)
            servers = await manager.mcp_integration.get_enabled_mcp_servers()
            logger.info(
                f"✅ Agent Manager MCP integration found {len(servers)} servers"
            )

            # Test smart MCP call for placeholders
            placeholders = ["{{market_overview}}", "{{hot_stocks}}"]
            result = await manager.mcp_integration.call_smart_mcp_for_placeholders(
                agent_id="test_agent", placeholders=placeholders, context_data=None
            )
            logger.info(f"✅ Agent Manager MCP call result: {result}")
        else:
            logger.error("❌ mcp_integration attribute not found")
            return False

        db.close()
        return True

    except Exception as e:
        logger.error(f"❌ Agent Manager MCP test failed: {e}")
        import traceback

        traceback.print_exc()
        return False


async def test_full_decision_flow():
    """Test full decision flow with MCP integration"""
    logger.info("=== Testing Full Decision Flow ===")

    db = None
    try:
        from app.ai.agent_manager import ModelAgentManager
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker
        from app.core.config import settings
        from app.models.entities import PromptContext

        # Create database session
        engine = create_engine(settings.DATABASE_URL, pool_pre_ping=True)
        SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
        db = SessionLocal()

        # Create a prompt context (with required fields)
        context = PromptContext(
            current_market={"market_status": "open"},
            history_trades=[],
            financial_data={},
            portfolio_status={"total_value": 100000.0},
            sentiment_score=0.5,
            cash=50000.0,
        )

        # Initialize agent manager
        manager = ModelAgentManager(db=db)
        logger.info("✅ Agent manager initialized for decision flow test")

        # Test decision process with MCP integration
        if hasattr(manager, "execute_decision_cycle"):
            decision = await manager.execute_decision_cycle(
                prompt_context=context,
                agent_id=1,  # Use existing agent ID
            )

            logger.info(f"✅ Decision completed: {decision}")

            # Check if MCP integration was called
            if hasattr(context, "mcp_integration_results"):
                logger.info(
                    f"✅ MCP integration results found: {context.mcp_integration_results}"
                )
            else:
                logger.warning("⚠️ No MCP integration results in context")
        else:
            logger.error("❌ execute_decision_cycle method not found")
            return False

        db.close()
        return True

    except Exception as e:
        logger.error(f"❌ Full decision flow test failed: {e}")
        import traceback

        traceback.print_exc()
        return False
    finally:
        if db:
            try:
                db.close()
            except:
                pass


async def main():
    """Run all diagnostic tests"""
    logger.info("🚀 Starting Comprehensive MCP Diagnostic")
    logger.info(f"Timestamp: {datetime.now()}")

    results = {}

    # Test 1: Database queries
    logger.info("\n" + "=" * 60)
    results["database"] = await test_database_queries()

    # Test 2: Direct MCP call
    logger.info("\n" + "=" * 60)
    results["direct_mcp"] = await test_direct_mcp_call()

    # Test 3: Agent manager MCP
    logger.info("\n" + "=" * 60)
    results["agent_manager"] = await test_agent_manager_mcp()

    # Test 4: Full decision flow
    logger.info("\n" + "=" * 60)
    results["decision_flow"] = await test_full_decision_flow()

    # Summary
    logger.info("\n" + "=" * 60)
    logger.info("🎯 DIAGNOSTIC SUMMARY")
    logger.info("=" * 60)

    for test_name, result in results.items():
        status = "✅ PASS" if result else "❌ FAIL"
        logger.info(f"{test_name.upper()}: {status}")

    logger.info("=" * 60)

    if not results["database"]:
        logger.error("🚨 PRIMARY ISSUE: Database queries are failing")
        logger.error("This is likely why MCP integration isn't working")
    elif not results["direct_mcp"]:
        logger.error("🚨 PRIMARY ISSUE: Direct MCP calls are failing")
        logger.error("Check if tushare MCP server is running and accessible")
    elif not results["agent_manager"]:
        logger.error("🚨 PRIMARY ISSUE: Agent Manager MCP integration is failing")
        logger.error("Check agent manager initialization and MCP integration setup")
    elif not results["decision_flow"]:
        logger.error("🚨 PRIMARY ISSUE: Decision flow with MCP is failing")
        logger.error(
            "This suggests MCP integration works but isn't being called in decisions"
        )
    else:
        logger.info("🎉 All tests passed! MCP integration should be working")


if __name__ == "__main__":
    asyncio.run(main())
