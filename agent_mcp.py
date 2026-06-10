"""Agent 通过 MCP 协议调用工具（异步版）"""
import os
import asyncio
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langgraph.prebuilt import create_react_agent
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from langchain_mcp_adapters.tools import load_mcp_tools

load_dotenv()

llm = ChatOpenAI(
    model="deepseek-chat",
    base_url="https://api.deepseek.com",
    api_key=os.getenv("DEEPSEEK_API_KEY"),
    temperature=0,
)


async def main():
    server_params = StdioServerParameters(command="python", args=["server.py"])

    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            tools = await load_mcp_tools(session)
            print(f"发现 {len(tools)} 个工具：{[t.name for t in tools]}")

            agent = create_react_agent(llm, tools)

            # 用 ainvoke 异步调用
            result = await agent.ainvoke({"messages": [("user", "北京天气怎么样？")]})
            print(f"\n🤖 回复：{result['messages'][-1].content}")

            result = await agent.ainvoke({"messages": [("user", "帮我算圆的面积，半径是10")]})
            print(f"\n🤖 回复：{result['messages'][-1].content}")


asyncio.run(main())