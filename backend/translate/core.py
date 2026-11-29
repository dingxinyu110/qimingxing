"""翻译核心：切句 / 提示词 / 结果对齐。

这一层不依赖 FastAPI，方便直接嵌进你们已有的后端。
"""

from __future__ import annotations

import json
import re
from typing import List, Tuple

# ---------------------------------------------------------------- 语言 & 风格

LANGUAGES = {
    "zh": "中文",
    "en": "英语",
    "ja": "日语",
    "ko": "韩语",
    "fr": "法语",
    "de": "德语",
    "es": "西班牙语",
    "ru": "俄语",
}

STYLES = {
    "standard": {
        "label": "标准",
        "prompt": "译文准确、自然、符合目标语言的书面表达习惯，保留原文语气与格式。",
    },
    "casual": {
        "label": "口语化",
        "prompt": "像日常聊天一样自然，可以调整语序、补充语气词，但不要增删信息。",
    },
}


# ---------------------------------------------------------------- 切句

_SENT_SPLIT = re.compile(r"(?<=[。！？!?；;])|(?<=[.!?])(?=\s|$)|\n+")


def split_sentences(text: str, max_len: int = 180) -> List[str]:
    """按句号/问号/感叹号/分号/换行切句，过长的句子再按逗号切。"""
    text = (text or "").strip()
    if not text:
        return []

    pieces: List[str] = []
    for chunk in _SENT_SPLIT.split(text):
        chunk = (chunk or "").strip()
        if not chunk:
            continue
        while len(chunk) > max_len:
            cut = chunk.rfind("，", 0, max_len)
            if cut < max_len // 2:
                cut = chunk.rfind(" ", 0, max_len)
            if cut < max_len // 3:
                cut = max_len
            pieces.append(chunk[:cut].strip())
            chunk = chunk[cut:].strip()
        if chunk:
            pieces.append(chunk)
    return pieces


def detect_language(text: str) -> str:
    """轻量规则检测，够用且零成本。"""
    if not text:
        return "unknown"
    cjk = len(re.findall(r"[\u4e00-\u9fff]", text))
    kana = len(re.findall(r"[\u3040-\u30ff]", text))
    hangul = len(re.findall(r"[\uac00-\ud7af]", text))
    cyrillic = len(re.findall(r"[\u0400-\u04ff]", text))
    latin = len(re.findall(r"[A-Za-z]", text))
    total = max(len(re.sub(r"\s", "", text)), 1)

    if kana / total > 0.05:
        return "ja"
    if hangul / total > 0.05:
        return "ko"
    if cjk / total > 0.2:
        return "zh"
    if cyrillic / total > 0.2:
        return "ru"
    if latin / total > 0.2:
        return "en"
    return "en"


# ---------------------------------------------------------------- 提示词


def build_messages(
    segments: List[str],
    source: str,
    target: str,
    style: str,
    glossary: List[Tuple[str, str]],
) -> list:
    target_name = LANGUAGES.get(target, target)
    source_name = LANGUAGES.get(source, "自动识别")
    style_prompt = STYLES.get(style, STYLES["standard"])["prompt"]
    n = len(segments)

    if glossary:
        glossary_text = "；".join(f"「{a}」固定译为「{b}」" for a, b in glossary)
    else:
        glossary_text = "无"

    numbered = "\n".join(f"{i + 1}. {s}" for i, s in enumerate(segments))

    system = (
        "你是专业翻译引擎。只输出 JSON，不要解释、不要 Markdown 代码块。"
        "输入是若干段文本，输出必须是与输入等长、同序的译文数组。"
    )
    user = f"""把下面 {n} 段文本从{source_name}翻译成{target_name}。

要求：
1. 逐段翻译，严格输出 {{"translations": ["译文1", "译文2", ...]}}，数组长度必须等于 {n}，顺序与输入一致。
2. {style_prompt}
3. 保留原文中的专有名词、数字、单位、URL；不增删信息。
4. 术语表（必须严格采用）：{glossary_text}
5. 只输出 JSON，不要输出原文，不要编号。

原文：
{numbered}"""
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]


# ---------------------------------------------------------------- 解析


def _strip_code_fence(raw: str) -> str:
    raw = raw.strip()
    if raw.startswith("```"):
        raw = re.sub(r"^```[a-zA-Z]*\s*", "", raw)
        raw = re.sub(r"\s*```$", "", raw)
    return raw.strip()


def parse_translations(raw: str, expected: int) -> List[str]:
    """尽量从模型输出里抠出等长的译文数组；失败时降级按行切。"""
    text = _strip_code_fence(raw)

    data = None
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        match = re.search(r'\{.*?"translations".*?\}', text, re.S)
        if match:
            try:
                data = json.loads(match.group(0))
            except json.JSONDecodeError:
                data = None

    if isinstance(data, dict):
        items = data.get("translations") or data.get("result") or []
    elif isinstance(data, list):
        items = data
    else:
        items = []

    items = [str(x).strip() for x in items if str(x).strip()]
    if len(items) == expected:
        return items
    if len(items) > expected:
        return items[:expected]

    # 降级：按行拆，缺的用原文占位，保证前端不错位
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    lines = lines[:expected]
    while len(lines) < expected:
        lines.append("")
    return lines


def make_segments(sources: List[str], translations: List[str]) -> List[dict]:
    return [
        {"src": s, "dst": t}
        for s, t in zip(sources, translations)
    ]
