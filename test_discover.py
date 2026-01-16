#!/usr/bin/env python3
import sys
import os

# Add backend directory to path
backend_path = os.path.join(os.path.dirname(__file__), "backend")
sys.path.insert(0, backend_path)

print(f"Backend path: {backend_path}")
print(f"Sys path: {sys.path[:3]}")

# Test if our service methods exist
try:
    from app.services.mcp_service import MCPService

    print("MCPService imported successfully")

    # Check if discover_tools method exists
    if hasattr(MCPService, "discover_tools"):
        print("discover_tools method exists")
    else:
        print("discover_tools method NOT found")

    # Check if discovery methods exist
    methods = [
        "_discover_stdio_tools",
        "_discover_http_tools",
        "_discover_sse_tools",
        "_discover_streamable_http_tools",
    ]
    for method in methods:
        if hasattr(MCPService, method):
            print(f"{method} method exists")
        else:
            print(f"{method} method NOT found")

except Exception as e:
    print(f"Error: {e}")
    import traceback

    traceback.print_exc()
