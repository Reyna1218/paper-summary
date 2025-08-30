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
    
    def __init__(self, llm_config: LLMConfig = None):
        self.llm_service = LLMService(llm_config) if llm_config else None
        self.agents = {}
        self._init_agents()
        self.task_workflows = self._define_workflows()
    
    def _init_agents(self):
        """初始化所有Agent"""
        self.agents = {
            "agent1": TextSummarizerAgent(self.llm_service),
            "agent2": RAGRetrieverAgent(),
            "agent3": MathDerivationAgent(),
            "agent4": CitationMapperAgent(),
            "agent5": ExperimentReconstructorAgent(),
            "agent6": InteractionInterpreterAgent(self.llm_service)
        }
    
    def _define_workflows(self) -> Dict[TaskType, List[str]]:
        """定义各任务类型的Agent协作流程"""
        return {
            TaskType.ARTICLE_SUMMARY: ["agent1", "agent2"],
            TaskType.RELATED_LITERATURE: ["agent2", "agent4"],
            TaskType.PRINCIPLE_DERIVATION: ["agent3", "agent1"],
            TaskType.BACKGROUND_COMPLETION: ["agent2", "agent4"],
            TaskType.DIALOGUE_INTERPRETATION: ["agent6", "agent1", "agent3"],
            TaskType.INNOVATION_EVALUATION: ["agent1", "agent2", "agent4"],
            TaskType.EXPERIMENT_GUIDANCE: ["agent5", "agent1", "agent2"],
            TaskType.FIGURE_EXTRACTION: ["agent1", "agent5"]
        }
    
    async def execute_task(self, task_type: TaskType, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """执行指定类型的任务"""
        workflow = self.task_workflows.get(task_type, [])
        if not workflow:
            return {"error": f"未定义的任务类型: {task_type}"}
        
        results = {}
        current_input = input_data.copy()
        
        # 按工作流顺序执行各Agent任务
        for agent_id in workflow:
            agent = self.agents.get(agent_id)
            if not agent:
                continue
            
            try:
                result = await agent.process_task(current_input, task_type)
                results[agent_id] = result
                
                # 将当前Agent的结果作为下一个Agent的输入
                if result.success:
                    current_input.update(result.result)
                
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
                final_result["combined_output"].update(result.result)
        
        return final_result
