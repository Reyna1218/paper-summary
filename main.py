import asyncio, json
from config_and_llm import LLMConfig
from workflow import WorkflowManager, TaskType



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
        
