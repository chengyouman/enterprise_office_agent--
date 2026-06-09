from tools.calculator import CalculatorTool

# 创建工具实例
calculator = CalculatorTool()

# 测试用例
test_cases = [
    "2+3*4",
    "sqrt(16)",
    "sin(pi/2)",
    "log(e)",
    "10/0",
    "2**8",
]

print("=== 测试计算器工具 ===")
for expr in test_cases:
    print(f"\n输入: {expr}")
    result = calculator.invoke({"expression": expr})
    print(f"输出: {result}")