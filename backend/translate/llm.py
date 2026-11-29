"""模型调用层：OpenAI 兼容接口（DeepSeek / OpenAI / 通义 / 智谱都能接）。

没有配置 Key 时自动进入「演示模式」，返回内置示例译文，
保证断网、没 Key 的现场也能把界面流程走完。
"""

from __future__ import annotations

import os
import time
from typing import Dict, List, Tuple

import httpx


class LLMError(RuntimeError):
    """调用上游模型失败（网络 / 鉴权 / 限流 / 返回格式）。"""


def config() -> Tuple[str, str, str]:
    """返回 (api_key, base_url, model)。"""
    if os.getenv("DEEPSEEK_API_KEY"):
        default_base, default_model = "https://api.deepseek.com", "deepseek-flash"
    else:
        default_base, default_model = "https://api.openai.com/v1", "gpt-4o-mini"

    key = (os.getenv("DEEPSEEK_API_KEY") or os.getenv("OPENAI_API_KEY") or "").strip()
    base = (os.getenv("LLM_BASE_URL") or default_base).rstrip("/")
    model = (os.getenv("LLM_MODEL") or default_model).strip()
    return key, base, model


def is_mock() -> bool:
    return not config()[0]


def chat(messages: List[dict], temperature: float = 0.2, timeout: float = 60.0) -> str:
    """调用 /chat/completions，返回文本内容。"""
    key, base, model = config()
    if not key:
        raise LLMError("未配置 API Key")
    if not key.isascii() or key.lower() in {"sk-xxxx", "sk-xxx", "your-api-key", "replace-me"}:
        raise LLMError("API Key 仍是占位内容，请管理员检查服务器配置")

    url = f"{base}/chat/completions"
    payload: Dict = {
        "model": model,
        "messages": messages,
        "temperature": temperature,
        "stream": False,
    }
    # DeepSeek / OpenAI 都支持 json_object；个别兼容网关不支持，可用环境变量关掉
    if os.getenv("LLM_JSON_MODE", "1") != "0":
        payload["response_format"] = {"type": "json_object"}

    last_err: Exception | None = None
    for attempt in range(2):
        try:
            with httpx.Client(timeout=timeout) as client:
                resp = client.post(
                    url,
                    headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
                    json=payload,
                )
            if resp.status_code in (429, 500, 502, 503, 504) and attempt == 0:
                time.sleep(1.2)
                continue
            if resp.status_code >= 400:
                detail = resp.text[:300]
                raise LLMError(f"上游返回 {resp.status_code}：{detail}")
            data = resp.json()
            return data["choices"][0]["message"]["content"] or ""
        except httpx.HTTPError as exc:  # 网络层错误
            last_err = exc
            if attempt == 0:
                time.sleep(1.2)
                continue
            raise LLMError(f"网络请求失败：{exc}") from exc

    raise LLMError(f"调用失败：{last_err}")


# ---------------------------------------------------------------- 演示模式

_PHRASEBOOK = {
    ("zh", "en", "standard"): {
        "指针变量存储对象的地址。": "A pointer variable stores the address of an object.",
        "通过解引用，可以访问该地址对应的对象。": "Dereferencing lets you access the object at that address.",
    },
    ("en", "zh", "standard"): {
        "Learning by teaching is the most effective way to learn.":
            "通过教别人来学习，是最有效的学习方式。",
        "The best way to understand something is to explain it to someone else.":
            "理解一件事最好的方式，就是把它讲给别人听。",
    },
}


def mock_translate(
    segments: List[str], target: str, style: str, source: str = "zh"
) -> Tuple[List[str], str]:
    """演示模式：命中示例句就返回内置译文，否则给占位符。"""
    book = _PHRASEBOOK.get((source, target, style)) or _PHRASEBOOK.get((source, target, "standard")) or {}
    out: List[str] = []
    for seg in segments:
        out.append(book.get(seg, f"〔演示模式译文〕{seg}"))
    return out, "mock"
