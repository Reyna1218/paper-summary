import asyncio
from typing import Dict, List, Any, Optional
from dataclasses import dataclass
from abc import ABC, abstractmethod
import json
from enum import Enum
import os
import openai
from openai import AsyncOpenAI
import httpx

# class LLMConfig:
#     """LLM配置类"""
#     def __init__(self, 
#                  api_key: str = None,
#                  base_url: str = None,
#                  model: str = "gpt-3.5-turbo",
#                  temperature: float = 0.7,
#                  max_tokens: int = 2000):
#         self.api_key = api_key or os.getenv("OPENAI_API_KEY")
#         self.base_url = base_url or os.getenv("OPENAI_BASE_URL")
#         self.model = model
#         self.temperature = temperature
#         self.max_tokens = max_tokens
        
#         if not self.api_key:
#             raise ValueError("API Key is required. Set OPENAI_API_KEY environment variable or pass api_key parameter.")


class LLMConfig:
    """LLM配置类"""
    def __init__(self, 
                 api_key: str = None,
                 base_url: str = "https://api.siliconflow.cn/v1/chat/completions",
                 model: str = "deepseek-ai/DeepSeek-R1-0528-Qwen3-8B",
                 temperature: float = 0.7,
                 max_tokens: int = 2000):
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        self.base_url = base_url
        self.model = model
        self.temperature = temperature
        self.max_tokens = max_tokens

        if not self.api_key:
            raise ValueError("API Key is required. Set OPENAI_API_KEY environment variable or pass api_key parameter.")


# class LLMService:
#     """LLM服务类，支持OpenAI API和兼容接口"""
    
#     def __init__(self, config: LLMConfig):
#         self.config = config
#         self.client = AsyncOpenAI(
#             api_key=config.api_key,
#             base_url=config.base_url
#         )
    
#     async def chat_completion(self, messages: List[Dict[str, str]]) -> str:
#         """调用聊天完成API"""
#         try:
#             response = await self.client.chat.completions.create(
#                 model=self.config.model,
#                 messages=messages,
#                 temperature=self.config.temperature,
#                 max_tokens=self.config.max_tokens
#             )
#             return response.choices[0].message.content
#         except Exception as e:
#             print(f"LLM API调用错误: {e}")
#             return f"API调用失败: {str(e)}"


import httpx

class LLMService:
    """LLM服务类，兼容 SiliconFlow API"""
    
    def __init__(self, config: LLMConfig):
        self.config = config
    
    async def chat_completion(self, messages: List[Dict[str, str]]) -> str:
        """兼容 SiliconFlow API 的异步请求"""
        headers = {
            "Authorization": f"Bearer {self.config.api_key}",
            "Content-Type": "application/json"
        }

        payload = {
            "model": self.config.model,
            "messages": messages,
            "stream": False,
            "max_tokens": self.config.max_tokens,
            # "enable_thinking": False,
            # "thinking_budget": 4096,
            # "min_p": 0.05,
            # "stop": None,
            # "temperature": self.config.temperature,
            # "top_p": 0.7,
            # "top_k": 50,
            # "frequency_penalty": 0.5,
            # "n": 1
        }

        #测试token是否有效
        # payload = {
        #     "model": "deepseek-ai/DeepSeek-R1-0528-Qwen3-8B",
        #     "messages": [{"role": "user", "content": "请简要介绍Transformer模型的结构"}],
        #     "stream": False
        # }


        print("=== 请求体 ===")
        print(json.dumps(payload, indent=2, ensure_ascii=False))

        async with httpx.AsyncClient() as client:
            try:
                response = await client.post(self.config.base_url, json=payload, headers=headers, timeout=60)
                response.raise_for_status()
                data = response.json()
                return data['choices'][0]['message']['content']
            except Exception as e:
                print(f"SiliconFlow API 请求失败: {e}")
                return f"API调用失败: {str(e)}"




class TaskType(Enum):
    """任务类型枚举"""
    ARTICLE_SUMMARY = "article_summary"
    RELATED_LITERATURE = "related_literature"
    PRINCIPLE_DERIVATION = "principle_derivation"
    BACKGROUND_COMPLETION = "background_completion"
    DIALOGUE_INTERPRETATION = "dialogue_interpretation"
    INNOVATION_EVALUATION = "innovation_evaluation"
    EXPERIMENT_GUIDANCE = "experiment_guidance"
    FIGURE_EXTRACTION = "figure_extraction"


