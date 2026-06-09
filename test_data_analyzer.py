from tools.data_analyzer import DataAnalyzerTool
from inspect import getsource

# 创建工具实例
analyzer = DataAnalyzerTool()

# 读取数据
result = analyzer.invoke({
    "action": "read_data", 
    "file_path": "data/sales_data.xlsx"})
print(result)

# 继续之前的测试
result = analyzer.invoke(
    {
    "action": "clean_data"
    }
)
print(result)

result = analyzer.invoke({"action": "analyze"})
print(result)

result = analyzer.invoke({"action": "visualize"})
print(result)

result = analyzer.invoke({"action": "generate_report", "auto_generate_doc": True})
print(result)