import os
from langchain_community.llms import Tongyi
from agent_core.agent import OfficeAgent
from tools.calculator import CalculatorTool
from tools.data_analyzer import DataAnalyzerTool

# 设置API密钥
os.environ["DASHSCOPE_API_KEY"] = "sk-你的密钥"

# 创建LLM实例
llm = Tongyi(
    model_name="qwen-plus",
    temperature=0.3,
    max_tokens=2000
)

# 创建Agent实例
agent = OfficeAgent(llm=llm, enable_planner=True)

# 注册工具
agent.register_tool(CalculatorTool())
agent.register_tool(DataAnalyzerTool())

print("=== 已注册的工具 ===")
for tool in agent.tool_registry.list_tools():
    print(f"- {tool.name}: {tool.description[:50]}...")

# 测试1：简单计算
print("\n=== 测试1：简单计算 ===")
result = agent.run("计算 25 的平方根")
print(f"回答: {result['output']}")

# 测试2：复杂计算
print("\n=== 测试2：复杂计算 ===")
result = agent.run("计算 sin(30度) + cos(60度)")
print(f"回答: {result['output']}")

# 测试3：自然语言问题
print("\n=== 测试3：自然语言问题 ===")
result = agent.run("如果一个正方形的边长是5，它的面积是多少？")
print(f"回答: {result['output']}")