"""
计算器工具
支持基本数学运算和表达式计算
"""
from typing import Type
from pydantic import BaseModel, Field
import math
import logging
from .base import BaseTool

logger = logging.getLogger(__name__)

class CalculatorInput(BaseModel):
    """计算机输入参数"""
    expression: str = Field(description="要计算的数学表达式，如: 2+3*4, sqrt(16), sin(3.14)")

class CalculatorTool(BaseTool):
    """
    计算器工具
    
    支持的运算：
    - 基本运算：+、-、*、/、%、**（幂运算）
    - 数学函数：sqrt、sin、cos、tan、log、log10、exp、abs、round
    - 常量：pi、e
    """
    # ✅【只加了这两行！】
    name: str = "calculator"
    description: str = "用于计算数学表达式，支持加减乘除、平方、三角函数、对数等"
    
    args_schema: Type[BaseModel] = CalculatorInput

    def _execute(self, expression: str) -> str:
        """执行计算"""
        try:
            # 定义安全的全局变量（只包含允许的函数和常量）
            safe_globals = {
                'sqrt': math.sqrt,
                'sin': math.sin,
                'cos': math.cos,
                'tan': math.tan,
                'log': math.log,
                'log10': math.log10,
                'exp': math.exp,
                'abs': abs,
                'round': round,
                'pi': math.pi,
                'e': math.e,
            }

            # 执行表达式计算
            result = eval(expression, safe_globals, {})

            # 检查结果是否为数字
            if isinstance(result, (int, float)):
                # 格式化输出，避免科学计数法
                if abs(result) >= 1e10 or (abs(result) < 1e-6 and result != 0):
                    return f"计算结果: {result}"
                else:
                    # 去除末尾多余的.0
                    if result == int(result):
                        return f"计算结果: {int(result)}"
                    else:
                        return f"计算结果: {result}"
            else:
                return f"计算结果: {result}"
                
        except SyntaxError:
            return f"表达式语法错误，请检查表达式格式: {expression}"
        except ZeroDivisionError:
            return "除数不能为零"
        except Exception as e:
            logger.error(f"计算失败: {e}")
            return f"计算失败: {str(e)}"