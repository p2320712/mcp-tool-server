"""MCP Client 封装 - stdio 模式"""
import asyncio
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


class MCPClient:
    def __init__(self):
        self.server_params = StdioServerParameters(
            command="python",
            args=["server.py"],
        )
        self.tools = []
        self.tools_schema = []

    async def discover_tools(self):
        async with stdio_client(self.server_params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                result = await session.list_tools()
                self.tools = result.tools
                self.tools_schema = [
                    {
                        "type": "function",
                        "function": {
                            "name": t.name,
                            "description": t.description,
                            "parameters": t.inputSchema,
                        }
                    }
                    for t in self.tools
                ]
                print(f"发现 {len(self.tools)} 个工具：{[t.name for t in self.tools]}")

    async def call_tool(self, name, args):
        try:
            async with stdio_client(self.server_params) as (read, write):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    result = await session.call_tool(name, args)
                    return result.content[0].text
        except Exception as e:
            return f"工具调用失败 [{name}]：{e}"

    def get_tools_schema(self):
        return self.tools_schema