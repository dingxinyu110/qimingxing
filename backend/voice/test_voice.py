"""冒烟测试：python3 -m pytest test_voice.py -q"""

import shutil
import wave

import numpy as np
import pytest
from fastapi.testclient import TestClient

import effects
import presets
import tts
from app import app

client = TestClient(app)
SR = 22050
HAS_SAY = shutil.which("say") is not None


def peak_freq(y, sr=SR):
    spec = np.abs(np.fft.rfft(y * np.hanning(len(y))))
    return float(np.fft.rfftfreq(len(y), 1 / sr)[np.argmax(spec)])


def tone(freq=440.0, seconds=1.0, amp=0.5):
    t = np.arange(int(SR * seconds)) / SR
    return (amp * np.sin(2 * np.pi * freq * t)).astype(np.float32)


# ---------------------------------------------------------------- DSP


def test_pitch_up_octave_keeps_duration():
    y = tone(440.0, 1.0)
    out = effects.pitch_shift(y, SR, 12)
    assert abs(len(out) - len(y)) <= SR * 0.02
    assert abs(peak_freq(out) - 880.0) < 15


def test_pitch_down_keeps_frequency_ratio():
    y = tone(440.0, 1.0)
    out = effects.pitch_shift(y, SR, -5)
    assert abs(peak_freq(out) - 440 * 2 ** (-5 / 12)) < 10


def test_pitch_zero_is_identity():
    y = tone()
    assert effects.pitch_shift(y, SR, 0) is y


def test_pitch_preserves_amplitude():
    y = tone(amp=0.6)
    out = effects.pitch_shift(y, SR, 7)
    assert abs(float(np.max(np.abs(out))) - 0.6) < 0.05


def test_time_stretch_lengths():
    y = tone(seconds=2.0)
    assert abs(len(effects.time_stretch(y, SR, 0.88)) - int(SR * 2 * 0.88)) <= 512
    assert abs(len(effects.time_stretch(y, SR, 1.15)) - int(SR * 2 * 1.15)) <= 512


def test_robot_and_echo_do_not_break_signal():
    y = tone()
    r = effects.ring_modulate(y, SR, freq=68, mix=0.85)
    e = effects.add_echo(y, SR, decay=0.4)
    for out in (r, e):
        assert not np.isnan(out).any()
        assert float(np.max(np.abs(out))) <= 1.0 + 1e-6


def test_normalize_clips():
    y = tone(amp=3.0)
    out = effects.normalize(y)
    assert float(np.max(np.abs(out))) <= 0.951


def test_all_presets_produce_valid_audio():
    y = tone(seconds=1.0)
    for p in presets.PRESETS:
        out = effects.apply_preset(y, SR, p)
        assert out.size > 0
        assert not np.isnan(out).any()
        assert float(np.max(np.abs(out))) <= 1.0


def test_wav_bytes_roundtrip():
    data = effects.to_wav_bytes(tone(), SR)
    assert data[:4] == b"RIFF"
    path = "/tmp/_voice_test.wav"
    with open(path, "wb") as f:
        f.write(data)
    with wave.open(path) as w:
        assert w.getframerate() == SR
        assert w.getnchannels() == 1
        assert w.getsampwidth() == 2


# ---------------------------------------------------------------- API


def test_presets_endpoint():
    r = client.get("/api/voice/presets")
    assert r.status_code == 200
    ids = [p["id"] for p in r.json()["presets"]]
    assert "loli" in ids and "robot" in ids


def test_synthesize_empty_text_400():
    r = client.post("/api/voice/synthesize", json={"text": "  "})
    assert r.status_code == 400


def test_synthesize_bad_preset_400():
    r = client.post("/api/voice/synthesize", json={"text": "你好", "preset": "nope"})
    assert r.status_code == 400


@pytest.mark.skipif(not HAS_SAY, reason="需要 macOS say 引擎")
def test_voices_endpoint_lists_chinese_voices():
    r = client.get("/api/voice/voices")
    assert r.status_code == 200
    voices = r.json()["voices"]
    assert len(voices) >= 1
    assert all(v["lang"].startswith("zh") for v in voices)


@pytest.mark.skipif(not HAS_SAY, reason="需要 macOS say 引擎")
def test_synthesize_end_to_end():
    r = client.post("/api/voice/synthesize", json={
        "text": "你好，我是小老师。",
        "voice": "Tingting",
        "preset": "loli",
        "speed": 1.0,
    })
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["url"].endswith(".wav")
    assert data["duration_ms"] > 300
    assert data["size"] > 5000

    audio = client.get(data["url"])
    assert audio.status_code == 200
    assert audio.content[:4] == b"RIFF"
