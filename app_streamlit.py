import streamlit as st
import tempfile
import os
from main2 import run_sync
from workflow import TaskType
import json

st.set_page_config(page_title="基于Agent 论文总结与文献综述系统", layout="wide")
st.title("📄 基于Agent 论文总结与文献综述系统")

# 上传 PDF 文件
pdf_file = st.file_uploader("请上传一篇 PDF 论文", type=["pdf"])

# 动态获取任务类型列表
# task_types = [t.value for t in TaskType]
# task_type = st.selectbox("请选择任务类型", options=task_types)


# 📌 在页面初始化时插入 MathJax 脚本
st.markdown(r"""
<script src="https://polyfill.io/v3/polyfill.min.js?features=es6"></script>
<script src="https://cdn.jsdelivr.net/npm/mathjax@3/es5/tex-mml-chtml.js"></script>
""", unsafe_allow_html=True)


import re

def clean_latex_formula(formula_str: str) -> str:
    """
    清理公式字符串，修复不对称 $、全角字符、尾部标号等问题
    """
    import re

    # 修复不成对的 $：如果只有一边是 $, 则补齐
    if formula_str.count('$') == 1:
        formula_str = f"${formula_str.strip('$')}$"

    # 去除结尾如 ，(17)，,(4)，等尾注内容
    formula_str = re.sub(r'[,，、；;。.]*\s*\(\d+\)$', '', formula_str)
    formula_str = formula_str.replace('\\rightarrow', '\\sim')

    # 替换全角字符（如全角减号）
    formula_str = formula_str.replace('−', '-')  # 全角负号
    formula_str = formula_str.replace('（', '(').replace('）', ')')

    # 清理非法转义
    formula_str = formula_str.replace('\\\\', '\\')
    formula_str = formula_str.replace('\\*', '*')
    formula_str = formula_str.replace('\\"', '"')

    return formula_str.strip()


def is_complex_latex(formula: str) -> bool:
    """判断公式是否过于复杂（KaTeX 不支持）"""
    return any(tag in formula for tag in [
        "\\begin", "\\end", "\\cases", "\\matrix", "\\left", "\\right",
        "\\sum", "\\ln", "\\frac", "\\underset", "\\overset", "\\rightarrow"
    ])

def render_latex(formula: str):
    formula = formula.strip().strip('$').replace('−', '-')
    try:
        if is_complex_latex(formula):
            # 用 MathJax 渲染
            st.markdown(f"$$\n{formula}\n$$", unsafe_allow_html=True)
        else:
            # 默认 KaTeX 渲染器（st.latex）
            st.latex(formula)
    except Exception as e:
        st.warning(f"⚠️ 渲染失败，源码如下：{e}")
        st.code(formula)






