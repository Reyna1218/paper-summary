from enum import Enum
from dataclasses import dataclass
from typing import Dict, Any, Optional, List
from config_and_llm import LLMService
from abc import ABC, abstractmethod
import json


from config_and_llm import LLMService
from sentence_transformers import SentenceTransformer
import asyncio
from pymilvus import MilvusClient

class TaskType(Enum):
    """任务类型枚举"""
    ARTICLE_SUMMARY = "article_summary"
    RELATED_LITERATURE = "related_literature"
    # PRINCIPLE_DERIVATION = "principle_derivation"
    # BACKGROUND_COMPLETION = "background_completion"
    # DIALOGUE_INTERPRETATION = "dialogue_interpretation"
    # INNOVATION_EVALUATION = "innovation_evaluation"
    # EXPERIMENT_GUIDANCE = "experiment_guidance"
    # FIGURE_EXTRACTION = "figure_extraction"
    FORMULA_EXTRACTION = "formula_extraction"
    LITERATURE_REVIEW = "literature_review"

@dataclass
class TaskResult:
    """任务执行结果"""
    agent_id: str
    task_type: TaskType
    success: bool
    result: Dict[str, Any]
    error_msg: Optional[str] = None



@dataclass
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

    async def call_llm_with(self, llm_service, prompt: str, context: str = "") -> str:
        messages = [
            {"role": "system", "content": prompt},
            {"role": "user", "content": context}
        ]
        return await llm_service.chat_completion(messages)



