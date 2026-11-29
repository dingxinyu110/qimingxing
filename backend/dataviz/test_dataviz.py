"""冒烟测试：python3 -m pytest test_dataviz.py -q"""

import io

import pandas as pd
import pytest
from fastapi.testclient import TestClient

import analyze
import ingest
from app import app

client = TestClient(app)

CSV = """月份,地区,销售额,订单数
2025-01,华东,128000,320
2025-01,华北,96000,260
2025-02,华东,112000,280
2025-02,华北,91000,250
2025-03,华东,156000,390
2025-03,华北,120000,330
""".encode("utf-8")


# ---------------------------------------------------------------- 解析


def test_csv_types():
    ds = ingest.load("a.csv", CSV)
    sheet = ds["sheets"][0]
    types = {c["name"]: c["type"] for c in sheet["columns"]}
    assert types["月份"] == "date"
    assert types["地区"] == "category"
    assert types["销售额"] == "number"
    assert sheet["row_count"] == 6


def test_csv_gbk_fallback():
    data = "名称,数量\n苹果,3\n香蕉,5\n".encode("gbk")
    ds = ingest.load("b.csv", data)
    assert ds["sheets"][0]["row_count"] == 2


def test_unsupported_file():
    with pytest.raises(ingest.IngestError):
        ingest.load("c.pdf", b"%PDF-1.4")


def test_empty_csv():
    with pytest.raises(ingest.IngestError):
        ingest.load("d.csv", b"\n\n")


def test_docx_table():
    docx = pytest.importorskip("docx")
    doc = docx.Document()
    doc.add_paragraph("下面是数据表")
    t = doc.add_table(rows=4, cols=3)
    for i, row in enumerate([["城市", "销量", "增长率"], ["北京", "120", "0.12"],
                             ["上海", "90", "0.08"], ["广州", "60", "0.05"]]):
        for j, v in enumerate(row):
            t.cell(i, j).text = v
    buf = io.BytesIO()
    doc.save(buf)

    ds = ingest.load("e.docx", buf.getvalue())
    sheet = ds["sheets"][0]
    assert sheet["row_count"] == 3
    assert [c["name"] for c in sheet["columns"]] == ["城市", "销量", "增长率"]
    assert "销量" in sheet["numeric_columns"]


def test_docx_without_table():
    docx = pytest.importorskip("docx")
    doc = docx.Document()
    doc.add_paragraph("只有文字，没有表格")
    buf = io.BytesIO()
    doc.save(buf)
    with pytest.raises(ingest.IngestError):
        ingest.load("f.docx", buf.getvalue())


# ---------------------------------------------------------------- 聚合


@pytest.fixture
def df():
    return pd.DataFrame({
        "地区": ["华东", "华北", "华南", "华东", "华北", "华南"],
        "销售额": [10, 8, 6, 12, 9, 7],
        "订单数": [100, 80, 60, 120, 90, 70],
    })


def test_suggest(df):
    s = analyze.suggest(df)
    assert s["dim"] == "地区"
    assert "销售额" in s["metrics"]
    assert s["chart_type"] in ("bar", "hbar", "line", "pie")


def test_build_chart_sum(df):
    p = analyze.build_chart(df, "地区", ["销售额"], agg="sum", chart_type="bar")
    assert p["categories"][0] == "华东"
    assert p["series"][0]["data"][0] == 22
    assert len(p["insights"]) >= 2


def test_build_chart_avg(df):
    p = analyze.build_chart(df, "地区", ["销售额"], agg="avg", chart_type="bar")
    assert p["series"][0]["data"][0] == 11


def test_build_chart_count(df):
    p = analyze.build_chart(df, "地区", [], agg="count", chart_type="bar")
    assert p["series"][0]["data"][0] == 2


def test_topn_bucket():
    df = pd.DataFrame({
        "品类": [f"品类{i}" for i in range(20)],
        "销量": list(range(20, 0, -1)),
    })
    p = analyze.build_chart(df, "品类", ["销量"], agg="sum", chart_type="bar", top_n=8)
    assert len(p["categories"]) == 8
    assert p["categories"][-1] == "其他"
    assert p["series"][0]["data"][-1] == sum(range(1, 14))


def test_comma_numbers_aggregate():
    df2 = pd.DataFrame({"城市": ["北京", "上海"], "销售额": ["1,280,000", "980,000"]})
    p = analyze.build_chart(df2, "城市", ["销售额"], agg="sum")
    assert p["series"][0]["data"] == [1280000.0, 980000.0]
    assert analyze.suggest(df2)["metrics"] == ["销售额"]


def test_total_row_dropped():
    df2 = pd.DataFrame({"地区": ["华东", "华北", "合计"], "销售额": [10, 8, 18]})
    p = analyze.build_chart(df2, "地区", ["销售额"], agg="sum")
    assert "合计" not in p["categories"]
    assert "合计" in p["note"]


def test_scatter(df):
    p = analyze.build_scatter(df, "销售额", "订单数")
    assert len(p["series"][0]["data"]) == 6
    assert p["correlation"] is not None


def test_bad_dim(df):
    with pytest.raises(ValueError):
        analyze.build_chart(df, "不存在", ["销售额"])


# ---------------------------------------------------------------- 接口


def test_upload_and_chart():
    files = {"file": ("sale.csv", CSV, "text/csv")}
    r = client.post("/api/dataviz/upload", files=files)
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["dataset"]["kind"] == "csv"
    assert data["suggest"]["dim"] == "地区"

    chart = client.post("/api/dataviz/chart", json={
        "id": data["dataset"]["id"],
        "sheet": "CSV",
        "dim": "地区",
        "metrics": ["销售额"],
        "agg": "sum",
        "chart_type": "bar",
    })
    assert chart.status_code == 200, chart.text
    body = chart.json()
    assert body["categories"]
    assert body["chart_label"] == "柱状图"


def test_unknown_dataset():
    r = client.post("/api/dataviz/chart", json={"id": "nope", "sheet": "CSV", "dim": "a"})
    assert r.status_code == 404


def test_scatter_requires_two_metrics():
    files = {"file": ("sale.csv", CSV, "text/csv")}
    ds = client.post("/api/dataviz/upload", files=files).json()["dataset"]
    r = client.post("/api/dataviz/chart", json={
        "id": ds["id"], "sheet": "CSV", "dim": "地区",
        "metrics": ["销售额"], "chart_type": "scatter",
    })
    assert r.status_code == 400
