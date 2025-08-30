import fitz  # PyMuPDF
import asyncio
import json
import sys
import os
from workflow import WorkflowManager, TaskType
from config_and_llm import LLMConfig,LLMService
from pdf_extractor import extract_pdf_with_metadata
from typing import Dict, Any


# ✅ 显式传入 API Key，避免环境变量丢失导致 401
#硅基流动
# llm_config = LLMConfig(
#     api_key="sk-wuvcqcdublypeatkuboyomawhngvkkbvoycygdnjieyvfenr",
#     base_url="https://api.siliconflow.cn/v1/chat/completions",
#     model="deepseek-ai/DeepSeek-R1-0528-Qwen3-8B"
# )

#deepseek
# llm_config = LLMConfig(
#     api_key= "sk-5ba7c86604524c6097a376dec33d1a25",
#     base_url= "https://api.deepseek.com",
#     model = "deepseek-chat"
# )

# gemini
llm_config_lite = LLMConfig(
    api_key="AIzaSyDH0zkxL4D6sFgicKpppOlfTI0dIcXr5uY",         # ✅ 替换为你的 key
    model="gemini-2.0-flash-lite"                       # 或 "gemini-1.5-pro" 等
)

llm_config_flash = LLMConfig(
    api_key="AIzaSyDH0zkxL4D6sFgicKpppOlfTI0dIcXr5uY",         # ✅ 替换为你的 key
    model="gemini-2.0-flash"                       # 或 "gemini-1.5-pro" 等
)


llm_service_flash = LLMService(llm_config_flash)
llm_service_lite = LLMService(llm_config_lite)

llm_services = {
    "summarizer": llm_service_lite,    # 分段摘要
    "merger": llm_service_lite,          # 结构化总结
    "formula": llm_service_lite         # 公式抽取（也可再用第三key）
}

workflow_manager = WorkflowManager(llm_services)


def extract_text_from_pdf(pdf_file_path: str) -> Dict[str, any]:
    """从PDF中提取结构化内容，包括段落、作者、参考文献"""
    try:
        parsed = extract_pdf_with_metadata(pdf_file_path)
        print(f"✅ PDF解析成功: {pdf_file_path}")
        print(f"✅ 段落数：{len(parsed['content_blocks'])}")
        print(f"✅ 作者信息：{'存在' if parsed['authors_block'] else '无'}")
        print(f"✅ 参考文献：{'存在' if parsed['references_block'] else '无'}")
        return parsed
    except Exception as e:
        print(f"❌ PDF解析失败: {e}")
        return {
            "authors_block": "",
            "content_blocks": [],
            "references_block": ""
        }


async def async_execute(task_type_str: str, pdf_file_path: str) -> Dict[str, Any]:
    """异步执行工作流任务"""
    try:
        task_type = TaskType(task_type_str)
        print(f"🚀 开始执行任务: {task_type.value}")
        
        # 提取PDF内容
        parsed = extract_text_from_pdf(pdf_file_path)
        
        if not parsed["content_blocks"]:
            return {"error": "未提取到有效段落"}
        
        input_data = {
            "documents": parsed["content_blocks"],
            "authors": parsed["authors_block"],
            "references": parsed["references_block"]
        }
        
        print("🔄 正在执行多Agent协作流程...")
        result = await workflow_manager.execute_task(task_type, input_data)
        
        print("✅ 任务执行完成!")
        return result["combined_output"]
        
    except Exception as e:
        print(f"❌ 任务执行失败: {e}")
        return {"error": str(e)}


def run_sync(task_type_str: str, pdf_file_path: str) -> Dict[str, Any]:
    """同步包装器"""
    return asyncio.run(async_execute(task_type_str, pdf_file_path))


def print_available_tasks():
    """打印可用的任务类型"""
    print("\n📋 可用的任务类型:")
    for i, task in enumerate(TaskType, 1):
        print(f"  {i}. {task.value}")
    print()


def get_user_input():
    """获取用户输入"""
    print_available_tasks()
    
    # 选择任务类型
    while True:
        try:
            choice = input("请选择任务类型 (输入数字 1-{}): ".format(len(TaskType)))
            task_index = int(choice) - 1
            if 0 <= task_index < len(TaskType):
                task_type = list(TaskType)[task_index]
                break
            else:
                print("❌ 无效选择，请重新输入")
        except ValueError:
            print("❌ 请输入有效数字")
    
    # 输入PDF文件路径
    while True:
        pdf_path = input("\n请输入PDF文件路径: ").strip().strip('"').strip("'")
        if os.path.exists(pdf_path) and pdf_path.lower().endswith('.pdf'):
            break
        else:
            print("❌ 文件不存在或不是PDF文件，请重新输入")
    
    return task_type.value, pdf_path


def main():
    """主函数"""
    print("=" * 60)
    print("📄 PDF 论文总结系统 - 终端版")
    print("=" * 60)
    
    try:
        # 检查命令行参数
        if len(sys.argv) == 3:
            # 通过命令行参数运行
            task_type_str = sys.argv[1]
            pdf_file_path = sys.argv[2]
            
            # 验证任务类型
            valid_tasks = [task.value for task in TaskType]
            if task_type_str not in valid_tasks:
                print(f"❌ 无效的任务类型: {task_type_str}")
                print(f"可用任务类型: {', '.join(valid_tasks)}")
                return
            
            # 验证文件存在
            if not os.path.exists(pdf_file_path):
                print(f"❌ 文件不存在: {pdf_file_path}")
                return
                
        else:
            # 交互式输入
            task_type_str, pdf_file_path = get_user_input()
        
        print(f"\n🎯 任务类型: {task_type_str}")
        print(f"📄 PDF文件: {pdf_file_path}")
        print("=" * 60)
        
        # 执行任务
        result = run_sync(task_type_str, pdf_file_path)
        
        # 输出结果
        print("\n" + "=" * 60)
        print("📊 执行结果:")
        print("=" * 60)
        
        if "error" in result:
            print(f"❌ 错误: {result['error']}")
        else:
            # 格式化输出结果
            formatted_result = json.dumps(result, indent=2, ensure_ascii=False)
            print(formatted_result)
            
            # 可选：保存结果到文件
            save_choice = input("\n💾 是否保存结果到文件? (y/n): ").lower()
            if save_choice in ['y', 'yes']:
                output_file = f"result_{task_type_str}_{os.path.basename(pdf_file_path)}.json"
                with open(output_file, 'w', encoding='utf-8') as f:
                    json.dump(result, f, indent=2, ensure_ascii=False)
                print(f"✅ 结果已保存到: {output_file}")
        
    except KeyboardInterrupt:
        print("\n\n👋 用户中断，程序退出")
    except Exception as e:
        print(f"\n❌ 程序执行出错: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    # 使用方法:
    # 1. 交互式运行: python main.py
    # 2. 命令行运行: python main.py article_summary "/path/to/paper.pdf"
    main()