# rag_keyword_assistant.py

import matplotlib.pyplot as plt
from wordcloud import WordCloud
from collections import Counter
from sentence_transformers import SentenceTransformer, util
from dashscope import Generation
from pymilvus import MilvusClient
import dashscope

# ===================== 基础配置 =====================
embedding_model = SentenceTransformer("BAAI/bge-base-en")
dashscope.api_key = "sk-b5ec61e11ed94a278a182dc5b4b66982"

CLUSTER_ENDPOINT = "https://in03-aced7b1713cc596.serverless.ali-cn-hangzhou.cloud.zilliz.com.cn"
TOKEN = "0d40fa7fa90130d689aea78f2b913e3444124d6f07b8f021f57deb16f703aad480480bca7f11088b5a105e08d4b73660c2044267" 
# connect to milvus
client = MilvusClient(
    uri=CLUSTER_ENDPOINT,
    token=TOKEN 
)

# ===================== 工具函数 =====================
def translate_to_english(text):
    messages = [{"role": "user", "content": f"{text}"}]
    translation_options = {"source_lang": "auto", "target_lang": "English"}
    response = Generation.call(
        model="qwen-mt-turbo",
        messages=messages,
        result_format='message',
        translation_options=translation_options
    )
    return response.output.choices[0].message.content

def retrieve_relevant_docs(query, top_k=20):
    if any('\u4e00' <= char <= '\u9fff' for char in query):
        query = translate_to_english(query)
    embedding = embedding_model.encode(query).tolist()
    results = client.search(
        collection_name="literature_collection",
        data=[embedding],
        output_fields=["title", "abstract", "keywords"],
        limit=top_k,
        anns_field="keywords_embedding",
        search_params={"metric_type": "COSINE", "params": {"nprobe": 10}},
    )
    return [hit['entity'] for hit in results[0]]

def generate_wordcloud_from_keywords(docs):
    keywords = []
    for doc in docs:
        kws = doc.get("keywords", "")
        if kws:
            keywords.extend([k.strip().lower() for k in kws.split(";")])
    counter = Counter(keywords)
    wordcloud = WordCloud(width=800, height=400, background_color='white').generate_from_frequencies(counter)
    plt.figure(figsize=(10, 5))
    plt.imshow(wordcloud, interpolation='bilinear')
    plt.axis("off")
    plt.title("Relevant Keyword Cloud", fontsize=16)
    plt.show()
    return counter

def rank_keywords_by_similarity(keywords_counter, query):
    keywords = list(keywords_counter.keys())
    query_embedding = embedding_model.encode(query, convert_to_tensor=True)
    keyword_embeddings = embedding_model.encode(keywords, convert_to_tensor=True)
    scores = util.cos_sim(query_embedding, keyword_embeddings)[0]
    ranked_keywords = sorted(zip(keywords, scores.tolist()), key=lambda x: x[1], reverse=True)
    return ranked_keywords[:5]  # top-5

def build_contextual_prompt(query, ranked_keywords, retrieved_docs):
    keywords_text = ", ".join([kw for kw, _ in ranked_keywords])
    docs_context = "\n".join([f"Title: {doc['title']}\nAbstract: {doc['abstract']}" for doc in retrieved_docs])
    prompt = (
        "你是一位科研助理，请根据以下资料与关键词，回答用户的问题：\n\n"
        f"相关关键词（系统筛选）: {keywords_text}\n\n"
        f"文献上下文:\n{docs_context}\n\n"
        f"用户问题: {query}\n回答："
    )
    return prompt

def generate_answer(prompt):
    response = Generation.call(
        model="qwen-max",
        prompt=prompt
    )
    return response.output.text

# ===================== 主入口函数 =====================
def rag_keyword_assistant(query):
    print(f"用户问题: {query}")
    print("开始检索相关文献...")
    docs = retrieve_relevant_docs(query)
    print(f"检索到 {len(docs)} 篇相关文献")
    print("生成关键词云...")
    keyword_counter = generate_wordcloud_from_keywords(docs)
    print("关键词排序...")
    top_keywords = rank_keywords_by_similarity(keyword_counter, query)
    print("构建上下文提示...")
    final_prompt = build_contextual_prompt(query, top_keywords, docs)
    print("生成回答...")
    answer = generate_answer(final_prompt)
    return answer, docs

# ===================== 测试示例 =====================
if __name__ == '__main__':
    question = "请介绍什么是分位数回归"
    result, docs = rag_keyword_assistant(question)
    print("\n===== AI 回答 =====\n")
    print(result)
    print("\n===== 相关文献 =====\n")
    for doc in docs:
        print(f"Title: {doc['title']}")
        print(f"Abstract: {doc['abstract']}")
        print("\n")
