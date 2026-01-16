#!/usr/bin/env python3
import sys
import os
import asyncio

# Add backend directory to path
backend_path = os.path.join(os.path.dirname(__file__), "backend")
sys.path.insert(0, backend_path)


async def test_api():
    try:
        # Import required modules
        from app.main import app
        from app.db.session import SessionLocal
        from app.services.mcp_service import MCPService
        from app.api.schemas import MCPServerCreate, MCPConnectionCreate, MCPToolCreate

        print("Creating test server...")

        # Create a test server first
        db = SessionLocal()
        service = MCPService(db)

        try:
            # Create test data
            server_data = MCPServerCreate(
                qualified_name="@test/api-test",
                display_name="API Test Server",
                connections=[
                    MCPConnectionCreate(connection_type="stdio", command="test")
                ],
                tools=[MCPToolCreate(name="test_tool")],
            )

            # Create the server
            created_server = service.create_server(server_data)
            server_id = created_server.server_id
            print(f"Created test server with ID: {server_id}")

            # Now test the discover_tools method directly
            print("Testing discover_tools method...")
            tools = service.discover_tools(server_id)
            print(f"Discovered tools: {tools}")

        except Exception as e:
            print(f"Error during test: {e}")
            import traceback

            traceback.print_exc()
        finally:
            db.close()

    except Exception as e:
        print(f"Setup error: {e}")
        import traceback

        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(test_api())
