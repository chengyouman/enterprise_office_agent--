import os
from dotenv import load_dotenv
from langchain_community.llms import Tongyi

load_dotenv()
api_key = os.getenv("DASHSCOPE_API_KEY")

# 创建大模型实例
llm = Tongyi(
    model_name="qwen-plus",
    api_key=api_key,
    temperature=0.7,
    max_tokens=2000,
    
)
# 简单调用
response = llm.invoke("解释一下什么是langchain？")
print(response)