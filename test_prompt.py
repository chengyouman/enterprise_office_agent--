from langchain.prompts import PromptTemplate

#定义模板
template = """
    你是一个专业{role}。请根据以下信息，以{company}撰写一份{documment_type}。

要求：
1. 使用{style}风格
2. 内容要{requirement}

主题：{topic}
"""

#创建prompt模板对象
prompt = PromptTemplate(
    input_variables=["role", "company", "documment_type", "style", "requirement", "topic"], 
    template=template
    )
#填充模板
formatted_prompt = prompt.format(
    role="财务分析师",
    company="白泽科技公司",
    documment_type="年度报告", 
    style="正式商务", 
    requirement="数据详实，分析深入", 
    topic="2023年财务分析")
print(formatted_prompt)