from tools.data_analyzer import DataAnalyzerInput

# 正确调用
input_data = DataAnalyzerInput(
    action="read_data",
    file_path="data/sales_data.xlsx"
    
)

# 错误调用
try:
    input_data = DataAnalyzerInput(
        action="",
        file_path="data/sales_data.xlsx",
        
    )
except Exception as e:
    print(f"参数校验失败：{e}")