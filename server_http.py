"""MCP Server - HTTP 传输模式（SSE）"""
from server import mcp

if __name__ == "__main__":
    mcp.run(transport="sse")