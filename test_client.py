"""简单 MCP Client - 测试我们的 Server"""
import asyncio
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def main():
    # 告诉客户端怎么启动我们的 Server
    server_params = StdioServerParameters(
        command="python",
        args=["server.py"],
    )

    # 连接 Server
    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            # 初始化连接
            await session.initialize()

            # 列出所有工具
            tools = await session.list_tools()
            print("可用工具：")
            for tool in tools.tools:
                print(f"  - {tool.name}: {tool.description}")

            # 调用 get_current_time
            result = await session.call_tool("get_current_time", {})
            print(f"\n调用结果：{result.content[0].text}")
            # 测试天气
            result = await session.call_tool("query_weather", {"city": "深圳"})
            print(f"深圳天气：{result.content[0].text}")

            # 测试计算
            result = await session.call_tool("calculate", {"expression": "3.14 * 5 ** 2"})
            print(f"计算结果：{result.content[0].text}")

asyncio.run(main())