class TextSummarizerAgent(BaseAgent):
    """Agent1: 文本总结器，支持多段落处理（Map-Reduce风格）"""

    def __init__(self, llm_services):
        # agent_name, agent_title 可自定义或继承
        self.summarizer_llm = llm_services["summarizer"]
        self.merger_llm = llm_services["merger"]
        self.formula_llm = llm_services.get("formula", self.summarizer_llm)
        super().__init__("agent1", "文本总结器", self.summarizer_llm)
        # 你可以只传这三种，或者按需增减

    def _get_base_prompt(self) -> str:
            """用于单段摘要的 prompt"""
            return """
    你是一个专业的论文总结专家，请对输入的论文段落内容进行摘要。
    要求：
    1. 明确指出该段核心要点
    2. 用中文输出
    3. 务必务必务必保留疑似标题或小标题等展示文章结构的内容，如 3.methods, 4.results 3.1 3.2等
    4. 如果含有公式，请务必将公式内容原封不动用 LaTeX 格式保留在摘要中
    5. 保留尽量多的原文内容,首先满足不超过700tokens,其次如果能保证不超过1200tokens要保证有原文内容的2/3以上
    
    """

    def _get_merge_prompt(self) -> str:
            """用于多段摘要合并的 prompt"""
            return """
    你是一个论文结构化总结专家，请根据各段落摘要内容，整合为完整结构化总结。
    输出格式如下：
    {
    "background": "研究背景与动机的简洁总结",
    "methods": "主要方法与创新点的概述"（请注意，这一部分篇幅要大一些，内容详细一些，主要方法逐点描述）
    "results": "实验结果与分析的要点",（可以从实验设计的各方面设计、实验结果、验证表明等方面进行描述）
    "contributions": "主要贡献与意义",
    "structure": "论文结构概览"（把论文目录展示出来）
    }
    要求：
    - 务必务必按以上五点输出。
    - 使用准确的学术语言，突出论文的关键内容
    - 在这五部分中，每一部分内部也要进行结构化的梳理，如果有小点的话.
    - 不能够太简洁，尤其是技术方面不能缩略。
    - 必须输出有效JSON格式（不加注释、不加说明、不换格式），在background、methods、results、contributions、structure这五个部分中，必须有内容，不能空着。
    """
    
    def get_formula_extraction_and_explanation_prompt(self) -> str:
        return """
        你是一位论文公式理解专家。现在请从以下内容中提取 LaTeX 公式，并结合文章内容为每个公式写一个中文说明（30-100字），用于帮助读者理解其含义和在文章中的关系。

        要求：
        1. 务必保证输出的formula是可以被latex渲染的规范格式
        2. 摘要中每个公式通常被包含在 $...$、$$...$$ 或 \\[...\\] 中
        3. 输出格式为 JSON 数组，每个元素是一个对象，包含：
        - `formula`: LaTeX 格式的公式，如果不是规范的latex格式，请进行修复，但不要变动内容。
        - `explanation`: 对该公式的中文说明（30~100字）

        下面是摘要内容：
        """



    async def process_task(self, task_input: Dict[str, Any], task_type: TaskType) -> TaskResult:
        base_prompt = self._get_base_prompt()
        merge_prompt = self._get_merge_prompt()
        formula_prompt = self.get_formula_extraction_and_explanation_prompt()

        try:
            docs = task_input.get("documents", [])
            print(f"[📥 agent1] 收到文档数：{len(docs)}")
            if not docs:
                print("[❌ agent1] 文档为空，提前退出摘要")
                return TaskResult(
                    agent_id=self.agent_id,
                    task_type=task_type,
                    success=False,
                    result={},
                    error_msg="未提供结构化段落"
                )

            summaries = []
            base_prompt = self._get_base_prompt()

            tasks = []
            for i, doc in enumerate(docs):
                content = doc.page_content.strip()
                if not content:
                    print(f"[❌ agent1] 第 {i+1} 段内容为空")
                    continue
                prompt = f"{base_prompt}\n{content}"
                tasks.append(self.call_llm_with(self.summarizer_llm, base_prompt, content))

            # 并发执行
            print(f"[🚀 agent1] 开始并发执行 {len(tasks)} 个摘要任务")
            results = await asyncio.gather(*tasks)
            # 汇总结果
            for i, res in enumerate(results):
                print(f"[✅ agent1] 第 {i+1} 段摘要结果前 100 字: {res[:100]}")
                summaries.append(f"段落{i+1}摘要：{res.strip()}")


            # 汇总摘要
            merged_text = "\n\n".join(summaries)

            # final_summary = await self.call_llm(merge_prompt, merged_text)

            # 并发执行结构化摘要 + 公式解释
            # final_summary_task = self.call_llm_with(self.merger_llm, merge_prompt, merged_text)
            # formula_explanations_task = self.call_llm_with(self.formula_llm, formula_prompt, merged_text)

            # final_summary, formula_explanations = await asyncio.gather(
            #     final_summary_task,
            #     formula_explanations_task
            # )
            # print("🧪 final_summary 前 200 字:", final_summary[:200])
            # print("🧪 formula_explanations 前 200 字:", formula_explanations[:200])

            # try:
            #     combined = {
            #         "summary": final_summary,
            #         "formula_explanations": formula_explanations
            #     }
            #     print("🧪 合并输出成功:", combined)
            # except Exception as e:
            #     print("🧪 合并输出失败:", e)
            #     combined = {"合并失败"}


            # return TaskResult(
            #     agent_id=self.agent_id,
            #     task_type=task_type,
            #     success=True,
            #     result = combined
            # )

            if task_type == TaskType.ARTICLE_SUMMARY:
                final_summary = await self.call_llm_with(self.merger_llm, merge_prompt, merged_text)
                return TaskResult(
                    agent_id=self.agent_id,
                    task_type=task_type,
                    success=True,
                    result={"summary": final_summary}
                )

            elif task_type == TaskType.FORMULA_EXTRACTION:
                formula_explanations = await self.call_llm_with(self.formula_llm, formula_prompt, merged_text)
                return TaskResult(
                    agent_id=self.agent_id,
                    task_type=task_type,
                    success=True,
                    result={"formula_explanations": formula_explanations}
                )

            else:
                return TaskResult(
                    agent_id=self.agent_id,
                    task_type=task_type,
                    success=True,
                    result={}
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
    
    def __init__(self, llm_services):
        self.summarizer_llm = llm_services["summarizer"]
        super().__init__("agent2", "RAG检索与综述器", self.summarizer_llm)
        self.rag_llm = llm_services.get("rag", llm_services.get("summarizer"))
        self.client = MilvusClient(
            uri="https://in03-aced7b1713cc596.serverless.ali-cn-hangzhou.cloud.zilliz.com.cn",
            token="0d40fa7fa90130d689aea78f2b913e3444124d6f07b8f021f57deb16f703aad480480bca7f11088b5a105e08d4b73660c2044267"
        )
        self.embedding_model = SentenceTransformer("BAAI/bge-base-en")
        self.collection_name = "literature_collection"
        self.output_fields = ["title", "abstract", "keywords", "year", "content","authors","journal"]
        self.search_params = {"metric_type": "COSINE", "params": {"nprobe": 10}}
    
    async def search_rag(self, query: str, top_k: int ) -> List[Dict]:
        """执行RAG检索"""
        if not query:
            return []
        
        # 生成查询向量
        embedding = self.embedding_model.encode(query).tolist()
        
        # 执行向量检索
        results = await asyncio.to_thread(
            self.client.search,
            collection_name=self.collection_name,
            data=[embedding],
            output_fields=self.output_fields,
            limit=top_k,
            anns_field="keywords_embedding",
            search_params=self.search_params
        )
        
        # 解析结果
        hits = results[0] if results else []
        return [
            {
                "title": hit.entity.get("title", ""),
                "abstract": hit.entity.get("abstract", ""),
                "keywords": hit.entity.get("keywords", ""),
                'year': hit.entity.get('year', ''),
                'authors': hit.entity.get('authors', ''),
                'journal': hit.entity.get('journal', ''),
            }
            for hit in hits
        ]
    
    def _get_base_prompt(self) -> str:
        return """
你是一个科研助手，请根据论文总结和相关文献，撰写一段结构化的中文文献综述，约800字：

- 简述研究背景和已有工作
- 总结代表性方法的核心思路
- 指出本文工作的创新点与文献的关系
- 使用自然流畅、学术准确的语言

以下是论文总结内容与相关文献：
"""
        

    async def process_task(self, task_input: Dict[str, Any], task_type: TaskType) -> TaskResult:
        try:
            base_prompt = self._get_base_prompt()
            query = task_input.get("query") or task_input.get("background") or task_input.get("paper_content", "")
            if not query.strip():
                return TaskResult(
                    agent_id=self.agent_id,
                    task_type=task_type,
                    success=False,
                    result={},
                    error_msg="缺少可用的查询内容"
                )

            # 🔍 检索文献
            print(f"[📥 agent2] 执行 RAG 检索: {query[:100]}")
            retrieved_docs = await self.search_rag(query, top_k=10)

            background = task_input.get("background", "")
            methods = task_input.get("methods", "")
            results = task_input.get("results", "")

            related_texts = "\n\n".join([
                f"标题：《{doc.get('title', '')}》\n摘要：{doc.get('abstract', '')}\n作者：{doc.get('authors', '')},年份：{doc.get('year', '')},期刊：{doc.get('journal', '')}\n关键词：{doc.get('keywords', '')}"
                for doc in retrieved_docs if doc.get("abstract")
            ]) or "（未检索到相关文献）"

            full_context = f"""
                研究背景：
                {background}

                方法综述：
                {methods}

                研究结果：
                {results}

                相关文献内容：
                {related_texts}
                """.strip()

            print(f"[🧠 agent2] 构造 prompt 长度：{len(full_context)}")


            # ✨ 调用 LLM 生成文献综述
            literature_review = await self.call_llm_with(self.rag_llm, base_prompt, full_context)

            # 📑 整理参考来源列表
            reference_sources = [
                {
                    "title": doc.get("title", ""),
                    "authors": doc.get("authors", ""),
                    "year": doc.get("year", ""),
                    "journal": doc.get("journal", ""),
                    "keywords": doc.get("keywords", ""),
                }
                for doc in retrieved_docs
            ]

            print("🔍 文献综述生成成功:", literature_review[:200],reference_sources[:200])

            return TaskResult(
                agent_id=self.agent_id,
                task_type=task_type,
                success=True,
                result={
                    "literature_review": literature_review.strip(),
                    "reference_sources": reference_sources
                }
            )

        except Exception as e:
            return TaskResult(
                agent_id=self.agent_id,
                task_type=task_type,
                success=False,
                result={},
                error_msg=str(e)
            )