#打印总结内容
def render_summary_and_formulas(result: dict, task_type: str = ""):
    """渲染总结和公式内容"""
    if not result:
        st.warning("❗ 未检测到摘要结果")
        return

    # 检查是否有 agent1 键，如果有则使用其内容
    actual_result = result
    if "agent1" in result:
        actual_result = result["agent1"]


     # ===== 📄 渲染摘要内容 =====
    if task_type == "article_summary":
        try:
            if "summary" in actual_result and actual_result["summary"]:
                st.subheader("📄 论文摘要")
                
                summary_str = actual_result["summary"]
                
                # 清理 JSON 代码块标记
                if isinstance(summary_str, str):
                    # 移除 ```json 和 ``` 标记
                    clean_summary = summary_str.strip()
                    if clean_summary.startswith("```json"):
                        clean_summary = clean_summary[7:]  # 移除 ```json
                    if clean_summary.endswith("```"):
                        clean_summary = clean_summary[:-3]  # 移除 ```
                    clean_summary = clean_summary.strip()
                    
                    try:
                        # # 修复常见的 JSON 格式问题
                        # # 替换单个反斜杠为双反斜杠（除了合法的转义序列）
                        # fixed_summary = clean_summary.replace('\\n', '\\\\n').replace('\\t', '\\\\t')
                        # # 但是保留正确的转义序列
                        # fixed_summary = fixed_summary.replace('\\"', '"').replace('\\\\n', '\n').replace('\\\\t', '\t')

                        fixed_summary = clean_summary.encode('utf-8').decode('unicode_escape')

                        
                        # 尝试解析为 JSON
                        summary_data = json.loads(fixed_summary)
                        if isinstance(summary_data, dict):
                            section_mapping = {
                                "background": "🧠 **研究背景与动机**",
                                "methods": "🔧 **主要方法与创新点**",
                                "results": "📊 **实验结果与分析**",
                                "contributions": "🎯 **主要贡献与意义**",
                                "structure": "🗂️ **论文结构概览**"
                            }
                            # 如果是字典，按部分展示
                            for section, content in summary_data.items():
                                section_key = section.lower().strip()  # 👈 添加这行
                                title = section_mapping.get(section_key, f"📌 **{section_key}**")  # 👈 改成 section_key

                                with st.expander(title, expanded=True):
                                    st.markdown(content)
                        else:
                            # 如果不是字典，直接显示
                            st.markdown(str(summary_data))
                    except json.JSONDecodeError as e:
                        # JSON 解析失败，尝试手动提取内容
                        # st.warning("⚠️ JSON 格式有问题，尝试手动解析内容")
                        
                        # 手动提取各部分内容
                        sections = ["background", "methods", "results", "contributions", "structure", "algorithms"]
                        content_found = False
                        
                        for section in sections:
                            # 使用正则表达式查找每个部分
                            import re
                            pattern = f'"{section}"\\s*:\\s*"([^"]*(?:\\\\"[^"]*)*)"'
                            match = re.search(pattern, clean_summary)
                            if match:
                                content = match.group(1)
                                # 处理转义字符
                                content = content.replace('\\"', '"').replace('\\n', '\n').replace('\\t', '\t')
                                with st.expander(f"📌 {section.capitalize()}", expanded=True):
                                    st.markdown(content)
                                content_found = True
                        
                        if not content_found:
                            st.error(f"❌ 无法解析摘要内容")
                            with st.expander("📄 原始摘要内容", expanded=False):
                                st.text(clean_summary)
                else:
                    st.markdown(str(summary_str))
        except Exception as e:
            st.error(f"❌ 摘要渲染出错: {str(e)}")
            st.info("📝 跳过摘要部分，继续处理其他内容...")

    # ===== 🧮 渲染公式解释 =====
    if task_type == "formula_extraction":

        try:
            if "formula_explanations" in actual_result and actual_result["formula_explanations"]:
                st.subheader("🧮 提取公式与解释")
                
                formulas_data = actual_result["formula_explanations"]
                
                # 检查 formula_explanations 是否是字符串
                if isinstance(formulas_data, str):
                    # 清理 JSON 代码块标记
                    clean_formulas = formulas_data.strip()
                    if clean_formulas.startswith("```json"):
                        clean_formulas = clean_formulas[7:]
                    if clean_formulas.endswith("```"):
                        clean_formulas = clean_formulas[:-3]
                    clean_formulas = clean_formulas.strip()
                    
                    try:
                        # 修复 JSON 格式问题
                        fixed_formulas = clean_formulas.replace('\\n', '\\\\n').replace('\\t', '\\\\t')
                        fixed_formulas = fixed_formulas.replace('\\"', '"').replace('\\\\n', '\n').replace('\\\\t', '\t')
                        
                        formulas = json.loads(fixed_formulas)
                    except json.JSONDecodeError as e:
                        # JSON 解析失败，尝试手动提取公式
                        # st.warning("⚠️ 公式 JSON 格式有问题，尝试手动解析公式")
                        
                        import re
                        # 手动提取公式数据
                        formulas = []
                        
                        # 查找所有的公式-解释对
                        # 匹配 "formula": "...", "explanation": "..." 的模式
                        pattern = r'"formula"\s*:\s*"([^"]*(?:\\\\"[^"]*)*)",\s*"explanation"\s*:\s*"([^"]*(?:\\\\"[^"]*)*)"'
                        matches = re.findall(pattern, clean_formulas, re.DOTALL)
                        
                        if matches:
                            for formula_text, explanation_text in matches:
                                # 处理转义字符
                                formula_clean = formula_text.replace('\\"', '"').replace('\\\\', '\\')
                                explanation_clean = explanation_text.replace('\\"', '"').replace('\\\\', '\\')
                                
                                formulas.append({
                                    "formula": formula_clean,
                                    "explanation": explanation_clean
                                })
                        else:
                            # 如果上面的模式不匹配，尝试更简单的匹配
                            formula_pattern = r'"formula"\s*:\s*"([^"]*)"'
                            explanation_pattern = r'"explanation"\s*:\s*"([^"]*)"'
                            
                            formula_matches = re.findall(formula_pattern, clean_formulas)
                            explanation_matches = re.findall(explanation_pattern, clean_formulas)
                            
                            # 配对公式和解释
                            for i in range(min(len(formula_matches), len(explanation_matches))):
                                formulas.append({
                                    "formula": formula_matches[i].replace('\\"', '"'),
                                    "explanation": explanation_matches[i].replace('\\"', '"')
                                })
                        
                        if not formulas:
                            st.error(f"❌ 无法手动解析公式数据: {e}")
                            # with st.expander("🔍 原始公式数据", expanded=False):
                            #     st.code(clean_formulas)
                            with st.expander(f"📌 {section.capitalize()}", expanded=True):
                                import re
                                parts = re.split(r'(\${1,2}.*?\${1,2})', content)  # 拆分文本为公式和普通文本
                                for part in parts:
                                    part = part.strip()
                                    if not part:
                                        continue
                                    if re.match(r'^\${1,2}.*\${1,2}$', part):
                                        try:
                                            render_latex(part.strip('$'))
                                        except:
                                            st.markdown(part)
                                    else:
                                        st.markdown(part)

                            # 不要 return，继续执行后面的代码
                            formulas = []
                else:
                    # 如果已经是解析好的列表
                    formulas = formulas_data
                
                if isinstance(formulas, list) and formulas:
                    for i, formula_item in enumerate(formulas):
                        try:
                            st.markdown(f"**公式 {i+1}:**")

                            raw_formula = formula_item.get("formula", "").strip().strip('$')
                            formula_tex = clean_latex_formula(raw_formula)

                            explanation_text = formula_item.get("explanation", "").strip()

                            # 1. 用 HTML 强制 LaTeX 渲染（支持复杂结构）
                            try:
                                if any(tag in formula_tex for tag in ["\\begin", "\\end", "\\left", "\\right", "\\array", "\\cases", "\\matrix", "\\text"]):
                                    import html

                                    formula_raw = formula_item.get("formula", "")

                                    # Step 1: HTML Unescape (防止 \&amp; 等转义)
                                    formula_raw = html.unescape(formula_raw)

                                    # Step 2: 替换非法转义符号
                                    formula_clean = formula_raw.replace('\\\\', '\\')

                                    # Step 3: 渲染
                                    try:
                                        render_latex(formula_clean)
                                    except:
                                        st.code(formula_clean)
                                        st.warning("⚠️ 复杂公式未能正确渲染，已使用代码格式代替")

                                else:
                                    render_latex(formula_tex)
                            except Exception as e:
                                st.code(f"⚠️ 渲染失败: {formula_tex}")

                            # 2. 渲染解释
                            if explanation_text:
                                st.markdown(f"📘 **解释：** {explanation_text}")

                            if i < len(formulas) - 1:
                                st.markdown("---")
                        except Exception as e:
                            st.error(f"❌ 公式 {i+1} 渲染出错: {str(e)}")
                            continue

                elif isinstance(formulas, list) and not formulas:
                    st.info("📝 未找到有效的公式数据")
                else:
                    st.error("❌ 公式数据格式不正确")
                    st.code(str(formulas))
            else:
                st.info("📝 未找到公式解释数据")
        except Exception as e:
            st.error(f"❌ 公式渲染出错: {str(e)}")
            st.info("📝 跳过公式部分，继续处理其他内容...")

    # ===== 📚 渲染 Agent2 相关文献综述 =====
    if task_type == "literature_review":
        try:
            # st.write("🔍 检查 Agent2 数据...")  # 调试信息
            # st.write(f"Result keys: {list(result.keys())}")  # 显示result的所有键
            
            if "agent2" in result:
                st.subheader("📚 相关文献综述")

                agent2_data = result["agent2"]
                # st.write(f"Agent2 数据类型: {type(agent2_data)}")  # 调试信息

                # 如果是字符串格式，先尝试解析为 dict
                if isinstance(agent2_data, str):
                    try:
                        agent2_data = json.loads(agent2_data)
                        st.success("✅ Agent2 JSON 解析成功")
                    except Exception as e:
                        st.warning(f"Agent2 数据无法解析为 JSON：{e}")
                        # 直接显示字符串内容
                        st.markdown("### 📝 Agent2 原始内容")
                        st.text(agent2_data)
                        agent2_data = {}

                # 渲染文献综述段落
                if isinstance(agent2_data, dict):
                    literature_review = agent2_data.get("literature_review", "")
                    if literature_review:
                        st.markdown("### 📝 文献综述")
                        st.markdown(literature_review)
                    else:
                        st.info("📝 未找到 literature_review 字段")

                    # 渲染引用的参考文献标题
                    reference_sources = agent2_data.get("reference_sources", [])
                    if reference_sources:
                        st.markdown("### 📖 引用文献")
                        for i, ref in enumerate(reference_sources):
                            if isinstance(ref, dict):
                                title = ref.get("title", "未命名文献")
                                author = ref.get("authors", "unknown")
                                year = ref.get("year", "")
                                journal = ref.get("journal", "")
                                keywords = ref.get("keywords", "")
                                st.markdown(f"""
                                **[{i+1}] {author}**
                                **《{title}》**  
                                *({journal})*, {year}  
                                **Keywords**: {keywords}  
                                """)
                            else:
                                st.markdown(f"**[{i+1}] {str(ref)}**")
                    else:
                        st.info("📝 未找到 reference_sources 字段")
                else:
                    st.markdown("### 📝 Agent2 内容")
                    st.write(agent2_data)
            else:
                st.info("📝 未找到 Agent2 的相关文献综述数据")
                st.write("可用的键:", list(result.keys()))
        except Exception as e:
            st.error(f"❌ Agent2 渲染出错: {str(e)}")
            # 显示原始数据用于调试
            with st.expander("🔍 Agent2 调试信息", expanded=False):
                if "agent2" in result:
                    st.code(str(result["agent2"]))
                else:
                    st.write("result 中没有 agent2 键")
                    st.write("可用键:", list(result.keys()))


