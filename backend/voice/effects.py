"""变声效果：变调 / 变速 / 金属音 / 回声。

优先用 librosa 的相位声码器（音质好、时长不变）；
没装 librosa 时自动降级为「重采样变调」（音调变了语速也会跟着变），
保证功能永远可用。
"""

from __future__ import annotations

import io
import wave

import numpy as np

try:  # 可选：装了 librosa 就用相位声码器，否则用自带的 WSOLA
    import librosa

    HAS_LIBROSA = True
except Exception:  # pragma: no cover - 环境问题
    librosa = None
    HAS_LIBROSA = False


# ---------------------------------------------------------------- 基础


def normalize(y: np.ndarray, peak: float = 0.95) -> np.ndarray:
    y = np.asarray(y, dtype=np.float32)
    if y.size == 0:
        return y
    m = float(np.max(np.abs(y)))
    if m < 1e-6:
        return y
    return np.clip(y * (peak / m), -1.0, 1.0).astype(np.float32)


def _resample(y: np.ndarray, ratio: float) -> np.ndarray:
    """按 ratio 重采样（ratio>1 → 音调变高、时长变短）。"""
    if abs(ratio - 1.0) < 1e-4 or y.size == 0:
        return y
    new_len = max(1, int(round(len(y) / ratio)))
    idx = np.linspace(0, len(y) - 1, new_len, dtype=np.float32)
    return np.interp(idx, np.arange(len(y)), y).astype(np.float32)


# ---------------------------------------------------------------- 变调 / 变速


def _wsola(x: np.ndarray, rate: float, win: int = 1024, tol: int = 256) -> np.ndarray:
    """WSOLA 变速不变调：rate>1 变长（更慢），rate<1 变短。

    纯 numpy 实现，避免为了一个变声功能拖进 librosa / numba 这类重依赖。
    """
    if abs(rate - 1.0) < 1e-3 or x.size < win * 2:
        return x

    x = np.asarray(x, dtype=np.float32)
    hop_out = win // 4
    hop_in = max(1, int(round(hop_out / rate)))
    n_frames = max(1, int(np.ceil(len(x) * rate / hop_out)))

    total = (n_frames - 1) * hop_out + win + tol
    out = np.zeros(total, dtype=np.float32)
    wsum = np.zeros(total, dtype=np.float32)
    window = np.hanning(win).astype(np.float32)

    xp = np.pad(x, (0, win + 2 * tol + 1))
    window_view = np.lib.stride_tricks.sliding_window_view(xp, win)

    prev = None
    for k in range(n_frames):
        target = int(round(k * hop_out / rate))
        target = min(target, len(window_view) - 1)

        if prev is None:
            best = target
        else:
            template = prev[hop_out:hop_out + win]
            if len(template) < win:
                template = np.pad(template, (0, win - len(template)))
            lo = max(0, target - tol)
            hi = min(len(window_view) - 1, target + tol)
            if hi <= lo:
                best = target
            else:
                block = window_view[lo:hi + 1]
                corr = block @ template
                best = lo + int(np.argmax(corr))

        seg = window_view[best].copy()
        start = k * hop_out
        out[start:start + win] += seg * window
        wsum[start:start + win] += window
        prev = seg

    # 重叠相加后按窗函数累积和归一，避免音量被放大 2 倍
    safe = wsum > 0.1
    out[safe] /= wsum[safe]

    return out[: max(1, int(round(len(x) * rate)))]


def pitch_shift(y: np.ndarray, sr: int, semitones: float) -> np.ndarray:
    """移调 n 个半音，尽量保持时长不变。"""
    if abs(semitones) < 0.01 or y.size == 0:
        return y
    if HAS_LIBROSA and y.size >= 4096:
        import warnings

        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            out = librosa.effects.pitch_shift(
                y.astype(np.float32), sr=sr, n_steps=float(semitones)
            )
        return out.astype(np.float32)
    ratio = 2.0 ** (semitones / 12.0)
    return _wsola(_resample(y, ratio), ratio)


def time_stretch(y: np.ndarray, sr: int, rate: float) -> np.ndarray:
    """变速不变调（rate>1 更快）。"""
    if abs(rate - 1.0) < 1e-3 or y.size == 0:
        return y
    if HAS_LIBROSA and y.size >= 4096:
        import warnings

        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            out = librosa.effects.time_stretch(y.astype(np.float32), rate=float(rate))
        return out.astype(np.float32)
    return _wsola(y, rate)


# ---------------------------------------------------------------- 音色效果


def ring_modulate(y: np.ndarray, sr: int, freq: float = 68.0, mix: float = 0.8) -> np.ndarray:
    """环形调制：金属感 / 机器人感。"""
    if mix <= 0 or y.size == 0:
        return y
    t = np.arange(len(y), dtype=np.float32) / sr
    carrier = np.cos(2 * np.pi * freq * t).astype(np.float32)
    out = y * (1.0 - mix) + y * carrier * mix
    return out.astype(np.float32)


def add_echo(y: np.ndarray, sr: int, delay_ms: float = 170.0, decay: float = 0.35,
             repeats: int = 3) -> np.ndarray:
    """简单反馈延迟，做出山谷 / 空旷感。"""
    if decay <= 0 or y.size == 0:
        return y
    d = int(sr * delay_ms / 1000.0)
    if d <= 0 or d >= len(y):
        return y
    out = y.copy()
    for k in range(1, repeats + 1):
        gain = decay ** k
        if gain < 0.02:
            break
        out[k * d:] += gain * y[: len(y) - k * d]
    return out.astype(np.float32)


# ---------------------------------------------------------------- 组合


def apply_preset(y: np.ndarray, sr: int, preset: dict) -> np.ndarray:
    out = np.asarray(y, dtype=np.float32)

    out = pitch_shift(out, sr, float(preset.get("pitch", 0)))
    out = time_stretch(out, sr, float(preset.get("stretch", 1.0)))

    robot = float(preset.get("robot", 0))
    if robot > 0:
        out = ring_modulate(out, sr, freq=float(preset.get("robot_freq", 68.0)), mix=robot)

    echo = float(preset.get("echo", 0))
    if echo > 0:
        out = add_echo(out, sr, decay=echo)

    return normalize(out)


def to_wav_bytes(y: np.ndarray, sr: int) -> bytes:
    pcm = (np.clip(y, -1.0, 1.0) * 32767).astype(np.int16).tobytes()
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm)
    return buf.getvalue()
