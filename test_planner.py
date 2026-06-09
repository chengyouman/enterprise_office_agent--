import os
from langchain_community.llms import Tongyi
from agent_core.planner import TaskPlanner

# 设置API密钥
os.environ["DASHSCOPE_API_KEY"] = "sk-你的密钥"

# 创建LLM实例
llm = Tongyi(
    model_name="qwen-plus",
    temperature=0.3,
    max_tokens=2000
)

# 创建规划器实例
planner = TaskPlanner(llm=llm)

# 测试用例
test_cases = [
    "帮我分析data/sales_data.xlsx文件，生成销售分析报告",
    "生成一份会议纪要",
    "帮我处理一个报销审批",
    "查询公司的差旅政策",
]

print("=== 测试规划器 ===\n")

for i, user_input in enumerate(test_cases, 1):
    print(f"测试用例 {i}: {user_input}")
    print("-" * 50)

    # 调用规划器
    available_tools = ["data_analyzer", "document_generator", "api_tool", "knowledge_qa"]
    plan = planner.plan(user_input, available_tools)

    # 打印结果
    print(f"生成 {len(plan)} 个步骤：")
    for j, step in enumerate(plan, 1):
        print(f"  步骤 {j}: {step['tool']}")
        print(f"    参数: {step['params']}")
    print()