# pdf_extractor.py

#支持结构如下
# {
#   "authors_block": "作者信息 + 单位",
#   "content_blocks": List[Document],   # 传给 agent1
#   "references_block": "参考文献原文"  # 留给 RAG
# }




import fitz  # PyMuPDF
from langchain.schema import Document
from typing import List, Dict
from typing import Dict, Any




#=========================识别公式===========================
import subprocess
import time

# def start_pix2tex_api():
#     # 在后台启动 pix2tex.api.run
#     proc = subprocess.Popen(
#         ["python", "-m", "pix2tex.api.run"],
#         stdout=subprocess.DEVNULL,
#         stderr=subprocess.DEVNULL
#     )
#     # 等待服务器准备好（可以用更优雅的检测方式）
#     time.sleep(10)
#     return proc

from pdf2image import convert_from_path

def convert_pdf_to_images(pdf_path):
    return convert_from_path(pdf_path, dpi=300)

from PIL import Image

import re

# def is_probably_formula(text: str) -> bool:
#     text = text.strip()
#     if not text or len(text) < 4:
#         return False

#     # 排除自然语言定义句
#     natural_words = ['let', 'where', 'such that', 'assume', 'if', 'then', 'thus', 'the']
#     if any(word in text.lower() for word in natural_words):
#         return False

#     # 允许简单公式但必须包含关键数学符号（至少 1 个）
#     math_symbols = ['=', '^', '∫', '∑', '/', '*', '_', '+', '-', '\\', '√', '→', '<', '>']
#     if not any(sym in text for sym in math_symbols):
#         return False

#     # 符号数量门槛放宽：不少于 2 个数学符号，或至少 1 个结构型表达
#     symbol_count = sum(text.count(sym) for sym in math_symbols)
#     has_formula_structure = re.search(r'(\\frac|\\sum|\\int|\\lim|\\sqrt|\^|_|\{.+\}|→)', text)

#     return symbol_count >= 2 or has_formula_structure

# def crop_formula_line(page_img: Image.Image, y0: float) -> Image.Image:
#     # 简化：用固定高度区域裁剪（你可结合 bbox 精细控制）
#     height = 50  # 像素
#     width = page_img.width
#     top = int(y0 - height / 2)
#     bottom = int(y0 + height / 2)
#     return page_img.crop((0, top, width, bottom))

import requests
import base64
import io

# def pix2tex_infer(img: Image.Image) -> str:
#     buffered = io.BytesIO()
#     img.save(buffered, format="PNG")
#     img_base64 = base64.b64encode(buffered.getvalue()).decode()

#     resp = requests.post(
#         "http://localhost:8501/predict",
#         json={"image": f"data:image/png;base64,{img_base64}"}
#     )
    
#     #打印返回内容
#     print(f"[📤 请求] status: {resp.status_code}")
#     try:
#         resp_json = resp.json()
#         print(f"[📥 响应内容] {resp_json}")
#         return resp_json.get("latex", "")
#     except Exception as e:
#         return ""




#===========================跳过目录页============================
import re

# def is_table_of_contents_page(lines: List[tuple]) -> bool:
#     """
#     更强判断目录页：允许点线和页码被拆成独立行，只要至少 6 个目录标题就认定为目录页
#     """
#     if len(lines) < 10:
#         return False

#     toc_like_titles = 0
#     for i in range(len(lines)):
#         text = lines[i][0].strip()

#         # 条件：以数字开头 + 包含关键词或 . 点线
#         is_title = re.match(r"^(\d+(\.\d+)*\s+)", text)
#         has_dots = '.' in text or 'Contents' in text or 'Approach' in text

#         # 结尾是页码也 OK（即便不在同一行）
#         ends_with_number = re.search(r"\d{1,3}$", text)

#         if is_title and (has_dots or ends_with_number):
#             toc_like_titles += 1

#     return toc_like_titles >= 6  # 调整阈值即可

def is_table_of_contents_page(lines: List[tuple]) -> bool:
    """
    粗暴策略：如果该页中点号 `.` 出现总数超过20次，就判断为目录页。
    """
    dot_count = sum(line[0].count('. . .') for line in lines)
    return dot_count > 5




#=============================统计正文字体大小===========================
from collections import Counter

def detect_body_font_size(doc) -> float:
    font_sizes = []
    for page_index in range(min(3, len(doc))):  # 只看前3页
        page = doc[page_index]
        blocks = page.get_text("dict")["blocks"]
        for block in blocks:
            for line in block.get("lines", []):
                spans = line.get("spans", [])
                for span in spans:
                    if "text" in span and span["text"].strip():
                        font_sizes.append(round(span["size"], 1))
    counter = Counter(font_sizes)
    most_common_size, _ = counter.most_common(1)[0]
    return most_common_size











