"""LangGraph Agent - 第一个版本，先用 Python 函数当工具"""
import os
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langgraph.prebuilt import create_react_agent
from langchain_core.tools import tool

# 加载环境变量
load_dotenv()

# 用 DeepSeek 做 LLM（兼容 OpenAI 接口）
llm = ChatOpenAI(
    model="deepseek-chat",
    base_url="https://api.deepseek.com",
    api_key=os.getenv("DEEPSEEK_API_KEY"),
    temperature=0,
)


# 定义工具（先写 Python 函数，Day 4 再接 MCP）
@tool
def get_current_time() -> str:
    """获取当前的日期和时间"""
    from datetime import datetime
    return datetime.now().strftime("%Y年%m月%d日 %H:%M:%S")


@tool
def query_weather(city: str) -> str:
    """查询指定城市的当前天气"""
    import httpx
    try:
        resp = httpx.get(f"https://wttr.in/{city}?format=3&lang=zh", timeout=10)
        return resp.text.strip()
    except Exception as e:
        return f"查询失败：{e}"


@tool
def calculate(expression: str) -> str:
    """计算数学表达式"""
    import math
    allowed = {
        "abs": abs, "round": round, "min": min, "max": max,
        "sqrt": math.sqrt, "pow": pow, "pi": math.pi, "e": math.e,
    }
    try:
        result = eval(expression, {"__builtins__": {}}, allowed)
        return f"{expression} = {result}"
    except Exception as e:
        return f"计算失败：{e}"


# 创建 Agent（一行搞定！LangGraph 的 create_react_agent 封装了状态机）
agent = create_react_agent(llm, [get_current_time, query_weather, calculate])


if __name__ == "__main__":
    # 测试
    questions = [
        "现在几点了？",
        "深圳天气怎么样？",
        "帮我算一下 3.14 * 5 的平方",
    ]

    for q in questions:
        print(f"\n{'='*50}")
        print(f"问题：{q}")
        print(f"{'='*50}")
        result = agent.invoke({"messages": [("user", q)]})
        # 取最后一条 AI 回复
        for msg in result["messages"]:
            if hasattr(msg, "content") and msg.content:
                if msg.type == "ai" and not hasattr(msg, "tool_calls"):
                    pass
                if msg.type == "tool":
                    print(f"  🔧 工具返回：{msg.content}")
        # 最终回复
        print(f"🤖 回复：{result['messages'][-1].content}")