"""
任务规划器
根据用户指令自动拆解为多个子任务步骤
支持 LLM 智能规划和规则降级策略
"""
from typing import List, Dict, Any, Optional
import json
import logging
from langchain_community.llms import Tongyi
from config.settings import settings

logger = logging.getLogger(__name__)


class TaskPlanner:
    """任务规划器 - 将复杂任务拆解为可执行的步骤"""

    def __init__(self, llm: Optional[Tongyi] = None):
        self.llm = llm

    def plan(self, user_input: str, available_tools: List[str]) -> List[Dict[str, Any]]:
        """规划任务步骤：LLM 优先，失败时回退到规则"""
        # 1. LLM 优先
        if self.llm:
            llm_plan = self._llm_based_plan(user_input, available_tools)
            if llm_plan and len(llm_plan) > 0:
                # 验证计划格式有效性（每个步骤必须有 tool 字段）
                valid = all(isinstance(s, dict) and "tool" in s for s in llm_plan)
                if valid:
                    logger.info(f"LLM规划成功，共 {len(llm_plan)} 个步骤")
                    return llm_plan
                else:
                    logger.warning("LLM规划格式无效，降级到规则")
        # 2. 规则降级
        rule_plan = self._rule_based_plan(user_input)
        if rule_plan is not None:
            logger.info(f"规则匹配成功，共 {len(rule_plan)} 个步骤")
            return rule_plan
        # 3. 默认兜底
        return [{"tool": "knowledge_qa", "params": {"question": user_input}}]

    def _llm_based_plan(self, user_input: str, available_tools: List[str]) -> Optional[List[Dict[str, Any]]]:
        tools_str = ", ".join(available_tools)
        prompt = f"""你是一个任务规划专家。请将用户请求拆解为具体的工具调用步骤。

可用工具：{tools_str}

各工具参数格式：
- knowledge_qa: {{"question": "用户问题"}}
- document_generator: {{"doc_type": "report|meeting_notes|work_summary", "title": "标题", "auto_generate": true}}
- data_analyzer: {{"action": "read_data|clean_data|analyze|visualize|generate_report", "file_path": "data/sales_data.xlsx"}}
- api_tool: {{"action": "get_system_status|process_approval", "system": "OA|CRM"}}

规则：
1. 参数名严格使用上述格式（question 不是 query，doc_type 不是 template 或 type）
2. data_analyzer 的 file_path 默认用 "data/sales_data.xlsx"，不要编造其他文件名
3. 用户要生成PPT/幻灯片 → 先用 knowledge_qa 获取内容，再用 document_generator(doc_type="report")
4. 输出纯JSON数组，不要包含额外文字

用户请求：{user_input}
JSON步骤列表："""

        try:
            response = self.llm.invoke(prompt)
            start = response.find('[')
            end = response.rfind(']') + 1
            if start != -1 and end > start:
                json_str = response[start:end]
                tasks = json.loads(json_str)
                logger.info(f"LLM规划生成 {len(tasks)} 个步骤")
                return tasks
        except Exception as e:
            logger.error(f"LLM规划失败: {e}")
        return None

    def _extract_file_path(self, user_input: str) -> str:
        import re
        patterns = [
            r'文件路径\s*[：:]\s*([^\s]+)',
            r'path\s*[：:]\s*([^\s]+)',
            r'文件\s*[：:]\s*([^\s]+)',
            r'(?:分析|查看|处理|使用|打开|读取|路径)?[：:\s]*(\S+\.(xlsx|xls|csv))',
            r'([^\s]+\.(xlsx|xls|csv))',
        ]
        for pattern in patterns:
            match = re.search(pattern, user_input, re.IGNORECASE)
            if match:
                return match.group(1)
        return "data/sales_data.xlsx"

    def _rule_based_plan(self, user_input: str) -> List[Dict[str, Any]]:
        user_input_lower = user_input.lower()
        file_path = self._extract_file_path(user_input)

        # 知识库生成报告（先查知识库再生成文档）
        if ("生成" in user_input or "做" in user_input) and ("报告" in user_input or "文档" in user_input) and \
           ("知识库" in user_input or "制度" in user_input or "政策" in user_input or "公司" in user_input):
            return [
                {"tool": "knowledge_qa", "params": {"question": user_input}},
                {"tool": "document_generator", "params": {
                    "doc_type": "report", "title": "公司制度报告",
                    "auto_generate": True, "context": "{previous_result}"
                }}
            ]

        if "分析" in user_input and ("excel" in user_input_lower or "数据" in user_input_lower or "销售" in user_input_lower):
            return [
                {"tool": "data_analyzer", "params": {"action": "read_data", "file_path": file_path}},
                {"tool": "data_analyzer", "params": {"action": "clean_data"}},
                {"tool": "data_analyzer", "params": {"action": "analyze"}},
                {"tool": "data_analyzer", "params": {"action": "visualize"}},
                {"tool": "data_analyzer", "params": {"action": "generate_report", "auto_generate_doc": True}}
            ]
        elif "报告" in user_input and "生成" in user_input:
            return [
                {"tool": "data_analyzer", "params": {"action": "read_data", "file_path": file_path}},
                {"tool": "data_analyzer", "params": {"action": "analyze"}},
                {"tool": "document_generator", "params": {"doc_type": "report", "auto_generate": True, "title": "数据分析报告"}}
            ]
        elif "会议纪要" in user_input or "会议记录" in user_input:
            return [
                {"tool": "document_generator", "params": {
                    "doc_type": "meeting_notes", "title": "会议纪要",
                    "auto_generate": True, "context": user_input
                }}
            ]
        elif "工作总结" in user_input or "周报" in user_input or "月报" in user_input:
            return [
                {"tool": "document_generator", "params": {
                    "doc_type": "work_summary", "title": "工作总结",
                    "auto_generate": True, "context": user_input
                }}
            ]
        elif "审批" in user_input or "申请" in user_input:
            system = "OA"
            approval_type = "leave"
            if "报销" in user_input: approval_type = "expense"
            elif "合同" in user_input: approval_type = "contract"
            elif "采购" in user_input: approval_type = "purchase"
            elif "出差" in user_input: approval_type = "travel"
            elif "加班" in user_input: approval_type = "overtime"
            return [{"tool": "api_tool", "params": {
                "action": "process_approval", "system": system,
                "approval_type": approval_type, "use_mock": True
            }}]
        elif "oa" in user_input_lower or "crm" in user_input_lower:
            system = "OA" if "oa" in user_input_lower else "CRM"
            if "状态" in user_input or "查看" in user_input:
                return [{"tool": "api_tool", "params": {"action": "get_system_status", "system": system}}]
            elif "审批" in user_input or "申请" in user_input:
                return [{"tool": "api_tool", "params": {
                    "action": "process_approval", "system": system,
                    "approval_type": "leave", "use_mock": True
                }}]
        elif "知识" in user_input or "制度" in user_input or "政策" in user_input or "产品" in user_input:
            return [{"tool": "knowledge_qa", "params": {"question": user_input}}]
        else:
            # 无匹配规则，返回 None 走 LLM 兜底
            return None
