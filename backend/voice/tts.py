"""TTS 引擎：macOS `say`（离线、免费、延迟低）。

换引擎时只要保持 `synthesize(text, voice, speed) -> (numpy 波形, 采样率)` 这个签名，
上层 API 和变声效果都不用动。
"""

from __future__ import annotations

import re
import shutil
import subprocess
import tempfile
import wave
from typing import List, Tuple

import numpy as np

from presets import VOICE_LABELS

SR = 22050
DEFAULT_VOICE = "Tingting"
MAX_CHARS = 500


class TTSError(RuntimeError):
    pass


def engine_available() -> bool:
    return shutil.which("say") is not None


def _base_name(name: str) -> str:
    return name.split(" (")[0].strip()


def list_voices() -> List[dict]:
    """解析 `say -v ?` 里所有中文音色。"""
    if not engine_available():
        return []

    raw = subprocess.run(
        ["say", "-v", "?"], capture_output=True, text=True, timeout=10
    ).stdout

    seen = set()
    voices: List[dict] = []
    for line in raw.splitlines():
        m = re.match(r"^(.*?)\s{2,}(zh_[A-Z]{2})\s*(?:#.*)?$", line)
        if not m:
            continue
        name, lang = m.group(1).strip(), m.group(2)
        base = _base_name(name)
        if base in seen:
            continue
        seen.add(base)
        label, desc = VOICE_LABELS.get(base, (base, "系统音色"))
        voices.append({
            "id": name,
            "label": label,
            "desc": desc,
            "lang": lang,
            "region": {"zh_CN": "普通话", "zh_TW": "台湾", "zh_HK": "粤语"}.get(lang, lang),
        })

    # 普通话优先，婷婷排第一
    voices.sort(key=lambda v: (v["lang"] != "zh_CN", v["label"] != "婷婷", v["label"]))
    return voices


def read_wav(path: str) -> Tuple[np.ndarray, int]:
    with wave.open(path, "rb") as w:
        sr = w.getframerate()
        channels = w.getnchannels()
        width = w.getsampwidth()
        frames = w.readframes(w.getnframes())

    if width != 2:
        raise TTSError(f"不支持的采样位宽：{width * 8} bit")

    data = np.frombuffer(frames, dtype=np.int16).astype(np.float32) / 32768.0
    if channels > 1:
        data = data.reshape(-1, channels).mean(axis=1)
    return data, sr


def synthesize(text: str, voice: str = DEFAULT_VOICE, speed: float = 1.0) -> Tuple[np.ndarray, int]:
    """调用 say 合成语音，返回 float32 波形（-1~1）。"""
    if not engine_available():
        raise TTSError("当前系统没有 say 命令（非 macOS），请改用 Edge-TTS 或云端 TTS")
    text = (text or "").strip()
    if not text:
        raise TTSError("文本为空")
    if len(text) > MAX_CHARS:
        raise TTSError(f"文本过长，最多 {MAX_CHARS} 字")

    rate = max(80, min(400, int(round(180 * float(speed)))))

    def _run(v: str, path: str) -> None:
        proc = subprocess.run(
            ["say", "-v", v, "-r", str(rate), "-o", path,
             "--file-format=WAVE", "--data-format=LEI16@22050", text],
            capture_output=True, text=True, timeout=40,
        )
        if proc.returncode != 0:
            raise TTSError(proc.stderr.strip() or "say 执行失败")

    with tempfile.NamedTemporaryFile(suffix=".wav") as tmp:
        try:
            _run(voice, tmp.name)
            data, sr = read_wav(tmp.name)
        except Exception:
            # 音色失效时退回默认音色，别让整个请求失败
            if voice != DEFAULT_VOICE:
                _run(DEFAULT_VOICE, tmp.name)
                data, sr = read_wav(tmp.name)
            else:
                raise

    if len(data) < sr * 0.1:
        raise TTSError("合成结果为空，可能是音色不可用")
    return data, sr
