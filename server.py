"""
MCP Tool Server - 第一个版本
提供一个工具：get_current_time
"""

from mcp.server.fastmcp import FastMCP
from datetime import datetime
import os
import sqlite3

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "demo.db")

def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""CREATE TABLE IF NOT EXISTS employees (
        id INTEGER PRIMARY KEY,
        name TEXT,
        department TEXT,
        salary REAL
    )""")
    c.execute("SELECT COUNT(*) FROM employees")
    if c.fetchone()[0] == 0:
        c.executemany("INSERT INTO employees VALUES (?,?,?,?)", [
            (1, "张三", "技术部", 15000),
            (2, "李四", "市场部", 12000),
            (3, "王五", "技术部", 18000),
            (4, "赵六", "人事部", 11000),
            (5, "钱七", "技术部", 20000),
        ])
    conn.commit()
    conn.close()

init_db()
# 创建 MCP Server 实例
mcp = FastMCP("my-tool-server")


@mcp.tool()
def get_current_time() -> str:
    """获取当前的日期和时间"""
    now = datetime.now()
    return now.strftime("%Y年%m月%d日 %H:%M:%S")


@mcp.tool()
def query_weather(city: str) -> str:
    """查询指定城市的当前天气（支持中文城市名，如：北京、上海、深圳）"""
    import httpx
    try:
        resp = httpx.get(f"https://wttr.in/{city}?format=3&lang=zh", timeout=10)
        return resp.text.strip()
    except Exception as e:
        return f"查询失败：{e}"


@mcp.tool()
def calculate(expression: str) -> str:
    """计算数学表达式（如：2+3*4, sqrt(16), 3.14*5**2）"""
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

@mcp.tool()
def query_database(sql: str) -> str:
    """查询 SQLite 数据库（只支持 SELECT 语句），示例表：employees(id, name, department, salary)"""
    sql_stripped = sql.strip().upper()
    if not sql_stripped.startswith("SELECT"):
        return "错误：仅支持 SELECT 查询"
    try:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        cursor = conn.execute(sql)
        rows = cursor.fetchall()
        columns = [desc[0] for desc in cursor.description]
        conn.close()
        if not rows:
            return "查询结果为空"
        result = [dict(zip(columns, row)) for row in rows]
        import json
        return json.dumps(result, ensure_ascii=False, indent=2)
    except Exception as e:
        return f"查询失败：{e}"


@mcp.resource("config://app-settings")
def get_app_settings() -> str:
    """获取应用配置信息"""
    import json
    settings = {
        "app_name": "my-tool-server",
        "version": "1.0.0",
        "tools": ["get_current_time", "query_weather", "calculate"],
        "description": "MCP 工具服务器，提供时间查询、天气查询、数学计算"
    }
    return json.dumps(settings, ensure_ascii=False, indent=2)



if __name__ == "__main__":
    mcp.run()