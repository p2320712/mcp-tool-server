"""MCP Client - HTTP 传输模式测试"""
import asyncio
from mcp import ClientSession
from mcp.client.sse import sse_client


async def main():
    # 连接 HTTP 模式的 MCP Server
    async with sse_client("http://127.0.0.1:8000/sse") as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            # 列出工具
            tools = await session.list_tools()
            print("可用工具：")
            for tool in tools.tools:
                print(f"  - {tool.name}: {tool.description}")

            # 列出资源
            resources = await session.list_resources()
            print("\n可用资源：")
            for res in resources.resources:
                print(f"  - {res.uri}: {res.name}")

            # 读取资源
            result = await session.read_resource("config://app-settings")
            print(f"\n配置信息：{result.contents[0].text}")

            # 调用天气工具
            result = await session.call_tool("query_weather", {"city": "深圳"})
            print(f"\n深圳天气：{result.content[0].text}")

            # 调用计算工具
            result = await session.call_tool("calculate", {"expression": "sqrt(144)"})
            print(f"\n计算结果：{result.content[0].text}")


asyncio.run(main())