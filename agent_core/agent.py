"""
核心Agent封装
基于LangChain ReAct Agent，集成记忆、工具调用、反思功能
支持复杂任务的自动规划与多步骤执行
"""
import os
import uuid
from typing import Optional, List, Dict, Any
import logging

from langchain.agents import AgentExecutor, create_react_agent
from langchain_community.llms import Tongyi
from langchain.prompts import PromptTemplate
from langchain.memory import ConversationBufferWindowMemory

from config.settings import settings
from .memory_manager import MemoryManager
from .tool_registry import ToolRegistry
from .reflection import Reflection
from .planner import TaskPlanner

logger = logging.getLogger(__name__)


class CustomConversationMemory(ConversationBufferWindowMemory):
    """扩展记忆类"""
    memory_manager: MemoryManager = None
    session_id: str = ""

    class Config:
        arbitrary_types_allowed = True

    def save_context(self, inputs: dict, outputs: dict) -> None:
        output_text = outputs.get("output", "")
        clean_outputs = {"output": output_text}
        super().save_context(inputs, clean_outputs)
        if self.memory_manager:
            user_input = inputs.get("input", "")
            if user_input:
                self.memory_manager.add_message(self.session_id, "user", user_input)
            if output_text:
                self.memory_manager.add_message(self.session_id, "assistant", output_text)


