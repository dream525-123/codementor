"""模型调用层:OpenAI 兼容 chat/completions 协议,输出强制 JSON。"""
from __future__ import annotations

import json
import re

import httpx

from .config import settings
from .prompts import SYSTEM_PROMPT


class LLMError(Exception):
    """模型服务调用/解析失败。"""


def extract_json(text: str) -> dict:
    """从模型输出中稳健地提取 JSON 对象(容忍代码围栏与前后缀文本)。"""
    text = text.strip()
    fenced = re.search(r"```(?:json)?\s*(\{.*\})\s*```", text, re.S)
    if fenced:
        text = fenced.group(1)
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end <= start:
        raise ValueError("输出中未找到 JSON 对象")
    return json.loads(text[start: end + 1])


async def chat_json(system_prompt: str, user_prompt: str,
                    model: str | None = None,
                    temperature: float | None = None) -> tuple[dict, dict, dict]:
    """通用 JSON 模式对话,返回 (解析结果, usage, meta)。失败抛 LLMError。

    model/temperature 可覆盖默认配置,供双评分歧检测使用。
    meta 携带 model/temperature/prompt_text/response_text,供 AI 调用台账留痕。
    """
    payload = {
        "model": model or settings.llm_model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": 0.2 if temperature is None else temperature,
        "response_format": {"type": "json_object"},
    }
    headers = {"Authorization": f"Bearer {settings.llm_api_key}"}
    url = f"{settings.llm_base_url}/chat/completions"

    async with httpx.AsyncClient(timeout=settings.llm_timeout) as client:
        try:
            resp = await client.post(url, json=payload, headers=headers)
        except httpx.HTTPError as exc:
            raise LLMError(f"连接模型服务失败: {exc}") from exc
        if resp.status_code == 400:
            # 部分兼容网关不支持 response_format,去掉该字段重试一次
            payload.pop("response_format", None)
            try:
                resp = await client.post(url, json=payload, headers=headers)
            except httpx.HTTPError as exc:
                raise LLMError(f"连接模型服务失败: {exc}") from exc
        if resp.status_code != 200:
            raise LLMError(f"模型服务返回 {resp.status_code}: {resp.text[:300]}")

    data = resp.json()
    try:
        content = data["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise LLMError(f"模型返回结构异常: {json.dumps(data, ensure_ascii=False)[:300]}") from exc

    try:
        parsed = extract_json(content)
    except (ValueError, json.JSONDecodeError) as exc:
        raise LLMError(f"模型输出不是有效 JSON: {str(content)[:200]}") from exc
    meta = {
        "model": payload["model"],
        "temperature": payload["temperature"],
        "prompt_text": user_prompt,
        "response_text": content,
    }
    return parsed, data.get("usage", {}) or {}, meta


async def call_llm(user_prompt: str) -> tuple[dict, dict, dict]:
    """评审专用:调用模型评审,返回 (评审 JSON, token usage, meta)。"""
    return await chat_json(SYSTEM_PROMPT, user_prompt)
