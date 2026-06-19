import httpx
import json
from typing import AsyncGenerator

class MoonshotAI:
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = "https://api.moonshot.cn/v1"
        self.headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }

    async def chat(self, system_prompt: str, user_message: str, temperature: float = 0.7,
                   model: str = "moonshot-v1-8k") -> str:
        """非流式聊天"""
        payload = {
            "model": model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message}
            ],
            "temperature": temperature,
            "stream": False
        }
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                f"{self.base_url}/chat/completions",
                headers=self.headers,
                json=payload
            )
            if response.status_code != 200:
                return f"AI服务暂时不可用(状态码:{response.status_code})"
            result = response.json()
            return result["choices"][0]["message"]["content"]

    async def chat_stream(self, system_prompt: str, user_message: str, temperature: float = 0.7,
                          model: str = "moonshot-v1-8k") -> AsyncGenerator[str, None]:
        """流式聊天"""
        payload = {
            "model": model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message}
            ],
            "temperature": temperature,
            "stream": True
        }
        async with httpx.AsyncClient(timeout=60.0) as client:
            try:
                response = await client.post(
                    f"{self.base_url}/chat/completions",
                    headers=self.headers,
                    json=payload
                )
                if response.status_code != 200:
                    yield f"AI服务暂时不可用(状态码:{response.status_code})"
                    return
                async for line in response.aiter_lines():
                    if line.startswith("data: ") and line != "data: [DONE]":
                        try:
                            chunk = json.loads(line[6:])
                            content = chunk["choices"][0].get("delta", {}).get("content", "")
                            if content:
                                yield content
                        except:
                            pass
            except Exception as e:
                yield f"连接错误: {str(e)}"

ai_client = MoonshotAI(api_key="sk-22Zg7Cuwc2h7pYAOzPK95fxtdt8t9bcNnDoznofLKnbrPTuy")
