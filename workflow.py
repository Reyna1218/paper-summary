from enum import Enum
from dataclasses import dataclass
from typing import Any, Dict, List, Optional
from agents import *
from abc import ABC, abstractmethod
from config_and_llm import LLMService, LLMConfig


# RAG接口抽象类（供RAG团队实现）
class RAGInterface(ABC):
    """RAG知识库接口"""

    @abstractmethod
    async def search(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """搜索相关文档"""
        pass

    @abstractmethod
    async def get_document(self, doc_id: str) -> Dict[str, Any]:
        """获取具体文档内容"""
        pass

class WorkflowManager:
    """工作流管理器，协调各Agent的协作"""

    def __init__(self, llm_services: dict = None):
        self.llm_services = llm_services or {}
        self.agents = {}
        self._init_agents()
        self.task_workflows = self._define_workflows()

    def _init_agents(self):
        """初始化所有Agent"""
        self.agents = {
            "agent1": TextSummarizerAgent(self.llm_services),
            "agent2": RAGRetrieverAgent(self.llm_services),
            # "agent3": MathDerivationAgent(),
            # "agent4": CitationMapperAgent(),
            # "agent5": ExperimentReconstructorAgent(),
            # "agent6": InteractionInterpreterAgent(self.llm_services)
        }

    def _define_workflows(self) -> Dict[TaskType, List[str]]:
        """定义各任务类型的Agent协作流程"""
        return {
            # TaskType.ARTICLE_SUMMARY: ["agent1", "agent2"],
            # TaskType.RELATED_LITERATURE: ["agent2", "agent4"],
            # TaskType.PRINCIPLE_DERIVATION: ["agent3", "agent1"],
            # TaskType.BACKGROUND_COMPLETION: ["agent2", "agent4"],
            # TaskType.DIALOGUE_INTERPRETATION: ["agent6", "agent1", "agent3"],
            # TaskType.INNOVATION_EVALUATION: ["agent1", "agent2", "agent4"],
            # TaskType.EXPERIMENT_GUIDANCE: ["agent5", "agent1", "agent2"],
            # TaskType.FIGURE_EXTRACTION: ["agent1", "agent5"]


            TaskType.ARTICLE_SUMMARY: ["agent1"],
            TaskType.FORMULA_EXTRACTION: ["agent1"],
            TaskType.LITERATURE_REVIEW: ["agent1","agent2"]
        }

    async def execute_task(self, task_type: TaskType, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """执行指定类型的任务"""
        workflow = self.task_workflows.get(task_type, [])
        if not workflow:
            return {"error": f"未定义的任务类型: {task_type}"}

        results = {}
        current_input = input_data.copy()

        for idx, agent_id in enumerate(workflow):
            agent = self.agents.get(agent_id)
            print(f"🔄 正在执行 Agent: {agent_id} ({task_type.value})")
            if not agent:
                print(f"❌ 未找到 Agent: {agent_id}")
                continue

            try:
                print(f"🔁 输入数据 keys: {list(current_input.keys())}")
                result = await agent.process_task(current_input, task_type)
                results[agent_id] = result

                if result.success:
                    current_input.update(result.result)

                    # 🧠 为 agent2 准备 query 和 paper_content 字段（避免空查询）
                    if agent_id == "agent1":
                        if "background" in result.result and "query" not in current_input:
                            current_input["query"] = result.result["background"][:300]
                        if "documents" in input_data and "paper_content" not in current_input:
                            current_input["paper_content"] = "\n".join(doc.page_content for doc in input_data["documents"])
            except Exception as e:
                results[agent_id] = TaskResult(
                    agent_id=agent_id,
                    task_type=task_type,
                    success=False,
                    result={},
                    error_msg=str(e)
                )

        return self._format_final_result(task_type, results)

    def _format_final_result(self, task_type: TaskType, agent_results: Dict[str, TaskResult]) -> Dict[str, Any]:
        """格式化最终结果"""
        final_result = {
            "task_type": task_type.value,
            "success": all(result.success for result in agent_results.values()),
            "agent_results": {},
            "combined_output": {}
        }

        for agent_id, result in agent_results.items():
            final_result["agent_results"][agent_id] = {
                "success": result.success,
                "result": result.result,
                "error": result.error_msg
            }

            if result.success:
                final_result["combined_output"][agent_id] = result.result
                final_result.update(result.result)

        return final_result