class OfficeAgent:
    REACT_TEMPLATE = """你是一个企业智能办公助手，能够使用各种工具帮助用户完成办公任务。

你可以使用的工具有：
{tools}

工具名称列表：{tool_names}

请严格按照以下格式回答：

Question: 用户的问题
Thought: 思考需要做什么
Action: 要使用的工具名称（必须是 [{tool_names}] 中的一个）
Action Input: 工具的输入参数（JSON格式）
Observation: 工具返回的结果
... (这个 Thought/Action/Action Input/Observation 可以重复多次)
Thought: 我现在知道最终答案了
Final Answer: 对用户的最终回复

历史对话：
{chat_history}

Question: {input}
Thought: {agent_scratchpad}"""

    def __init__(self, llm: Optional[Tongyi] = None, enable_planner: bool = True):
        if llm:
            self.llm = llm
        else:
            self._init_llm()

        self.memory_manager = MemoryManager()
        self.tool_registry = ToolRegistry()
        self.reflection = Reflection(self.llm)
        self.agent_executor: Optional[AgentExecutor] = None
        self.enable_planner = enable_planner and (self.llm is not None)
        if self.enable_planner:
            self.task_planner = TaskPlanner(self.llm)
        logger.info(f"OfficeAgent初始化完成，Planner模式: {'开启' if self.enable_planner else '关闭'}")

    def _init_llm(self):
        if settings.DASHSCOPE_API_KEY:
            os.environ["DASHSCOPE_API_KEY"] = settings.DASHSCOPE_API_KEY
            self.llm = Tongyi(
                model_name=settings.LLM_MODEL_NAME,
                temperature=settings.LLM_TEMPERATURE,
                max_tokens=settings.LLM_MAX_TOKENS,
                dashscope_api_key=settings.DASHSCOPE_API_KEY,
                streaming=False,
            )
            logger.info(f"LLM初始化成功，模型: {settings.LLM_MODEL_NAME}")
        else:
            logger.warning("未配置API Key")
            self.llm = None

    def register_tool(self, tool):
        self.tool_registry.register(tool)

    def register_tools(self, tools: List):
        self.tool_registry.register_many(tools)

    def _create_agent_executor(self, session_id: str) -> AgentExecutor:
        tools = self.tool_registry.list_tools()
        if not tools:
            raise ValueError("没有注册任何工具")

        prompt = PromptTemplate.from_template(self.REACT_TEMPLATE)
        memory = CustomConversationMemory(
            memory_key="chat_history",
            return_messages=False,
            input_key="input",
            k=settings.SHORT_TERM_MEMORY_MAX_LENGTH,
            memory_manager=self.memory_manager,
            session_id=session_id
        )

        history = self.memory_manager.get_messages(session_id)
        for msg in history:
            if msg["role"] == "user":
                memory.chat_memory.add_user_message(msg["content"])
            else:
                memory.chat_memory.add_ai_message(msg["content"])

        agent = create_react_agent(llm=self.llm, tools=tools, prompt=prompt)
        executor = AgentExecutor(
            agent=agent, tools=tools, memory=memory,
            verbose=settings.DEBUG, handle_parsing_errors=True,
            max_iterations=8, return_intermediate_steps=True
        )
        return executor

    def _is_complex_task(self, user_input: str) -> bool:
        complex_keywords = ["分析", "报告", "生成", "图表", "可视化", "工作总结", "会议纪要", "审批"]
        return any(kw in user_input for kw in complex_keywords)

    def _execute_planned_task(self, user_input: str, session_id: str,
                               user_id: Optional[str] = None) -> Dict[str, Any]:
        available_tools = self.tool_registry.get_tool_names()
        task_steps = self.task_planner.plan(user_input, available_tools)
        if not task_steps:
            return self._execute_single_step(user_input, session_id, user_id)

        logger.info(f"任务规划成功，共 {len(task_steps)} 个步骤")
        all_steps = []
        final_output = ""
        previous_result = ""

        for i, step in enumerate(task_steps):
            tool_name = step.get("tool")
            params = dict(step.get("params", {}))
            # 替换 {previous_result} 占位符
            for k, v in params.items():
                if isinstance(v, str) and "{previous_result}" in v:
                    params[k] = v.replace("{previous_result}", previous_result or user_input)
            logger.info(f"执行步骤 {i+1}/{len(task_steps)}: {tool_name}")

            tool = self.tool_registry.get_tool(tool_name)
            if not tool:
                error_msg = f"错误：未找到工具 {tool_name}"
                all_steps.append({"step": i+1, "tool": tool_name, "error": error_msg})
                final_output += f"\n[步骤{i+1} 失败] {error_msg}"
                continue

            try:
                # LLM 编造的 file_path 不存在 → 自动换成默认路径
                if tool_name == "data_analyzer" and "file_path" in params:
                    fp = params["file_path"]
                    if not os.path.exists(fp):
                        default_fp = settings.DEFAULT_DATA_PATH
                        if os.path.exists(default_fp):
                            params["file_path"] = default_fp
                            logger.info(f"file_path 不存在 ({fp})，已自动替换为 {default_fp}")
                observation = tool.invoke(params)
                previous_result = str(observation)
                all_steps.append({
                    "tool": tool_name,
                    "tool_input": params,
                    "observation": observation
                })
                final_output += f"\n[步骤{i+1} 完成] {tool_name}: {observation[:200]}"
                self.memory_manager.mysql.log_tool_call(
                    session_id=session_id,
                    user_id=user_id or "anonymous",
                    tool_name=tool_name,
                    params=params,
                    result=str(observation)[:1000]
                )
            except Exception as e:
                error_msg = f"执行出错: {str(e)}"
                logger.error(f"步骤 {i+1} 执行失败: {e}")
                all_steps.append({"step": i+1, "tool": tool_name, "error": error_msg})
                final_output += f"\n[步骤{i+1} 出错] {error_msg}"

        return {
            "output": final_output.strip() or "任务执行完成",
            "intermediate_steps": all_steps,
            "session_id": session_id,
            "planned": True,
            "steps_count": len(task_steps)
        }

    def _execute_single_step(self, user_input: str, session_id: str,
                             user_id: Optional[str] = None) -> Dict[str, Any]:
        try:
            executor = self._create_agent_executor(session_id)
            user_context = ""
            if user_id:
                prefs = self.memory_manager.get_all_preferences(user_id)
                if prefs:
                    user_context = f"\n用户偏好信息：{prefs}"
            result = executor.invoke({"input": user_input + user_context})
            return {
                "output": result.get("output", "执行完成"),
                "intermediate_steps": result.get("intermediate_steps", []),
                "session_id": session_id,
                "planned": False
            }
        except Exception as e:
            logger.error(f"单步执行失败: {e}", exc_info=True)
            return {
                "output": f"执行失败: {str(e)}",
                "intermediate_steps": [],
                "session_id": session_id,
                "error": str(e)
            }

    def run(self, user_input: str, session_id: Optional[str] = None,
            user_id: Optional[str] = None, use_planner: bool = None) -> Dict[str, Any]:
        if session_id is None:
            session_id = str(uuid.uuid4())
        if not self.llm:
            return {
                "output": "LLM未初始化，请配置API Key后重试。",
                "intermediate_steps": [],
                "session_id": session_id
            }
        if use_planner is None:
            use_planner = self.enable_planner and self._is_complex_task(user_input)
        if use_planner:
            logger.info("使用任务规划器处理请求")
            return self._execute_planned_task(user_input, session_id, user_id)

        # 问句/知识查询优先查知识库（问号、疑问词、"XX的YY"属性查询）
        question_markers = [
            "?", "？", "什么是", "是什么", "为什么", "怎么", "如何", "怎样", "谁", "哪",
            "的性格", "的技能", "的爱好", "的风格", "的求职意向", "的教育背景",
            "的经历", "的项目", "的工作", "的实习", "的技术栈", "的联系方式",
            "简历", "介绍", "个人",
        ]
        if any(m in user_input for m in question_markers):
            tool = self.tool_registry.get_tool("knowledge_qa")
            if tool:
                try:
                    # 拼接历史上下文和用户偏好
                    history = self.memory_manager.get_chat_history_string(session_id, limit=6)
                    enhanced_question = user_input
                    if history and history != "（无历史对话）":
                        enhanced_question = f"历史对话：\n{history}\n\n当前问题：{user_input}"
                    if user_id:
                        prefs = self.memory_manager.get_all_preferences(user_id)
                        if prefs:
                            prefs_hint = "（已知用户偏好：" + "，".join([f"{k}={v}" for k, v in prefs.items()]) + "。如知识库无法回答，可参考此信息。）"
                            enhanced_question += prefs_hint
                    result = tool.invoke({"question": enhanced_question})
                    # 保存对话记忆
                    self.memory_manager.add_message(session_id, "user", user_input)
                    self.memory_manager.add_message(session_id, "assistant", result)
                    logger.info("问句走 knowledge_qa")
                    return {
                        "output": result,
                        "intermediate_steps": [{"tool": "knowledge_qa", "observation": result}],
                        "session_id": session_id,
                        "planned": False
                    }
                except Exception as e:
                    logger.warning(f"knowledge_qa 失败，降级 ReAct: {e}")

        logger.info("使用ReAct Agent处理请求")
        return self._execute_single_step(user_input, session_id, user_id)

    def clear_session(self, session_id: str):
        self.memory_manager.clear_session(session_id)