# if pdf_file:
#     st.success(f"已上传文件：{pdf_file.name}")

#     if st.button("🚀 开始总结"):
#         with st.spinner("AI Agents 正在总结中，请稍候..."):

#             # 保存为临时 PDF
#             with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
#                 tmp.write(pdf_file.read())
#                 tmp_path = tmp.name

#             try:
#                 # 执行工作流
#                 result = run_sync(task_type, tmp_path)
#             finally:
#                 os.unlink(tmp_path)

#         st.success("✅ 总结完成")

#         # 显示结构化结果（JSON 中五个主要字段）
#         if "error" in result:
#             st.error(f"❌ 错误: {result['error']}")
#         else:

#             render_summary_and_formulas(result)

#             # 调试信息（可选，用于查看原始数据结构）
#             with st.expander("🔍 原始数据（调试用）", expanded=False):
#                 st.json(result)



if pdf_file:
    st.success(f"已上传文件：{pdf_file.name}")

    with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
        tmp.write(pdf_file.read())
        tmp_path = tmp.name

    col1, col2, col3 = st.columns(3)

    # with col1:
    #     if st.button("📄 生成文章总结"):
    #         with st.spinner("正在生成文章总结..."):
    #             result = run_sync("article_summary", tmp_path)
    #             st.success("✅ 摘要完成")
    #             # ✅ 渲染原始数据调试区
    #             with st.expander("🔍 原始数据（调试用）", expanded=False):
    #                 st.json(result)
    #             render_summary_and_formulas(result, task_type="article_summary")

    # with col2:
    #     if st.button("🧮 提取公式解释"):
    #         with st.spinner("正在提取公式..."):
    #             result = run_sync("formula_extraction", tmp_path)
    #             st.success("✅ 公式提取完成")
    #             # ✅ 渲染原始数据调试区
    #             with st.expander("🔍 原始数据（调试用）", expanded=False):
    #                 st.json(result)
    #             render_summary_and_formulas(result, task_type="formula_extraction")

    # with col3:
    #     if st.button("📚 检索文献综述"):
    #         with st.spinner("正在生成文献综述..."):
    #             result = run_sync("literature_review", tmp_path)
    #             st.success("✅ 文献综述完成")
    #             # ✅ 渲染原始数据调试区
    #             with st.expander("🔍 原始数据（调试用）", expanded=False):
    #                 st.json(result)
    #             render_summary_and_formulas(result, task_type="literature_review")



    summary_result = None
    formula_result = None
    literature_result = None

    with col1:
        if st.button("📄 生成文章总结"):
            with st.spinner("正在生成文章总结..."):
                summary_result = run_sync("article_summary", tmp_path)
                st.success("✅ 摘要完成")

    with col2:
        if st.button("🧮 提取公式解释"):
            with st.spinner("正在提取公式..."):
                formula_result = run_sync("formula_extraction", tmp_path)
                st.success("✅ 公式提取完成")

    with col3:
        if st.button("📚 检索文献综述"):
            with st.spinner("正在生成文献综述..."):
                literature_result = run_sync("literature_review", tmp_path)
                st.success("✅ 文献综述完成")

    # === 挪出按钮区，统一全宽渲染 ===

    if summary_result:
        # with st.expander("🔍 原始数据（摘要调试）", expanded=False):
        #     st.json(summary_result)
        render_summary_and_formulas(summary_result, task_type="article_summary")

    if formula_result:
        # with st.expander("🔍 原始数据（公式调试）", expanded=False):
        #     st.json(formula_result)
        render_summary_and_formulas(formula_result, task_type="formula_extraction")

    if literature_result:
        # with st.expander("🔍 原始数据（文献调试）", expanded=False):
        #     st.json(literature_result)
        render_summary_and_formulas(literature_result, task_type="literature_review")


    # 删除临时文件
    os.unlink(tmp_path)


