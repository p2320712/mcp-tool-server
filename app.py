"""Streamlit 前端 - MCP Agent 对话界面"""
import asyncio
import os
import streamlit as st
from langchain_core.messages import HumanMessage, ToolMessage
from langfuse.langchain import CallbackHandler
import nest_asyncio
nest_asyncio.apply()

from dotenv import load_dotenv

load_dotenv()


def init():
    if "agent" not in st.session_state:
        from agent_graph import mcp as graph_mcp, build as graph_build
        asyncio.run(graph_mcp.discover_tools())
        st.session_state.mcp = graph_mcp
        st.session_state.agent = graph_build()
        st.session_state.messages = []


def main():
    st.set_page_config(page_title="MCP Agent", page_icon="🤖")
    st.title("🤖 MCP Agent")

    init()
    mcp = st.session_state.mcp

    # 侧边栏：工具列表
    with st.sidebar:
        st.header("🔧 可用工具")
        for tool in mcp.tools:
            st.markdown(f"- **{tool.name}**：{tool.description}")

    # 显示对话历史
    for msg in st.session_state.messages:
        role = msg.get("role", "user")
        content = msg.get("content", "")
        icon = "🤖" if role == "assistant" else "👤"
        with st.chat_message(role, avatar=icon):
            st.markdown(content)

    # 用户输入
    if prompt := st.chat_input("输入消息..."):
        # 显示用户消息
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user", avatar="👤"):
            st.markdown(prompt)

        # 调用 Agent
        with st.chat_message("assistant", avatar="🤖"):
            with st.spinner("思考中..."):
                # 收集工具调用信息
                tool_info = []

                async def run():
                    handler = CallbackHandler()
                    result = await st.session_state.agent.ainvoke(
                        {
                            "messages": [HumanMessage(content=prompt)],
                            "tool_calls": [],
                            "needs_confirm": False,
                            "approved": True,  # Web 端默认自动执行
                        },
                        config={"callbacks": [handler]},
                    )
                    return result

                result = asyncio.run(run())

                # 检查是否有工具调用
                for msg in result["messages"]:
                    if hasattr(msg, "tool_calls") and msg.tool_calls:
                        for tc in msg.tool_calls:
                            tool_info.append(f"🔧 调用工具 `{tc['name']}`({tc['args']})")
                    if isinstance(msg, ToolMessage):
                        tool_info.append(f"✅ 结果：{msg.content}")

                # 显示工具调用过程
                if tool_info:
                    with st.expander("工具调用详情", expanded=True):
                        for info in tool_info:
                            st.markdown(info)

                # 显示最终回复
                reply = result["messages"][-1].content
                st.markdown(reply)
                st.session_state.messages.append({"role": "assistant", "content": reply})


if __name__ == "__main__":
    main()