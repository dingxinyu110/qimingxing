"""统一入口的冒烟测试：python3 -m pytest test_gateway.py -q"""

from fastapi.testclient import TestClient

from gateway import app

client = TestClient(app)


def test_landing_page():
    r = client.get("/")
    assert r.status_code == 200
    assert "小老师" in r.text
    assert "/translate/" in r.text and "/voice/" in r.text and "/dataviz/" in r.text


def test_gateway_health():
    r = client.get("/api/gateway/health")
    assert r.status_code == 200
    names = [m["name"] for m in r.json()["modules"]]
    assert "翻译" in names and "变声" in names and "数据可视化" in names


def test_translate_page():
    r = client.get("/translate/")
    assert r.status_code == 200
    assert "翻译" in r.text


def test_voice_page():
    r = client.get("/voice/")
    assert r.status_code == 200
    assert "变声" in r.text


def test_dataviz_page():
    r = client.get("/dataviz/")
    assert r.status_code == 200
    assert "数据可视化" in r.text


def test_dataviz_echarts_served():
    r = client.get("/dataviz/static/vendor/echarts.min.js")
    assert r.status_code == 200
    assert len(r.content) > 500000


def test_voice_health_under_prefix():
    r = client.get("/voice/api/voice/health")
    assert r.status_code == 200
    assert r.json()["ok"] is True


def test_translate_health_under_prefix():
    r = client.get("/translate/api/health")
    assert r.status_code == 200
    assert "mode" in r.json()


def test_vision_page():
    r = client.get("/vision/")
    assert r.status_code == 200
    assert "物体识别" in r.text


def test_vision_assets_served():
    js = client.get("/vision/detector.js")
    assert js.status_code == 200
    model = client.get("/vision/models/yolov8n.onnx")
    assert model.status_code == 200
    assert len(model.content) > 10 * 1024 * 1024


def test_photo_page():
    r = client.get("/photo/")
    assert r.status_code == 200
    assert "拍照识题" in r.text


def test_photo_assets():
    kb = client.get("/photo/data/kb.json")
    assert kb.status_code == 200
    assert len(kb.json()) >= 10
    lang = client.get("/photo/vendor/chi_sim.traineddata.gz")
    assert lang.status_code == 200
    assert len(lang.content) > 1000000


def test_camera_page():
    r = client.get("/camera/")
    assert r.status_code == 200
    assert "拍摄与编辑" in r.text


def test_camera_editor_script():
    r = client.get("/camera/editor.js")
    assert r.status_code == 200
    assert "PhotoEditor" in r.text


def test_judge_page_and_health():
    assert client.get("/judge/").status_code == 200
    r = client.get("/judge/api/judge/health")
    assert r.status_code == 200
    assert r.json()["problems"] >= 5


def test_judge_submit_through_gateway():
    code = '#include <stdio.h>\nint main(void){long long a,b;scanf("%lld %lld",&a,&b);printf("%lld\\n",a+b);return 0;}\n'
    r = client.post("/judge/api/judge/submit", json={"problem_id": "a-plus-b", "code": code})
    assert r.status_code == 200
    assert r.json()["verdict"] == "AC"


def test_frontends_use_relative_api():
    """三个页面的请求都必须是相对路径，否则挂到子路径下会 404。"""
    for path in ("/translate/", "/voice/", "/dataviz/"):
        html = client.get(path).text
        assert 'fetch("/api/' not in html, path
        assert 'src="/static/' not in html, path