@dataclass
class AgentMessage:
    """Agent间通信消息"""
    sender_id: str
    receiver_id: str
    content: Dict[str, Any]
    task_type: TaskType
    message_id: str

@dataclass
class TaskResult:
    """任务执行结果"""
    agent_id: str
    task_type: TaskType
    success: bool
    result: Dict[str, Any]
    error_msg: Optional[str] = None

class BaseAgent(ABC):
    """Agent基类"""
    
    def __init__(self, agent_id: str, name: str, llm_service: LLMService = None):
        self.agent_id = agent_id
        self.name = name
        self.message_queue = []
        self.llm_service = llm_service
    
    @abstractmethod
    async def process_task(self, task_input: Dict[str, Any], task_type: TaskType) -> TaskResult:
        """处理任务的抽象方法"""
        pass
    
    def get_prompt_template(self, task_type: TaskType) -> str:
        """获取对应任务类型的prompt模板"""
        return self._get_base_prompt()
    
    @abstractmethod
    def _get_base_prompt(self) -> str:
        """获取基础prompt"""
        pass
    
    async def call_llm(self, prompt: str, context: str = "") -> str:
        """调用LLM服务"""
        if not self.llm_service:
            return "LLM服务未配置，返回模拟结果"
        
        messages = [
            {"role": "system", "content": prompt},
            {"role": "user", "content": context}
        ]
        
        return await self.llm_service.chat_completion(messages)

class TextSummarizerAgent(BaseAgent):
    """Agent1: 文本总结器"""
    
    def __init__(self, llm_service: LLMService = None):
        super().__init__("agent1", "文本总结器", llm_service)
    
    def _get_base_prompt(self) -> str:
        return """
        你是一个专业的学术论文总结专家。请对输入的论文内容进行结构化提取和摘要总结。
        
        请按以下JSON格式输出结果：
        {
            "background": "研究背景与动机的简洁总结",
            "methods": "主要方法与创新点的概述",
            "results": "实验结果与分析的要点",
            "contributions": "主要贡献与意义",
            "structure": "论文结构概览"
        }
        
        要求：
        1. 每个部分保持简洁但信息完整
        2. 突出论文的核心创新点
        3. 使用学术但易懂的语言
        4. 必须返回有效的JSON格式
        """
    
    async def process_task(self, task_input: Dict[str, Any], task_type: TaskType) -> TaskResult:
        try:
            paper_content = task_input.get("paper_content", "")
            
            if not paper_content:
                return TaskResult(
                    agent_id=self.agent_id,
                    task_type=task_type,
                    success=False,
                    result={},
                    error_msg="论文内容为空"
                )
            
            # 调用LLM进行处理
            prompt = self._get_base_prompt()
            llm_response = await self.call_llm(prompt, paper_content)
            
            # 尝试解析JSON响应
            try:
                result = json.loads(llm_response)
            except json.JSONDecodeError:
                # 如果JSON解析失败，创建结构化结果
                result = {
                    "background": "论文背景分析",
                    "methods": "方法总结",
                    "results": "结果概述", 
                    "contributions": "主要贡献",
                    "structure": "结构分析",
                    "raw_response": llm_response
                }
            
            return TaskResult(
                agent_id=self.agent_id,
                task_type=task_type,
                success=True,
                result=result
            )
        except Exception as e:
            return TaskResult(
                agent_id=self.agent_id,
                task_type=task_type,
                success=False,
                result={},
                error_msg=str(e)
            )

class RAGRetrieverAgent(BaseAgent):
    """Agent2: RAG检索与综述器"""
    
    def __init__(self, rag_interface=None):
        super().__init__("agent2", "RAG检索与综述器")
        self.rag_interface = rag_interface  # RAG知识库接口
    
    def _get_base_prompt(self) -> str:
        return """
        你是一个学术文献检索与综述专家。基于论文核心点在知识库中检索相关文献，
        并生成相关工作与背景综述。
        
        任务包括：
        1. 提取论文关键概念和方法
        2. 在知识库中检索相关文献
        3. 生成背景综述
        4. 分析相关工作的关联性
        """
    
    async def process_task(self, task_input: Dict[str, Any], task_type: TaskType) -> TaskResult:
        try:
            query = task_input.get("query", "")
            
            # 调用RAG接口检索
            if self.rag_interface:
                retrieved_docs = await self.rag_interface.search(query)
            else:
                # 模拟RAG检索结果
                retrieved_docs = ["相关文献1", "相关文献2", "相关文献3"]
            
            result = {
                "related_papers": retrieved_docs,
                "background_review": "基于检索结果生成的背景综述",
                "key_concepts": "提取的关键概念",
                "research_gaps": "识别的研究空白"
            }
            
            return TaskResult(
                agent_id=self.agent_id,
                task_type=task_type,
                success=True,
                result=result
            )
        except Exception as e:
            return TaskResult(
                agent_id=self.agent_id,
                task_type=task_type,
                success=False,
                result={},
                error_msg=str(e)
            )

