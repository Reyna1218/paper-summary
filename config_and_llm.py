import os, json, httpx
from typing import List, Dict
import logging

logging.basicConfig(level=logging.INFO)
import sys
import functools

print = functools.partial(print, flush=True)

import asyncio

#硅基流动
# class LLMConfig:
#     """LLM配置类"""
#     def __init__(self, 
#                  api_key: str = None,
#                  base_url: str = "https://api.siliconflow.cn/v1/chat/completions",
#                  model: str = "deepseek-ai/DeepSeek-R1-0528-Qwen3-8B",
#                  temperature: float = 0.7,
#                  max_tokens: int = 2000):
#         self.api_key = api_key or os.getenv("OPENAI_API_KEY")
#         self.base_url = base_url
#         self.model = model
#         self.temperature = temperature
#         self.max_tokens = max_tokens

#         if not self.api_key:
#             raise ValueError("API Key is required. Set OPENAI_API_KEY environment variable or pass api_key parameter.")




# import httpx

# class LLMService:
#     """LLM服务类，兼容 SiliconFlow API"""
    
#     def __init__(self, config: LLMConfig):
#         self.config = config
    
#     async def chat_completion(self, messages: List[Dict[str, str]]) -> str:
#         """兼容 SiliconFlow API 的异步请求"""
#         headers = {
#             "Authorization": f"Bearer {self.config.api_key}",
#             "Content-Type": "application/json"
#         }

#         payload = {
#             "model": self.config.model,
#             "messages": messages,
#             "stream": False,
#             # "max_tokens": self.config.max_tokens,
#             # "enable_thinking": False,
#             # "thinking_budget": 4096,
#             # "min_p": 0.05,
#             # "stop": None,
#             # "temperature": self.config.temperature,
#             # "top_p": 0.7,
#             # "top_k": 50,
#             # "frequency_penalty": 0.5,
#             # "n": 1
#         }

#         #测试token是否有效
#         # payload = {
#         #     "model": "deepseek-ai/DeepSeek-R1-0528-Qwen3-8B",
#         #     "messages": [{"role": "user", "content": "请简要介绍Transformer模型的结构"}],
#         #     "stream": False
#         # }


#         sys.__stdout__.write("=== 请求体 ===\n")
#         sys.__stdout__.write(json.dumps(payload, indent=2, ensure_ascii=False) + "\n")
#         sys.__stdout__.flush()

#             # 重试逻辑
#         max_retries = 3
#         retry_delay = 1  # 重试间隔时间（秒）


#         # for attempt in range(max_retries + 1):  # 总共尝试4次（首次 + 3次重试）
#         #     try:
#         #         async with httpx.AsyncClient() as client:
#         #             response = await client.post(
#         #                 self.config.base_url, 
#         #                 json=payload, 
#         #                 headers=headers, 
#         #                 timeout=60
#         #             )
#         #             response.raise_for_status()
#         #             data = response.json()
#         #             return data['choices'][0]['message']['content']
                    
#         #     except Exception as e:
#         #         if attempt < max_retries:
#         #             print(f"SiliconFlow API 请求失败 (第{attempt + 1}次尝试): {e}")
#         #             print(f"等待 {retry_delay} 秒后重试...")
#         #             await asyncio.sleep(retry_delay)
#         #             retry_delay *= 2  # 指数退避：每次重试间隔时间翻倍
#         #         else:
#         #             print(f"SiliconFlow API 请求失败 (所有重试已用完): {e}")
#         #             return f"API调用失败: {str(e)}"

#         async with httpx.AsyncClient() as client:             
#             try:                 
#                 response = await client.post(self.config.base_url, json=payload, headers=headers, timeout=60)                 
#                 response.raise_for_status()                 
#                 data = response.json()                 
#                 return data['choices'][0]['message']['content']             
#             except Exception as e:                 
#                 print(f"SiliconFlow API 请求失败: {e}")                 
#                 return f"API调用失败: {str(e)}"








