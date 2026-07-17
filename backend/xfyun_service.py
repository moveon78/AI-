"""Unified XFYun integration for every AI capability in this project."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import time
from pathlib import Path
from typing import AsyncGenerator, Iterable

import httpx
from dotenv import load_dotenv


load_dotenv(Path(__file__).with_name(".env"))


class XFYunServiceError(RuntimeError):
    """Safe error type that never includes provider credentials."""


class XFYunService:
    def __init__(self) -> None:
        self.spark_password = os.getenv("XFYUN_SPARK_API_PASSWORD", "").strip()
        self.spark_base_url = os.getenv(
            "XFYUN_SPARK_BASE_URL", "https://spark-api-open.xf-yun.com/x2"
        ).rstrip("/")
        self.spark_model = os.getenv("XFYUN_SPARK_MODEL", "spark-x").strip() or "spark-x"
        self.chatdoc_app_id = os.getenv("XFYUN_CHATDOC_APP_ID", "").strip()
        self.chatdoc_secret = os.getenv("XFYUN_CHATDOC_SECRET", "").strip()
        self.chatdoc_base_url = os.getenv(
            "XFYUN_CHATDOC_BASE_URL", "https://chatdoc.xfyun.cn"
        ).rstrip("/")

    @property
    def spark_configured(self) -> bool:
        return bool(self.spark_password)

    @property
    def chatdoc_configured(self) -> bool:
        return bool(self.chatdoc_app_id and self.chatdoc_secret)

    def status(self) -> dict:
        return {
            "spark": {"configured": self.spark_configured, "model": self.spark_model},
            "chatdoc": {"configured": self.chatdoc_configured},
        }

    def _require_spark(self) -> None:
        if not self.spark_configured:
            raise XFYunServiceError("讯飞 Spark 尚未配置")

    def _require_chatdoc(self) -> None:
        if not self.chatdoc_configured:
            raise XFYunServiceError("讯飞 ChatDoc 尚未配置")

    def _spark_headers(self) -> dict[str, str]:
        self._require_spark()
        return {
            "Authorization": f"Bearer {self.spark_password}",
            "Content-Type": "application/json",
        }

    @staticmethod
    def _messages(system_prompt: str, user_message: str) -> list[dict[str, str]]:
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": user_message})
        return messages

    async def chat(
        self,
        system_prompt: str,
        user_message: str,
        temperature: float = 0.7,
        model: str | None = None,
        user_id: str | int | None = None,
        timeout: float = 90.0,
    ) -> str:
        payload = {
            "model": model or self.spark_model,
            "messages": self._messages(system_prompt, user_message),
            "temperature": temperature,
            "stream": False,
        }
        if user_id is not None:
            payload["user"] = str(user_id)
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                response = await client.post(
                    f"{self.spark_base_url}/chat/completions",
                    headers=self._spark_headers(),
                    json=payload,
                )
                response.raise_for_status()
            data = response.json()
        except httpx.HTTPStatusError as exc:
            raise XFYunServiceError(f"讯飞 Spark 请求失败（HTTP {exc.response.status_code}）") from exc
        except httpx.HTTPError as exc:
            raise XFYunServiceError("讯飞 Spark 网络请求失败") from exc

        if data.get("code") not in (None, 0):
            raise XFYunServiceError("讯飞 Spark 未能完成本次请求")
        try:
            return str(data["choices"][0]["message"]["content"] or "")
        except (KeyError, IndexError, TypeError) as exc:
            raise XFYunServiceError("讯飞 Spark 返回内容格式异常") from exc

    async def stream_chat(
        self,
        system_prompt: str,
        user_message: str,
        temperature: float = 0.7,
        model: str | None = None,
        user_id: str | int | None = None,
    ) -> AsyncGenerator[str, None]:
        payload = {
            "model": model or self.spark_model,
            "messages": self._messages(system_prompt, user_message),
            "temperature": temperature,
            "stream": True,
        }
        if user_id is not None:
            payload["user"] = str(user_id)
        try:
            async with httpx.AsyncClient(timeout=120.0) as client:
                async with client.stream(
                    "POST",
                    f"{self.spark_base_url}/chat/completions",
                    headers=self._spark_headers(),
                    json=payload,
                ) as response:
                    response.raise_for_status()
                    async for line in response.aiter_lines():
                        if not line.startswith("data:"):
                            continue
                        raw = line[5:].strip()
                        if not raw or raw == "[DONE]":
                            continue
                        try:
                            event = json.loads(raw)
                        except json.JSONDecodeError:
                            continue
                        if event.get("code") not in (None, 0):
                            raise XFYunServiceError("讯飞 Spark 流式回复失败")
                        choices = event.get("choices") or []
                        delta = choices[0].get("delta", {}) if choices else {}
                        content = delta.get("content") or ""
                        if content:
                            yield str(content)
        except XFYunServiceError:
            raise
        except httpx.HTTPStatusError as exc:
            raise XFYunServiceError(f"讯飞 Spark 流式请求失败（HTTP {exc.response.status_code}）") from exc
        except httpx.HTTPError as exc:
            raise XFYunServiceError("讯飞 Spark 流式网络请求失败") from exc

    async def chat_stream(self, *args, **kwargs) -> AsyncGenerator[str, None]:
        """Compatibility alias retained for existing agent prompts."""
        async for item in self.stream_chat(*args, **kwargs):
            yield item

    def chatdoc_signature(self, timestamp: int | None = None) -> str:
        self._require_chatdoc()
        stamp = int(timestamp or time.time())
        auth = hashlib.md5(f"{self.chatdoc_app_id}{stamp}".encode("utf-8")).hexdigest()
        digest = hmac.new(
            self.chatdoc_secret.encode("utf-8"), auth.encode("utf-8"), hashlib.sha1
        ).digest()
        return base64.b64encode(digest).decode("utf-8")

    def _chatdoc_headers(self, accept: str | None = None) -> dict[str, str]:
        self._require_chatdoc()
        timestamp = int(time.time())
        headers = {
            "appId": self.chatdoc_app_id,
            "timeStamp": str(timestamp),
            "signature": self.chatdoc_signature(timestamp),
        }
        if accept:
            headers["Accept"] = accept
        return headers

    @staticmethod
    def _chatdoc_error(payload: dict) -> str | None:
        if payload.get("code") in (None, 0):
            return None
        return str(payload.get("desc") or payload.get("message") or "ChatDoc 请求失败")

    async def upload_document(
        self,
        filename: str,
        content: bytes,
        repo_ids: Iterable[str] | None = None,
        parse_type: str = "AUTO",
    ) -> dict:
        data = {"parseType": parse_type, "needSummary": "true"}
        if repo_ids:
            data["repoIds"] = json.dumps(list(repo_ids), ensure_ascii=False)
        try:
            async with httpx.AsyncClient(timeout=120.0) as client:
                response = await client.post(
                    f"{self.chatdoc_base_url}/openapi/v1/file/upload",
                    headers=self._chatdoc_headers(),
                    data=data,
                    files={"file": (filename, content, "application/octet-stream")},
                )
                response.raise_for_status()
            payload = response.json()
        except httpx.HTTPStatusError as exc:
            raise XFYunServiceError(f"ChatDoc 上传失败（HTTP {exc.response.status_code}）") from exc
        except httpx.HTTPError as exc:
            raise XFYunServiceError("ChatDoc 上传网络请求失败") from exc
        if self._chatdoc_error(payload):
            raise XFYunServiceError("ChatDoc 上传失败")
        return payload.get("data") or {}

    async def get_document_status(self, file_id: str) -> str:
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    f"{self.chatdoc_base_url}/openapi/v1/file/status",
                    headers=self._chatdoc_headers(),
                    data={"fileIds": file_id},
                )
                response.raise_for_status()
            payload = response.json()
        except httpx.HTTPError as exc:
            raise XFYunServiceError("ChatDoc 状态查询失败") from exc
        if self._chatdoc_error(payload):
            raise XFYunServiceError("ChatDoc 状态查询失败")
        entries = payload.get("data") or []
        return str(entries[0].get("fileStatus") or "") if entries else ""

    async def stream_document_chat(
        self,
        messages: list[dict[str, str]],
        *,
        file_ids: list[str] | None = None,
        repo_ids: list[str] | None = None,
        temperature: float = 0.2,
    ) -> AsyncGenerator[dict, None]:
        if not file_ids and not repo_ids:
            raise XFYunServiceError("ChatDoc 文档问答缺少文档或知识库")
        payload = {
            "messages": messages,
            "topN": 6,
            "chatExtends": {
                "retrievalFilterPolicy": "REGULAR",
                "temperature": max(0.01, min(float(temperature), 1.0)),
                "outputType": "plain",
            },
        }
        if file_ids:
            payload["fileIds"] = file_ids
        if repo_ids:
            payload["repoIds"] = repo_ids
        try:
            async with httpx.AsyncClient(timeout=120.0) as client:
                async with client.stream(
                    "POST",
                    f"{self.chatdoc_base_url}/openapi/v2/chat",
                    headers=self._chatdoc_headers("text/event-stream"),
                    json=payload,
                ) as response:
                    response.raise_for_status()
                    async for line in response.aiter_lines():
                        if not line.startswith("data:"):
                            continue
                        raw = line[5:].strip()
                        if not raw:
                            continue
                        try:
                            event = json.loads(raw)
                        except json.JSONDecodeError:
                            continue
                        if event.get("code") not in (None, 0):
                            raise XFYunServiceError("ChatDoc 文档问答失败")
                        yield event
        except XFYunServiceError:
            raise
        except httpx.HTTPStatusError as exc:
            raise XFYunServiceError(f"ChatDoc 文档问答失败（HTTP {exc.response.status_code}）") from exc
        except httpx.HTTPError as exc:
            raise XFYunServiceError("ChatDoc 文档问答网络请求失败") from exc


ai_client = XFYunService()