class MathDerivationAgent(BaseAgent):
    """Agent3: 数学推导解释器"""
    
    def __init__(self):
        super().__init__("agent3", "数学推导解释器")
    
    def _get_base_prompt(self) -> str:
        return """
        你是一个数学推导专家。请提取并逐步推导文中公式，解释统计原理与建模思路。
        
        任务包括：
        1. 识别和提取论文中的数学公式
        2. 逐步推导公式的来源和变换
        3. 解释统计原理和数学概念
        4. 阐述建模思路和假设条件
        """
    
    async def process_task(self, task_input: Dict[str, Any], task_type: TaskType) -> TaskResult:
        try:
            math_content = task_input.get("math_content", "")
            
            result = {
                "extracted_formulas": "提取的数学公式列表",
                "step_by_step_derivation": "逐步推导过程",
                "statistical_principles": "统计原理解释",
                "modeling_assumptions": "建模假设说明"
            }
            
            return TaskResult(
                agent_id=self.agent_id,
                task_type=task_type,
                success=True,
                result=result
            )
        except Exception as e:
            return TaskResult(
                agent_id=self.agent_id,
                task_type=task_type,
                success=False,
                result={},
                error_msg=str(e)
            )

class CitationMapperAgent(BaseAgent):
    """Agent4: 引文/方法映射器"""
    
    def __init__(self):
        super().__init__("agent4", "引文/方法映射器")
    
    def _get_base_prompt(self) -> str:
        return """
        你是一个引文分析专家。提取论文中的引用内容和方法来源语句，
        结合RAG获取其语义与历史解释。
        
        任务包括：
        1. 提取论文中的引用信息
        2. 分析方法来源和演化历史
        3. 建立引用关系映射
        4. 解释术语和方法的上下文
        """
    
    async def process_task(self, task_input: Dict[str, Any], task_type: TaskType) -> TaskResult:
        try:
            citation_content = task_input.get("citation_content", "")
            
            result = {
                "extracted_citations": "提取的引用列表",
                "method_sources": "方法来源映射",
                "citation_network": "引用关系网络",
                "historical_context": "历史背景解释"
            }
            
            return TaskResult(
                agent_id=self.agent_id,
                task_type=task_type,
                success=True,
                result=result
            )
        except Exception as e:
            return TaskResult(
                agent_id=self.agent_id,
                task_type=task_type,
                success=False,
                result={},
                error_msg=str(e)
            )

class ExperimentReconstructorAgent(BaseAgent):
    """Agent5: 实验重建者"""
    
    def __init__(self):
        super().__init__("agent5", "实验重建者")
    
    def _get_base_prompt(self) -> str:
        return """
        你是一个实验设计专家。解析实验方法、变量设置，转化为可重现步骤或伪代码。
        
        任务包括：
        1. 提取实验设计要素
        2. 分析变量设置和控制条件
        3. 生成实验重现步骤
        4. 编写实验伪代码或流程图
        """
    
    async def process_task(self, task_input: Dict[str, Any], task_type: TaskType) -> TaskResult:
        try:
            experiment_content = task_input.get("experiment_content", "")
            
            result = {
                "experiment_design": "实验设计要素",
                "variables_setup": "变量设置说明",
                "reproduction_steps": "重现步骤",
                "pseudocode": "实验伪代码"
            }
            
            return TaskResult(
                agent_id=self.agent_id,
                task_type=task_type,
                success=True,
                result=result
            )
        except Exception as e:
            return TaskResult(
                agent_id=self.agent_id,
                task_type=task_type,
                success=False,
                result={},
                error_msg=str(e)
            )