#deepseek
# import os
# import json
# import sys
# import functools
# import logging
# from typing import List, Dict
# from openai import OpenAI

# logging.basicConfig(level=logging.INFO)
# print = functools.partial(print, flush=True)


# class LLMConfig:
#     """LLM配置类（适配 DeepSeek OpenAI 接口）"""
#     def __init__(
#         self,
#         api_key: str = "sk-5ba7c86604524c6097a376dec33d1a25",
#         base_url: str = "https://api.deepseek.com",
#         model: str = "deepseek-chat",
#         temperature: float = 0.7,
#         max_tokens: int = 2000
#     ):
#         self.api_key = api_key or os.getenv("OPENAI_API_KEY")
#         self.base_url = base_url
#         self.model = model
#         self.temperature = temperature
#         self.max_tokens = max_tokens

#         if not self.api_key:
#             raise ValueError("API Key is required. Set OPENAI_API_KEY or pass api_key directly.")


# class LLMService:
#     """LLM服务类，适配 DeepSeek OpenAI SDK"""

#     def __init__(self, config: LLMConfig):
#         self.config = config
#         self.client = OpenAI(api_key=self.config.api_key, base_url=self.config.base_url)

#     async def chat_completion(self, messages: List[Dict[str, str]]) -> str:
#         """异步封装的 chat.completions.create 请求"""
#         try:
#             # 打印请求日志
#             sys.__stdout__.write("=== 请求体 ===\n")
#             sys.__stdout__.write(json.dumps(messages, indent=2, ensure_ascii=False) + "\n")
#             sys.__stdout__.flush()

#             # 实际执行请求（在线程池中同步执行）
#             response = await self._run_in_executor(lambda: self.client.chat.completions.create(
#                 model=self.config.model,
#                 messages=messages,
#                 temperature=self.config.temperature,
#                 max_tokens=self.config.max_tokens,
#                 stream=False
#             ))

#             return response.choices[0].message.content

#         except Exception as e:
#             print(f"❌ DeepSeek API 请求失败: {e}")
#             return f"API调用失败: {str(e)}"

#     async def _run_in_executor(self, func):
#         import asyncio
#         loop = asyncio.get_event_loop()
#         return await loop.run_in_executor(None, func)


#gemini
from google import genai
class LLMConfig:
    """LLM配置类（适配 Google Gemini API）"""
    def __init__(
        self,
        api_key: str = None,
        model: str = "gemini-2.0-flash"
    ):
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")
        self.model = model

        if not self.api_key:
            raise ValueError("API Key is required. Set GEMINI_API_KEY or pass api_key directly.")
        

