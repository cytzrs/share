#!/usr/bin/env python3
"""
Simplified MCP Integration Diagnostic
Focus on core functionality to identify why MCP calls aren't happening
"""

import asyncio
import logging
import sys
import os
from datetime import datetime

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "backend"))

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def test_database_connection():
    """Test if we can connect to database and query MCP servers"""
    logger.info("=== Testing Database Connection ===")

    try:
        from app.core.config import settings
        from sqlalchemy import create_engine, text
        from sqlalchemy.orm import sessionmaker

        logger.info(f"Database URL: {settings.DATABASE_URL}")
        engine = create_engine(settings.DATABASE_URL, pool_pre_ping=True)
        SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

        db = SessionLocal()

        # Test basic connection
        result = db.execute(text("SELECT 1")).scalar()
        logger.info(f"✅ Database connection successful, test query result: {result}")

        # Query MCP servers using raw SQL to avoid model issues
        mcp_servers_query = """
        SELECT server_id, server_name, display_name, url, protocol_version, is_enabled, is_active
        FROM mcp_servers 
        WHERE is_enabled = 1 AND is_active = 1
        """

        servers = db.execute(text(mcp_servers_query)).fetchall()
        logger.info(f"✅ Found {len(servers)} enabled MCP servers")

        for server in servers:
            logger.info(f"  Server: {server.display_name} - {server.url}")

        db.close()
        return len(servers) > 0

    except Exception as e:
        logger.error(f"❌ Database connection failed: {e}")
        import traceback

        traceback.print_exc()
        return False


async def test_mcp_service_class():
    """Test if we can create and use the MCP integration class"""
    logger.info("=== Testing MCP Service Class ===")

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

        # Create MCP integration
        mcp_integration = MCPAgentIntegration(db)
        logger.info(f"✅ MCP integration created: {type(mcp_integration)}")

        # Check available methods
        methods = [
            method for method in dir(mcp_integration) if not method.startswith("_")
        ]
        logger.info(f"Available methods: {methods}")

        # Test specific methods
        if hasattr(mcp_integration, "get_enabled_mcp_servers"):
            logger.info("✅ get_enabled_mcp_servers method exists")
            servers = await mcp_integration.get_enabled_mcp_servers()
            logger.info(f"✅ get_enabled_mcp_servers returned {len(servers)} servers")

            if servers:
                server = servers[0]
                logger.info(
                    f"  First server: {server.display_name} - {server.qualified_name}"
                )

                # Test connections
                if hasattr(server, "connections") and server.connections:
                    conn = server.connections[0]
                    logger.info(f"  Connection: {conn.command}")
                else:
                    logger.warning("  No connections found")
        else:
            logger.error("❌ get_enabled_mcp_servers method not found")
            return False

        if hasattr(mcp_integration, "call_smart_mcp_for_placeholders"):
            logger.info("✅ call_smart_mcp_for_placeholders method exists")

            # Test placeholder-based calls
            placeholders = ["{{market_overview}}"]
            result = await mcp_integration.call_smart_mcp_for_placeholders(
                agent_id="test_agent", placeholders=placeholders, context_data=None
            )
            logger.info(f"✅ call_smart_mcp_for_placeholders result: {result}")
            return result.get("success", False)
        else:
            logger.error("❌ call_smart_mcp_for_placeholders method not found")
            return False

    except Exception as e:
        logger.error(f"❌ MCP service class test failed: {e}")
        import traceback

        traceback.print_exc()
        return False
    finally:
        if db:
            try:
                db.close()
            except:
                pass


