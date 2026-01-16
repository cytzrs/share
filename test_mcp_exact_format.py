#!/usr/bin/env python3
"""
Test exact MCP request format with session ID
"""

import asyncio
import httpx
import json


async def test_exact_mcp_format():
    """Test exact MCP request format"""

    mcp_url = "http://127.0.0.1:19899/mcp"

    print("=== Testing Exact MCP Request Format ===")

    # Step 1: Get session ID
    print("\n1. Getting session ID...")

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

        # Extract session ID from headers
        session_id = init_response.headers.get("mcp-session-id")
        print(f"Session ID from headers: {session_id}")

        if not session_id:
            print("No session ID found!")
            return

        # Parse init response
        lines = init_response.text.strip().split("\n")
        for line in lines:
            if line.startswith("data: "):
                json_data = line[6:]
                try:
                    init_result = json.loads(json_data)
                    print(f"Init result: {json.dumps(init_result, indent=2)}")
                except:
                    pass
                break

    # Step 2: Test different request formats
    print(f"\n2. Testing different request formats with session_id: {session_id}")

    # Test format 1: sessionId in params
    print("\nFormat 1: sessionId in params")
    request1 = {
        "jsonrpc": "2.0",
        "id": "test_tool_1",
        "method": "tools/call",
        "params": {
            "name": "get_index_daily",
            "arguments": {"ts_code": "000001.SH"},
            "sessionId": session_id,
        },
    }

    print(f"Request: {json.dumps(request1, indent=2)}")

    async with httpx.AsyncClient(timeout=10.0) as client:
        response1 = await client.post(
            mcp_url,
            json=request1,
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json, text/event-stream",
            },
        )

        print(f"Response status: {response1.status_code}")
        print(f"Response: {response1.text[:300]}...")

    # Test format 2: sessionId at top level
    print("\nFormat 2: sessionId at top level")
    request2 = {
        "jsonrpc": "2.0",
        "id": "test_tool_2",
        "method": "tools/call",
        "sessionId": session_id,
        "params": {
            "name": "get_index_daily",
            "arguments": {"ts_code": "000001.SH"},
        },
    }

    print(f"Request: {json.dumps(request2, indent=2)}")

    async with httpx.AsyncClient(timeout=10.0) as client:
        response2 = await client.post(
            mcp_url,
            json=request2,
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json, text/event-stream",
            },
        )

        print(f"Response status: {response2.status_code}")
        print(f"Response: {response2.text[:300]}...")

    # Test format 3: sessionId in headers
    print("\nFormat 3: sessionId in HTTP headers")
    request3 = {
        "jsonrpc": "2.0",
        "id": "test_tool_3",
        "method": "tools/call",
        "params": {
            "name": "get_index_daily",
            "arguments": {"ts_code": "000001.SH"},
        },
    }

    print(f"Request: {json.dumps(request3, indent=2)}")

    async with httpx.AsyncClient(timeout=10.0) as client:
        response3 = await client.post(
            mcp_url,
            json=request3,
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json, text/event-stream",
                "mcp-session-id": session_id,
            },
        )

        print(f"Response status: {response3.status_code}")
        print(f"Response: {response3.text[:300]}...")

    # Test format 4: tools/list first, then tools/call with same session
    print("\nFormat 4: tools/list first, then tools/call")

    # First call tools/list to get available tools
    list_request = {
        "jsonrpc": "2.0",
        "id": "test_list",
        "method": "tools/list",
        "params": {},
        "sessionId": session_id,
    }

    print(f"List request: {json.dumps(list_request, indent=2)}")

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

        # Now try tools/call with same session
        call_request = {
            "jsonrpc": "2.0",
            "id": "test_tool_4",
            "method": "tools/call",
            "params": {
                "name": "get_index_daily",
                "arguments": {"ts_code": "000001.SH"},
            },
            "sessionId": session_id,
        }

        print(f"Call request: {json.dumps(call_request, indent=2)}")

        call_response = await client.post(
            mcp_url,
            json=call_request,
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json, text/event-stream",
            },
        )

        print(f"Call response status: {call_response.status_code}")
        print(f"Call response: {call_response.text[:300]}...")


if __name__ == "__main__":
    asyncio.run(test_exact_mcp_format())
