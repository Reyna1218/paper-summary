import fitz  # PyMuPDF
import gradio as gr
import asyncio
import json
from workflow import WorkflowManager, TaskType
from config_and_llm import LLMConfig
from pdf_extractor import extract_pdf_with_metadata
from typing import Dict, Any


# ✅ 显式传入 API Key，避免 Gradio 环境变量丢失导致 401
llm_config = LLMConfig(
    api_key="sk-wuvcqcdublypeatkuboyomawhngvkkbvoycygdnjieyvfenr",
    base_url="https://api.siliconflow.cn/v1/chat/completions",
    model="deepseek-ai/DeepSeek-R1-0528-Qwen3-8B"
)
workflow_manager = WorkflowManager(llm_config)




def extract_text_from_pdf(pdf_file_path: str) -> Dict[str, any]:
    """从PDF中提取结构化内容，包括段落、作者、参考文献"""
    try:
        parsed = extract_pdf_with_metadata(pdf_file_path)
        print("✅ 段落数：", len(parsed["content_blocks"]))
        return parsed
    except Exception as e:
        print(f"❌ PDF解析失败: {e}")
        return {
            "authors_block": "",
            "content_blocks": [],
            "references_block": ""
        }




async def async_execute(task_type_str, pdf_file_path: str) -> str:
    task_type = TaskType(task_type_str)
    parsed = extract_text_from_pdf(pdf_file_path)

    if not parsed["content_blocks"]:
        return json.dumps({"error": "未提取到有效段落"}, ensure_ascii=False)

    input_data = {
        "documents": parsed["content_blocks"],
        "authors": parsed["authors_block"],
        "references": parsed["references_block"]
    }

    result = await workflow_manager.execute_task(task_type, input_data)
    return json.dumps(result["combined_output"], indent=2, ensure_ascii=False)


def run(task_type_str, pdf_file_path: str):
    return asyncio.run(async_execute(task_type_str, pdf_file_path))

iface = gr.Interface(
    fn=run,
    inputs=[
        gr.Dropdown(choices=[t.value for t in TaskType], label="任务类型", value="article_summary"),
        gr.File(label="上传论文 PDF", type="filepath")
    ],
    outputs=gr.Textbox(label="Agent 返回的结构化结果"),
    title="📄 PDF 论文总结系统",
    description="上传PDF论文文件，选择任务类型，一键运行多Agent协作流程"
)

if __name__ == "__main__":
    iface.launch(
        share=True,
        server_port=7860,
        debug=True
    )