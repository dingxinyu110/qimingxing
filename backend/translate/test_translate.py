"""冒烟测试：python3 -m pytest test_translate.py -q"""

import os

os.environ.pop("DEEPSEEK_API_KEY", None)
os.environ.pop("OPENAI_API_KEY", None)

import core
import llm
from fastapi.testclient import TestClient

import app as app_module

client = TestClient(app_module.app)


def test_split_sentences_zh():
    segs = core.split_sentences("第一句。第二句！第三句？")
    assert segs == ["第一句。", "第二句！", "第三句？"]


def test_split_sentences_en():
    segs = core.split_sentences("Hello world. How are you? Fine; thanks.")
    assert segs == ["Hello world.", "How are you?", "Fine;", "thanks."]


def test_split_long_sentence():
    segs = core.split_sentences("啊" * 50 + "，" + "啊" * 50, max_len=60)
    assert len(segs) == 2


def test_detect_language():
    assert core.detect_language("今天天气很好") == "zh"
    assert core.detect_language("This is a test") == "en"
    assert core.detect_language("これはテストです") == "ja"
    assert core.detect_language("안녕하세요") == "ko"


def test_parse_translations_plain_json():
    out = core.parse_translations('{"translations": ["a", "b"]}', 2)
    assert out == ["a", "b"]


def test_parse_translations_with_fence_and_noise():
    raw = '```json\n{"translations": ["甲", "乙"]}\n```'
    assert core.parse_translations(raw, 2) == ["甲", "乙"]


def test_parse_translations_short_fallback_pads():
    out = core.parse_translations("only one line", 3)
    assert len(out) == 3


def test_health_mock():
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["mode"] == "mock"


def test_translate_mock_sample():
    text = "指针变量存储对象的地址。"
    r = client.post("/api/translate", json={
        "text": text, "source": "auto", "target": "en", "style": "standard"
    })
    assert r.status_code == 200
    data = r.json()
    assert data["detected"] == "zh"
    assert data["segments"][0]["dst"].startswith("A pointer variable")


def test_translate_empty_400():
    r = client.post("/api/translate", json={"text": "   ", "target": "en"})
    assert r.status_code == 400


def test_translate_bad_target_400():
    r = client.post("/api/translate", json={"text": "你好", "target": "xx"})
    assert r.status_code == 400


def test_index_page_served():
    r = client.get("/")
    assert r.status_code == 200
    assert "翻译" in r.text