class InteractionInterpreterAgent(BaseAgent):
    """Agent6: 用户交互解释器"""
    
    def __init__(self, llm_service: LLMService = None):
        super().__init__("agent6", "用户交互解释器", llm_service)
    
    def _get_base_prompt(self) -> str:
        return """
        你是一个专业的论文解读助手。请基于论文内容和上下文信息，用自然、准确的语言回答用户的问题。
        
        请按以下JSON格式输出结果：
        {
            "answer": "对用户问题的详细回答",
            "related_sections": "相关章节或内容引用",
            "follow_up_questions": ["推荐的后续问题1", "推荐的后续问题2"],
            "explanation_level": "初级/中级/高级"
        }
        
        回答要求：
        1. 基于提供的论文内容准确回答
        2. 语言自然、易懂
        3. 适当引用具体内容
        4. 提供有价值的后续问题建议
        """
    
    async def process_task(self, task_input: Dict[str, Any], task_type: TaskType) -> TaskResult:
        try:
            user_question = task_input.get("user_question", "")
            paper_content = task_input.get("paper_content", "")
            context_info = task_input.get("context_info", {})
            
            if not user_question:
                return TaskResult(
                    agent_id=self.agent_id,
                    task_type=task_type,
                    success=False,
                    result={},
                    error_msg="用户问题为空"
                )
            
            # 构建上下文
            context = f"""
            用户问题：{user_question}
            
            论文内容：{paper_content[:2000]}...
            
            上下文信息：{json.dumps(context_info, ensure_ascii=False, indent=2)}
            """
            
            prompt = self._get_base_prompt()
            llm_response = await self.call_llm(prompt, context)
            
            try:
                result = json.loads(llm_response)
            except json.JSONDecodeError:
                result = {
                    "answer": llm_response,
                    "related_sections": "相关内容",
                    "follow_up_questions": ["还有其他问题吗？"],
                    "explanation_level": "中级"
                }
            
            return TaskResult(
                agent_id=self.agent_id,
                task_type=task_type,
                success=True,
                result=result
            )
        except Exception as e:
            return TaskResult(
                agent_id=self.agent_id,
                task_type=task_type,
                success=False,
                result={},
                error_msg=str(e)
            )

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

# 使用示例和配置
async def main():
    """使用示例"""
    # 配置LLM服务 - 你需要设置你的API Key
    llm_config = LLMConfig(
        api_key="sk-wuvcqcdublypeatkuboyomawhngvkkbvoycygdnjieyvfenr",  # 替换为你的API Key
        # base_url="https://api.openai.com/v1",  # 或其他兼容的API地址
        # model="gpt-3.5-turbo",
        # temperature=0.7,
        # max_tokens=2000
    )
    
    # 也可以通过环境变量设置
    # export OPENAI_API_KEY="your-api-key"
    # export OPENAI_BASE_URL="https://api.openai.com/v1"
    # llm_config = LLMConfig()  # 会自动读取环境变量
    
    try:
        # 初始化工作流管理器
        workflow_manager = WorkflowManager(llm_config)
        
        # 示例论文内容（实际使用中这里应该是完整的论文文本）
        paper_content = {
            "paper_content": """
            标题：基于深度学习的图像分类算法研究
            
            摘要：本文提出了一种新的卷积神经网络架构，用于图像分类任务。
            该方法通过引入注意力机制和残差连接，显著提高了分类准确率。
            在CIFAR-10和ImageNet数据集上的实验结果表明，我们的方法
            相比现有方法具有更好的性能。
            
            1. 引言
            图像分类是计算机视觉领域的基础任务之一...
            
            2. 相关工作
            近年来，深度学习在图像分类任务中取得了显著进展...
            
            3. 方法
            我们提出的网络架构包含以下几个关键组件...
            
            4. 实验
            我们在多个基准数据集上评估了所提出的方法...
            
            5. 结论
            本文提出了一种有效的图像分类方法...
            """,
            "title": "基于深度学习的图像分类算法研究",
            "authors": "张三, 李四"
        }
        
        print("开始执行文章总结任务...")
        result = await workflow_manager.execute_task(
            TaskType.ARTICLE_SUMMARY, 
            paper_content
        )
        
        print("\\n=== 文章总结结果 ===")
        print(json.dumps(result, indent=2, ensure_ascii=False))
        
        # 示例：执行对话式解读任务
        dialogue_input = {
            "user_question": "这篇论文的主要创新点是什么？",
            "paper_content": paper_content["paper_content"],
            "context_info": result.get("combined_output", {})
        }
        
        print("\\n开始执行对话式解读任务...")
        dialogue_result = await workflow_manager.execute_task(
            TaskType.DIALOGUE_INTERPRETATION,
            dialogue_input
        )
        
        print("\\n=== 对话式解读结果 ===")
        print(json.dumps(dialogue_result, indent=2, ensure_ascii=False))
        
    except ValueError as e:
        print(f"配置错误: {e}")
        print("\\n请设置你的API Key：")
        print("方法1: 直接在代码中设置 api_key 参数")
        print("方法2: 设置环境变量 OPENAI_API_KEY")
        print("方法3: 如果使用其他兼容API，同时设置 OPENAI_BASE_URL")
    except Exception as e:
        print(f"执行错误: {e}")

