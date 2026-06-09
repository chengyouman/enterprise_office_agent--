import os
from dotenv import load_dotenv
from langchain_community.llms import Tongyi
from langchain.tools import Tool

from agent_core.agent import OfficeAgent
from tools.knowledge_qa_tool import KnowledgeQATool

load_dotenv()
api_key = os.getenv("DASHSCOPE_API_KEY")


# 创建llm实例
llm = Tongyi(
    api_key=api_key, 
    model_name="qwen-plus")

# 创建agent实例
agent = OfficeAgent(llm=llm, enable_planner=True)

#注册工具
def hello_tool(name: str) -> str:
    return f"你好, {name}。我是白泽很高兴认识你!"

Tool = Tool(
    name="hello",
    func=hello_tool,
    description="指定的用户打招呼，输入参数是人的名字",
    
)

agent.register_tool(Tool)

#使用agent
print("==============测试简单的任务===================")
result = agent.run("向张三打招呼")
print("回答",result["output"])
print("中间步骤",result["intermediate_steps"])

print("==============测试复杂任务===================")
print("\n=== 测试复杂任务 ===")
result = agent.run("帮我分析一下这个任务")
print(f"回答: {result['output']}")
print(f"是否使用规划器: {result.get('planned', False)}")

# 测试记忆功能
session_id = "test_session_001"

# 第一次对话
result1 = agent.run("我叫李四", session_id=session_id)
print(f"第一次回答: {result1['output']}")

# 第二次对话，Agent应该记住用户的名字
result2 = agent.run("我是谁？", session_id=session_id)
print(f"第二次回答: {result2['output']}")