import os
from dotenv import load_dotenv
import dashscope  # 必须导入这个！
from dashscope import Generation

# 加载环境变量
load_dotenv()
api_key = os.getenv("DASHSCOPE_API_KEY")

# ✅ 正确设置 KEY 的方式！
dashscope.api_key = api_key

#测试不同的temperature值
temperatures = [0.0, 0.3, 0.7, 1.0]
prompt = "给我一个关于人工智能的创意标题"

for temp in temperatures:
    print("=============================================================================")
    gen = Generation.call(
        model="qwen-plus"
        , prompt=prompt
        , temperature=temp
    )
    print(gen.output.text)