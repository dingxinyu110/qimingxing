"""统一的大模型调用入口（零第三方依赖，只用标准库）。

为什么不用 openai SDK？因为一次调用本来就是：一个 POST + 一段 JSON。
看懂这一层，换任何厂商都只是改 URL 和字段，不会被 SDK 绑架。
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from dataclasses import dataclass

# DeepSeek 的 OpenAI 兼容地址；换厂商只改这两个环境变量
BASE_URL = os.getenv("LLM_BASE_URL", "https://api.deepseek.com")
MODEL = os.getenv("LLM_MODEL", "deepseek-flash")

# 单价（元 / 百万 token），只用于估算
PRICE_IN = float(os.getenv("PRICE_IN", "2"))
PRICE_OUT = float(os.getenv("PRICE_OUT", "8"))


class LLMConfigError(RuntimeError):
    pass


class LLMCallError(RuntimeError):
    pass


def _api_key() -> str:
    key = (os.getenv("DEEPSEEK_API_KEY") or os.getenv("OPENAI_API_KEY") or "").strip()
    if not key:
        raise LLMConfigError(
            "服务端未配置 AI 模型密钥。请管理员在运行后端的机器上设置 DEEPSEEK_API_KEY，重启服务后重试。"
        )
    # HTTP 头只能放 ASCII。中文/全角字符会让 urllib 报 latin-1 编码错误，
    # 而那个报错完全看不出真正原因，所以在这里提前拦住。
    if not key.isascii() or key.lower() in {"sk-xxxx", "sk-xxx", "your-api-key", "replace-me"}:
        raise LLMConfigError(
            "AI 模型密钥仍是占位内容。请管理员检查服务器中的 DEEPSEEK_API_KEY，并重启服务。"
        )
    return key


def _clean_text(s: str) -> str:
    """去掉无法用 UTF-8 编码的字符（典型是半个 emoji / 代理对残片）。"""
    return s.encode("utf-8", "ignore").decode("utf-8", "ignore")


def estimate_cost(prompt_tokens: int, completion_tokens: int) -> float:
    return prompt_tokens / 1e6 * PRICE_IN + completion_tokens / 1e6 * PRICE_OUT


@dataclass
class UsageInfo:
    """一次调用的用量。字段名和 API 返回保持一致，方便对照。"""

    prompt_tokens: int = 0
    completion_tokens: int = 0


@dataclass
class Usage:
    """累计用量。每次调用后 add()，随时能算花了多少钱。"""

    prompt_tokens: int = 0
    completion_tokens: int = 0

    def add(self, u: UsageInfo | None) -> None:
        if u is None:
            return
        self.prompt_tokens += u.prompt_tokens
        self.completion_tokens += u.completion_tokens

    @property
    def cost(self) -> float:
        return estimate_cost(self.prompt_tokens, self.completion_tokens)


def chat_raw(
    messages: list[dict],
    tools: list[dict] | None = None,
    temperature: float = 0.7,
    max_tokens: int = 800,
    timeout: float = 60.0,
) -> tuple[dict, UsageInfo]:
    """发一轮对话，返回完整的 message（可能含 tool_calls）。"""
    safe_messages = [
        {**m, "content": _clean_text(m["content"])}
        if isinstance(m.get("content"), str)
        else m
        for m in messages
    ]
    body = {
        "model": MODEL,
        "messages": safe_messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
        "stream": False,
        "thinking": {"type": "disabled"},
    }
    if tools:
        body["tools"] = tools

    req = urllib.request.Request(
        url=BASE_URL.rstrip("/") + "/chat/completions",
        data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {_api_key()}",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        # 401 密钥错 / 402 余额不足 / 429 限流 / 400 参数错
        detail = e.read().decode("utf-8", errors="ignore")[:300]
        if e.code >= 500:
            raise LLMCallError("AI 模型服务暂时异常，请稍后重试。") from e
        raise LLMCallError(f"HTTP {e.code}: {detail}") from e
    except urllib.error.URLError as e:
        raise LLMCallError(f"网络错误: {e.reason}") from e

    try:
        msg = data["choices"][0]["message"]
    except (KeyError, IndexError) as e:
        raise LLMCallError(f"返回格式异常: {str(data)[:300]}") from e

    u = data.get("usage") or {}
    return msg, UsageInfo(
        prompt_tokens=u.get("prompt_tokens", 0),
        completion_tokens=u.get("completion_tokens", 0),
    )


def chat(
    messages: list[dict],
    temperature: float = 0.7,
    max_tokens: int = 800,
    timeout: float = 60.0,
) -> tuple[str, UsageInfo]:
    """发一轮对话，只要文本。需要工具调用时用 chat_raw。"""
    msg, u = chat_raw(
        messages, temperature=temperature, max_tokens=max_tokens, timeout=timeout
    )
    return (msg.get("content") or ""), u
