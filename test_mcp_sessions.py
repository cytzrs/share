#!/usr/bin/env python3
"""
Test different MCP session management approaches
"""

import asyncio
import httpx
import json


async def test_mcp_sessions():
    """Test different MCP session approaches"""

    mcp_url = "http://127.0.0.1:19899/mcp"

    print("=== Testing Different MCP Session Approaches ===")

    # Test 1: Check what the initialization response contains
    print("\n1. Testing initialization response structure...")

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

    async with httpx.AsyncClient(timeout=10.0) as client:
        init_response = await client.post(
            mcp_url,
            json=init_request,
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json, text/event-stream",
            },
        )

        print(f"Init response status: {init_response.status_code}")
        print(f"Init response headers: {dict(init_response.headers)}")
        print(f"Init response text: {init_response.text[:500]}...")

        # Parse the response
        lines = init_response.text.strip().split("\n")
        for line in lines:
            if line.startswith("data: "):
                json_data = line[6:]  # Remove 'data: ' prefix
                try:
                    init_result = json.loads(json_data)
                    print(f"Parsed init result: {json.dumps(init_result, indent=2)}")

                    # Look for session-related info
                    if "result" in init_result:
                        result = init_result["result"]
                        print(f"Init result keys: {list(result.keys())}")

                        if "sessionId" in result:
                            print(f"Found sessionId in result: {result['sessionId']}")
                        if "capabilities" in result:
                            caps = result["capabilities"]
                            print(f"Capabilities keys: {list(caps.keys())}")
                            if "sessionId" in caps:
                                print(
                                    f"Found sessionId in capabilities: {caps['sessionId']}"
                                )

                except json.JSONDecodeError as e:
                    print(f"Failed to parse JSON: {e}")
                break

    # Test 2: Try tool call without session ID
    print("\n2. Testing tool call without session...")

    tool_request = {
        "jsonrpc": "2.0",
        "id": "test_tool_no_session",
        "method": "tools/call",
        "params": {
            "name": "get_index_daily",
            "arguments": {"ts_code": "000001.SH"},
        },
    }

    async with httpx.AsyncClient(timeout=10.0) as client:
        tool_response = await client.post(
            mcp_url,
            json=tool_request,
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json, text/event-stream",
            },
        )

        print(f"Tool response status: {tool_response.status_code}")
        print(f"Tool response: {tool_response.text[:300]}...")

    # Test 3: Try session/initialize method
    print("\n3. Testing session/initialize method...")

    session_request = {
        "jsonrpc": "2.0",
        "id": "test_session",
        "method": "session/initialize",
        "params": {
            "sessionId": "test_session_123",
        },
    }

    async with httpx.AsyncClient(timeout=10.0) as client:
        session_response = await client.post(
            mcp_url,
            json=session_request,
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json, text/event-stream",
            },
        )

        print(f"Session response status: {session_response.status_code}")
        print(f"Session response: {session_response.text[:300]}...")

    # Test 4: Try tools/list to see available tools
    print("\n4. Testing tools/list...")

    list_request = {
        "jsonrpc": "2.0",
        "id": "test_list",
        "method": "tools/list",
    }

    async with httpx.AsyncClient(timeout=10.0) as client:
        list_response = await client.post(
            mcp_url,
            json=list_request,
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json, text/event-stream",
            },
        )

        print(f"List response status: {list_response.status_code}")
        print(f"List response: {list_response.text[:500]}...")

    # Test 5: Try with session from initialization (if found)
    print("\n5. Testing with session from init response...")

    # Try to extract session from init if available
    session_id = "temp_session_123"  # fallback

    tool_request_with_session = {
        "jsonrpc": "2.0",
        "id": "test_tool_with_session",
        "method": "tools/call",
        "params": {
            "name": "get_index_daily",
            "arguments": {"ts_code": "000001.SH"},
            "sessionId": session_id,
        },
    }

    async with httpx.AsyncClient(timeout=10.0) as client:
        tool_with_session_response = await client.post(
            mcp_url,
            json=tool_request_with_session,
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json, text/event-stream",
            },
        )

        print(
            f"Tool with session response status: {tool_with_session_response.status_code}"
        )
        print(f"Tool with session response: {tool_with_session_response.text[:300]}...")


if __name__ == "__main__":
    asyncio.run(test_mcp_sessions())