class LLMService:
    """LLM服务类：适配新版 Google Gemini SDK，支持重试"""

    def __init__(self, config: LLMConfig, max_retries: int = 5, retry_delay: int = 5):
        self.config = config
        self.client = genai.Client(api_key=self.config.api_key)
        self.max_retries = max_retries
        self.retry_delay = retry_delay  # 秒

    # async def chat_completion(self, messages: List[Dict[str, str]]) -> str:
    #     """组合 system + user 消息并发送，遇限流自动重试"""
    #     system_msg = ""
    #     user_msg = ""
    #     for msg in messages:
    #         if msg["role"] == "system":
    #             system_msg = msg["content"]
    #         elif msg["role"] == "user":
    #             user_msg = msg["content"]

    #     prompt = f"{system_msg.strip()}\n\n{user_msg.strip()}"

    #     sys.__stdout__.write("=== Gemini 请求体 ===\n")
    #     sys.__stdout__.write(prompt + "\n")
    #     sys.__stdout__.flush()

    #     for attempt in range(1, self.max_retries + 1):
    #         try:
    #             def blocking_request():
    #                 return self.client.models.generate_content(
    #                     model=self.config.model,
    #                     contents=[prompt]
    #                 )
    #             response = await asyncio.get_event_loop().run_in_executor(None, blocking_request)
    #             return response.text.strip()
    #         except Exception as e:
    #             # 检查典型限流
    #             err_str = str(e)
    #             is_limit = "429" in err_str or "RESOURCE_EXHAUSTED" in err_str or "rate limit" in err_str.lower()
    #             if attempt < self.max_retries and is_limit:
    #                 wait_sec = self.retry_delay * attempt  # 可指数递增
    #                 print(f"⚠️ Gemini API 限流/出错（第{attempt}次），等待{wait_sec}秒后重试...\n错误信息：{e}")
    #                 await asyncio.sleep(wait_sec)
    #             else:
    #                 print(f"❌ Gemini API 请求失败: {e}")
    #                 return f"API调用失败: {str(e)}"

    async def chat_completion(self, messages: List[Dict[str, str]]) -> str:
        """组合 system + user 消息并发送，遇限流自动重试，并打印完整请求体"""

        # ✅ 原始拆解逻辑
        system_msg = ""
        user_msg = ""
        for msg in messages:
            if msg["role"] == "system":
                system_msg = msg["content"]
            elif msg["role"] == "user":
                user_msg = msg["content"]

        # ✅ 合并为 Gemini prompt
        prompt = f"{system_msg.strip()}\n\n{user_msg.strip()}"

        # ✅ 打印完整请求体
        sys.__stdout__.write("\n========== Gemini 请求体 ==========\n")
        sys.__stdout__.write(f"[模型]: {self.config.model}\n")
        sys.__stdout__.write(f"[内容预览]:\n{prompt}\n")  # 最多打印 1000 字
        sys.__stdout__.write("====================================\n")
        sys.__stdout__.flush()

        # ✅ 尝试重试
        for attempt in range(1, self.max_retries + 1):
            try:
                def blocking_request():
                    return self.client.models.generate_content(
                        model=self.config.model,
                        contents=[prompt],
                        # generation_config=genai.types.GenerationConfig(
                        #     max_output_tokens=1024,
                        #     temperature=0.7
                        # )
                    )

                response = await asyncio.get_event_loop().run_in_executor(None, blocking_request)
                return response.text.strip()

            except Exception as e:
                err_str = str(e)
                is_limit = "429" in err_str or "RESOURCE_EXHAUSTED" in err_str or "rate limit" in err_str.lower()
                if attempt < self.max_retries and is_limit:
                    wait_sec = self.retry_delay * attempt
                    print(f"⚠️ Gemini API 限流/出错（第{attempt}次），等待 {wait_sec} 秒后重试...\n错误信息：{e}")
                    await asyncio.sleep(wait_sec)
                else:
                    print(f"❌ Gemini API 请求失败: {e}")
                    return f"API调用失败: {str(e)}"

# class LLMService:
#     """LLM服务类：适配新版 Google Gemini SDK"""

#     def __init__(self, config: LLMConfig):
#         self.config = config
#         self.client = genai.Client(api_key=self.config.api_key)

#     async def chat_completion(self, messages: List[Dict[str, str]]) -> str:
#         """组合 system + user 消息并发送，返回模型回复文本"""
#         try:
#             # 拆解 messages
#             system_msg = ""
#             user_msg = ""
#             for msg in messages:
#                 if msg["role"] == "system":
#                     system_msg = msg["content"]
#                 elif msg["role"] == "user":
#                     user_msg = msg["content"]

#             # 拼接完整 prompt
#             prompt = f"{system_msg.strip()}\n\n{user_msg.strip()}"

#             sys.__stdout__.write("=== Gemini 请求体 ===\n")
#             sys.__stdout__.write(prompt + "\n")
#             sys.__stdout__.flush()

#             # 调用 Gemini SDK（注意 contents 是 list）
#             def blocking_request():
#                 return self.client.models.generate_content(
#                     model=self.config.model,
#                     contents=[prompt]
#                 )

#             response = await asyncio.get_event_loop().run_in_executor(None, blocking_request)
#             return response.text.strip()

#         except Exception as e:
#             print(f"❌ Gemini API 请求失败: {e}")
#             return f"API调用失败: {str(e)}"