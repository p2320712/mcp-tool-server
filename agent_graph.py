"""MCP Agent - 条件分支 + 人机协同"""
import asyncio
import os
from typing import Annotated
from typing_extensions import TypedDict

from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langchain_openai import ChatOpenAI
from langchain_core.messages import ToolMessage, HumanMessage
from dotenv import load_dotenv
from mcp_client import MCPClient
from langfuse.langchain import CallbackHandler
load_dotenv()


# ===== State =====
class AgentState(TypedDict):
    messages: Annotated[list, add_messages]
    tool_calls: list       # 待执行的工具调用
    needs_confirm: bool    # 是否需要用户确认
    approved: bool         # 用户是否批准


# ===== 初始化 =====
llm = ChatOpenAI(
    model="deepseek-chat",
    base_url="https://api.deepseek.com",
    api_key=os.getenv("DEEPSEEK_API_KEY"),
)
mcp = MCPClient()


# ===== Node 1: 思考（意图识别 + 工具选择）=====
async def think(state):
    response = await llm.bind_tools(mcp.get_tools_schema()).ainvoke(state["messages"])

    if response.tool_calls:
        return {
            "messages": [response],
            "tool_calls": response.tool_calls,
            "needs_confirm": True,
            
        }
    # 不需要工具，直接回复
    return {
        "messages": [response],
        "tool_calls": [],
        "needs_confirm": False,
        
    }


# ===== Node 2: 人机确认 =====
async def confirm(state):
    tool_calls = state["tool_calls"]

    print("\n" + "─" * 40)
    print("🔍 Agent 想调用工具：")
    for i, tc in enumerate(tool_calls, 1):
        print(f"  {i}. {tc['name']}({tc['args']})")

    choice = input("\n执行？(y/n): ").strip().lower()

    if choice == "y":
        return {"approved": True, "needs_confirm": False}

    # 拒绝：补 tool 消息保持对话一致，然后直接回答
    msgs = []
    for tc in tool_calls:
        msgs.append(ToolMessage(
            content="用户拒绝了此工具调用",
            tool_call_id=tc["id"],
        ))
    msgs.append(HumanMessage(content="请不用工具，直接回答"))
    return {
        "approved": False,
        "needs_confirm": False,
        "tool_calls": [],
        "messages": msgs,
    }


# ===== Node 3: 执行工具 =====
async def execute(state):
    tool_msgs = []
    for tc in state["tool_calls"]:
        print(f"  🔧 调用 {tc['name']}({tc['args']})...")
        result = await mcp.call_tool(tc["name"], tc["args"])
        print(f"  ✅ {result}")
        tool_msgs.append(ToolMessage(content=result, tool_call_id=tc["id"]))
    return {"messages": tool_msgs}


# ===== Node 4: 总结回复 =====
async def respond(state):
    reply = await llm.ainvoke(state["messages"])
    return {"messages": [reply]}


# ===== 条件路由 =====
def after_think(state):
    if not state["tool_calls"]:
        return "respond"
    if state["approved"]:       # Web 模式，已预批准，跳过确认
        return "execute"
    if state["needs_confirm"]:
        return "confirm"
    return "execute"

def after_confirm(state):
    return "execute" if state["approved"] else "respond"


# ===== 构建图 =====
def build():
    g = StateGraph(AgentState)

    g.add_node("think", think)
    g.add_node("confirm", confirm)
    g.add_node("execute", execute)
    g.add_node("respond", respond)

    # 流程边
    g.add_edge(START, "think")
    g.add_conditional_edges("think", after_think, {
        "confirm": "confirm",
        "execute": "execute",
        "respond": "respond",
    })
    g.add_conditional_edges("confirm", after_confirm, {
        "execute": "execute",
        "respond": "respond",
    })
    g.add_edge("execute", "respond")
    g.add_edge("respond", END)

    return g.compile()


# ===== 主循环 =====
async def main():
    await mcp.discover_tools()
    agent = build()

    print("\n🤖 Agent 启动（条件分支 + 人机协同）")
    print("输入 quit 退出\n")

    while True:
        q = input("你: ").strip()
        if q.lower() in ("quit", "exit", "q"):
            break
        if not q:
            continue

        handler = CallbackHandler()

        result = await agent.ainvoke(
    {
        "messages": [HumanMessage(content=q)],
        "tool_calls": [],
        "needs_confirm": False,
        "approved": False,
    },
    config={"callbacks": [handler]},
)

        print(f"\n🤖 {result['messages'][-1].content}\n")


if __name__ == "__main__":
    asyncio.run(main())