async def test_tushare_mcp_direct():
    """Test direct HTTP call to tushare MCP service"""
    logger.info("=== Testing Tushare MCP Direct HTTP Call ===")

    try:
        import httpx
        import json

        # Test connection to tushare MCP service
        mcp_url = "http://127.0.0.1:19899/mcp"

        # Test if service is running
        async with httpx.AsyncClient(timeout=10.0) as client:
            logger.info(f"Testing connection to: {mcp_url}")

            # Test basic connectivity
            try:
                response = await client.get(mcp_url)
                logger.info(f"GET response: {response.status_code}")
            except Exception as e:
                logger.warning(f"GET request failed: {e}")

            # Test MCP initialize request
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

            logger.info("Sending MCP initialize request...")
            init_response = await client.post(
                mcp_url,
                json=init_request,
                headers={
                    "Content-Type": "application/json",
                    "Accept": "application/json, text/event-stream",
                },
            )

            logger.info(f"Initialize response status: {init_response.status_code}")

            if init_response.status_code == 200:
                logger.info(f"Initialize response: {init_response.text[:200]}...")

                # Test a simple tool call
                tool_request = {
                    "jsonrpc": "2.0",
                    "id": "test_tool",
                    "method": "tools/call",
                    "params": {
                        "name": "get_index_daily",
                        "arguments": {"ts_code": "000001.SH"},
                    },
                }

                logger.info("Sending tool call request...")
                tool_response = await client.post(
                    mcp_url,
                    json=tool_request,
                    headers={
                        "Content-Type": "application/json",
                        "Accept": "application/json, text/event-stream",
                    },
                )

                logger.info(f"Tool response status: {tool_response.status_code}")
                logger.info(f"Tool response: {tool_response.text[:500]}...")

                return True
            else:
                logger.error(f"Initialize failed: {init_response.text}")
                return False

    except Exception as e:
        logger.error(f"❌ Direct tushare MCP test failed: {e}")
        import traceback

        traceback.print_exc()
        return False


async def test_agent_manager_creation():
    """Test if we can create agent manager with MCP integration"""
    logger.info("=== Testing Agent Manager Creation ===")

    db = None
    try:
        from app.ai.agent_manager import ModelAgentManager
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker
        from app.core.config import settings

        # Create database session
        engine = create_engine(settings.DATABASE_URL, pool_pre_ping=True)
        SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
        db = SessionLocal()

        # Create agent manager
        manager = ModelAgentManager(db=db)
        logger.info(f"✅ Agent manager created: {type(manager)}")

        # Check for MCP integration
        if hasattr(manager, "mcp_integration"):
            logger.info("✅ mcp_integration attribute exists")
            logger.info(f"  Type: {type(manager.mcp_integration)}")

            # Check methods
            mcp_methods = [
                method
                for method in dir(manager.mcp_integration)
                if not method.startswith("_")
            ]
            logger.info(f"  Available methods: {mcp_methods}")

            return True
        else:
            logger.error("❌ mcp_integration attribute not found")
            return False

    except Exception as e:
        logger.error(f"❌ Agent manager creation failed: {e}")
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
    """Run simplified diagnostic tests"""
    logger.info("🚀 Starting Simplified MCP Diagnostic")
    logger.info(f"Timestamp: {datetime.now()}")

    results = {}

    # Test 1: Database connection
    logger.info("\n" + "=" * 60)
    results["database"] = await test_database_connection()

    # Test 2: MCP service class
    logger.info("\n" + "=" * 60)
    results["mcp_service"] = await test_mcp_service_class()

    # Test 3: Direct tushare MCP call
    logger.info("\n" + "=" * 60)
    results["tushare_direct"] = await test_tushare_mcp_direct()

    # Test 4: Agent manager creation
    logger.info("\n" + "=" * 60)
    results["agent_manager"] = await test_agent_manager_creation()

    # Summary
    logger.info("\n" + "=" * 60)
    logger.info("🎯 SIMPLIFIED DIAGNOSTIC SUMMARY")
    logger.info("=" * 60)

    for test_name, result in results.items():
        status = "✅ PASS" if result else "❌ FAIL"
        logger.info(f"{test_name.upper()}: {status}")

    logger.info("=" * 60)

    if results["database"]:
        logger.info("✅ Database connectivity is working")
    else:
        logger.error("🚨 Database connectivity is broken")

    if results["tushare_direct"]:
        logger.info("✅ Tushare MCP service is responding")
    else:
        logger.error("🚨 Tushare MCP service is not responding")

    if results["mcp_service"]:
        logger.info("✅ MCP service integration is working")
    else:
        logger.error("🚨 MCP service integration has issues")

    if results["agent_manager"]:
        logger.info("✅ Agent manager can be created with MCP integration")
    else:
        logger.error("🚨 Agent manager creation failed")


if __name__ == "__main__":
    asyncio.run(main())