#===========================提取文字（包括插入公式）============================
def is_section_heading(text: str, font_size: float, body_font_size: float) -> bool:
    """切分段落的逻辑"""
    # 满足这些条件之一即可判断为标题
    if len(text.strip()) < 10 and font_size >= body_font_size * 1.3:
        return True
    text_clean = text.lower().strip()
    if font_size < 11:
        return False
    if len(text_clean) > 100:
        return False
    # if any(text_clean.startswith(prefix) for prefix in ["1 ", "2 ", "3 ", "4 ", "5 "]):
    #     return True
    # if any(text_clean.startswith(ch) for ch in ["i ", "ii ", "iii "]):
    #     return True
    # if font_size >= body_font_size * 1.3 and text_clean in ["introduction", "related work", "method", "experiments", "results", "discussion","approach","conclusion"]:
    #     return True
    return False


def extract_pdf_with_metadata(pdf_path: str) -> Dict[str, Any]:
    doc = fitz.open(pdf_path)

    body_font_size = detect_body_font_size(doc)
    print(f"🧠 正文字体大小判定为：{body_font_size}")


    authors_block = ""
    references_block = ""
    content_docs: List[Document] = []

    references_started = False
    content_started = False
    current_section = "Uncategorized"
    section_buffer = ""
    has_formula_in_section = False  # 🟢 新增布尔变量用于标记段落中是否包含公式

    page_images = convert_pdf_to_images(pdf_path)
    # pix2tex_proc = start_pix2tex_api()

    for page_index, page in enumerate(doc):
        page_img = page_images[page_index]
        blocks = page.get_text("dict")["blocks"]
        lines = []
        

        for block in blocks:
            for line in block.get("lines", []):
                spans = line.get("spans", [])
                if not spans:
                    continue
                full_text = " ".join(span["text"].strip() for span in spans if span["text"].strip())
                if not full_text:
                    continue
                size = max(span["size"] for span in spans)
                y0 = spans[0]["bbox"][1]
                x0 = spans[0]["bbox"][0]
                lines.append((full_text, size, x0, y0))

        # 在生成 lines 之后，加入判断目录页逻辑
        if is_table_of_contents_page(lines):
            print(f"⚠️ 跳过目录页：page {page_index+1}")
            continue
        else:
            print("未识别目录页")

        temp_paragraph = ""

        for text, font_size, x0, y0 in lines:
            # ✅ 检测参考文献开始
            if any(k in text.lower() for k in ["references", "bibliography", "参考文献"]):
                references_started = True

            if references_started:
                references_block += text + "\n"
                continue

            # ✅ 抽取 Abstract 作为正文起点
            if "abstract" or "摘 要" in text.lower():
                content_started = True
                if section_buffer.strip():
                    content_docs.append(Document(
                        page_content=section_buffer.strip(),
                        metadata={"section": current_section, "contains_formula": has_formula_in_section}
                    ))
                section_buffer = ""
                has_formula_in_section = False
                current_section = "Abstract"
                temp_paragraph += text.strip() + " "
                continue

            # ✅ 抽取作者信息（Abstract 前）
            if not content_started:
                authors_block += text + "\n"
                continue

            # ✅ 判断是否新章节
            if is_section_heading(text, font_size, body_font_size):
                if section_buffer.strip():
                    content_docs.append(Document(
                        page_content=section_buffer.strip(),
                        metadata={"section": current_section, "contains_formula": has_formula_in_section}
                    ))
                section_buffer = ""
                has_formula_in_section = False
                current_section = text.strip()
                temp_paragraph += text.strip() + " "
                continue

            # ✅ 如果是公式行，单独提取，OCR，并加入 content_docs
            # if is_probably_formula(text):
            #     try:
            #         formula_img = crop_formula_line(page_img, y0)
            #         formula_latex = pix2tex_infer(formula_img)
            #     except Exception as e:
            #         formula_latex = ""
                
            #     temp_paragraph += f"[公式：${formula_latex}$] "
            #     has_formula_in_section = True
            #     print(f"📐 提取公式：{formula_latex} (page {page_index+1})")
            #     continue

            # ✅ 其余普通正文行拼进 temp_paragraph
            temp_paragraph += text.strip() + " "

        # ✅ 将 temp_paragraph 写入 section_buffer
        section_buffer += temp_paragraph.strip() + "\n"


        # 文档最后一节补齐
    if section_buffer.strip():
        content_docs.append(Document(
            page_content=section_buffer.strip(),
            metadata={"section": current_section,
                      "contains_formula": has_formula_in_section
            }
        ))

    return {
        "authors_block": authors_block.strip(),
        "content_blocks": content_docs,
        "references_block": references_block.strip()
    }
