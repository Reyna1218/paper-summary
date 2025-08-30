from langchain.chat_models import ChatOpenAI
from langchain.chains import LLMChain
from langchain.agents import Tool, initialize_agent
from langchain.prompts import PromptTemplate

# 模拟用户选择按钮的接口
USER_SELECTED_TASK = "文章总结"  # 可替换为 “原理推导”、“相关文献索引”等

# 通用 LLM 初始化（你可换成 Claude、LLaMA 等）
llm = ChatOpenAI(temperature=0, model="gpt-4")

# ========== Agent1: 文本总结器 ==========
prompt_agent1 = PromptTemplate(
    input_variables=["paper_text"],
    template="请阅读以下论文内容，并总结其背景、研究方法、主要结果和创新点：\n\n{paper_text}"
)
agent1_chain = LLMChain(llm=llm, prompt=prompt_agent1)

# ========== Agent2: RAG 检索器（预留接口） ==========
def rag_agent2_interface(paper_text: str) -> str:
    # TODO: 调用你同学做的RAG API，如 REST接口或 SDK
    return "[RAG综述结果占位符：已检索相关工作与领域综述]"

# ========== Agent3: 数学推导解释器 ==========
prompt_agent3 = PromptTemplate(
    input_variables=["paper_text"],
    template="请提取以下文本中的数学公式，并对其进行逐步推导与解释：\n\n{paper_text}"
)
agent3_chain = LLMChain(llm=llm, prompt=prompt_agent3)

# ========== Agent4: 引文方法提取器 ==========
prompt_agent4 = PromptTemplate(
    input_variables=["paper_text"],
    template="请找出以下文本中引用的文献及其相关方法，并简要解释其作用：\n\n{paper_text}"
)
agent4_chain = LLMChain(llm=llm, prompt=prompt_agent4)

# ========== Agent5: 实验重建者 ==========
prompt_agent5 = PromptTemplate(
    input_variables=["paper_text"],
    template="请提取该论文中的实验设置，包括变量、步骤、方法，并输出可复现的实验指南：\n\n{paper_text}"
)
agent5_chain = LLMChain(llm=llm, prompt=prompt_agent5)

# ========== Agent6: 用户交互解释器 ==========
prompt_agent6 = PromptTemplate(
    input_variables=["paper_text", "user_question"],
    template="论文内容如下：\n{paper_text}\n\n用户提问：{user_question}\n\n请基于论文内容回答用户的问题。"
)
agent6_chain = LLMChain(llm=llm, prompt=prompt_agent6)

# ========== 多 Agent 路由器 ==========
def run_task(task_type: str, paper_text: str, user_question: str = ""):
    if task_type == "文章总结":
        summary1 = agent1_chain.run(paper_text)
        summary2 = rag_agent2_interface(paper_text)
        return f"【Agent1总结】\n{summary1}\n\n【Agent2综述】\n{summary2}"

    elif task_type == "相关文献索引":
        return agent4_chain.run(paper_text)

    elif task_type == "原理推导":
        return agent3_chain.run(paper_text)

    elif task_type == "背景知识补全":
        context = rag_agent2_interface(paper_text)
        return f"背景补全（Agent2）：\n{context}"

    elif task_type == "重复实验指导":
        return agent5_chain.run(paper_text)

    elif task_type == "对话式解读":
        return agent6_chain.run({"paper_text": paper_text, "user_question": user_question})

    else:
        return "未识别的任务类型"

# ========== 示例调用 ==========
if __name__ == "__main__":
    paper_text = "这是一个模拟论文片段，包括研究背景、方法和结果......"
    result = run_task(USER_SELECTED_TASK, paper_text)
    print(result)