# 简单的测试函数，不需要API Key
async def test_without_llm():
    """不使用LLM的测试函数"""
    print("=== 测试模式（无LLM调用）===")
    
    # 不传入LLM配置，将使用模拟数据
    workflow_manager = WorkflowManager()
    
    paper_content = {
        "paper_content": "这是一篇关于深度学习的论文...",
        "title": "测试论文",
        "authors": "测试作者"
    }
    
    result = await workflow_manager.execute_task(
        TaskType.ARTICLE_SUMMARY, 
        paper_content
    )
    
    print("文章总结结果（模拟数据）：")
    print(json.dumps(result, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "test":
        # 测试模式，不需要API Key
        print("运行测试模式...")
        asyncio.run(test_without_llm())
    else:
        # 正常模式，需要API Key
        print("运行正常模式（需要API Key）...")
        asyncio.run(main())
        
# 快速开始指南
"""
快速开始：

1. 安装依赖：
   pip install openai httpx asyncio

2. 设置API Key（选择一种方式）：
   方式1 - 环境变量：
   export OPENAI_API_KEY="your-api-key-here"
   
   方式2 - 直接在代码中修改：
   llm_config = LLMConfig(api_key="your-api-key-here")
   
   方式3 - 使用其他兼容API（如DeepSeek、智谱等）：
   export OPENAI_API_KEY="your-api-key"
   export OPENAI_BASE_URL="https://api.deepseek.com/v1"

3. 运行代码：
   python script.py          # 正常模式（需要API Key）
   python script.py test     # 测试模式（不需要API Key，返回模拟数据）

4. 支持的API提供商：
   - OpenAI (默认)
   - DeepSeek: https://api.deepseek.com/v1
   - 智谱AI: https://open.bigmodel.cn/api/paas/v4
   - 其他OpenAI兼容的API服务

注意：不同API提供商的模型名称可能不同，请根据实际情况调整model参数
"""

# API接口示例（可以用FastAPI等框架包装）
class PaperSummaryAPI:
    """论文总结工具API接口"""
    
    def __init__(self, llm_config: LLMConfig = None):
        self.workflow_manager = WorkflowManager(llm_config)
    
    async def summarize_paper(self, paper_content: str, paper_metadata: Dict[str, Any] = None) -> Dict[str, Any]:
        """论文总结接口"""
        input_data = {
            "paper_content": paper_content,
            **(paper_metadata or {})
        }
        return await self.workflow_manager.execute_task(TaskType.ARTICLE_SUMMARY, input_data)
    
    async def answer_question(self, question: str, paper_content: str, context: Dict[str, Any] = None) -> Dict[str, Any]:
        """问答接口"""
        input_data = {
            "user_question": question,
            "paper_content": paper_content,
            "context_info": context or {}
        }
        return await self.workflow_manager.execute_task(TaskType.DIALOGUE_INTERPRETATION, input_data)
    
    async def extract_experiments(self, paper_content: str) -> Dict[str, Any]:
        """实验提取接口"""
        input_data = {"experiment_content": paper_content}
        return await self.workflow_manager.execute_task(TaskType.EXPERIMENT_GUIDANCE, input_data)
    
    async def evaluate_innovation(self, paper_content: str) -> Dict[str, Any]:
        """创新评价接口"""
        input_data = {"paper_content": paper_content}
        return await self.workflow_manager.execute_task(TaskType.INNOVATION_EVALUATION, input_data)
     