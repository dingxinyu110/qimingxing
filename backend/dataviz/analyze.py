"""聚合、图表推荐与洞察生成。"""

from __future__ import annotations

import re
from typing import Any, Dict, List

import pandas as pd

_DATE_HINT = re.compile(r"^\d{4}\s*[-/.年]\s*\d{1,2}|^\d{4}\s*年")

AGG_LABELS = {"sum": "求和", "avg": "平均值", "count": "计数", "max": "最大值", "min": "最小值"}
CHART_LABELS = {
    "bar": "柱状图", "hbar": "条形图", "line": "折线图",
    "area": "面积图", "pie": "饼图", "doughnut": "环形图", "scatter": "散点图",
}
MAX_POINTS = 5000
TOTAL_WORDS = ("合计", "总计", "小计", "总和", "total", "sum")


def _to_float(v: Any) -> float:
    """把 "1,280,000" / "12%" / 3.5 统一转成浮点数。"""
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return float(v) if pd.notna(v) else float("nan")
    s = str(v).strip().replace(",", "").replace("，", "").replace(" ", "")
    if not s:
        return float("nan")
    if s.endswith("%"):
        try:
            return float(s[:-1]) / 100
        except ValueError:
            return float("nan")
    try:
        return float(s)
    except ValueError:
        return float("nan")


def _num(series: pd.Series) -> pd.Series:
    return series.map(_to_float).astype("float64")


def _agg(values: pd.Series, how: str) -> float:
    if how == "count":
        return float(values.notna().sum())
    if how == "sum":
        return float(values.sum())
    if how == "avg":
        return float(values.mean()) if values.notna().any() else 0.0
    if how == "max":
        return float(values.max()) if values.notna().any() else 0.0
    if how == "min":
        return float(values.min()) if values.notna().any() else 0.0
    return float(values.sum())


def pick_default_sheet(sheets: List[Dict[str, Any]]) -> str:
    """多张表时，挑最像“能画图”的那张（数值列多、行数适中）。"""
    def score(s: Dict[str, Any]) -> float:
        num = len(s.get("numeric_columns", []))
        cat = len(s.get("category_columns", []))
        rows = s.get("row_count", 0)
        return num * 3 + (2 if 0 < cat <= 30 else 0) - (2 if rows > 5000 else 0)

    return max(sheets, key=score)["name"]


def suggest(df: pd.DataFrame) -> Dict[str, Any]:
    """给一份表推荐默认的维度 / 指标 / 图型。"""
    num_cols, cat_cols, date_cols = [], [], []
    for col in df.columns:
        s = df[col]
        numeric = _num(s)
        ratio = numeric.notna().mean() if len(s) else 0

        if ratio >= 0.8 and s.nunique(dropna=True) >= 2:
            num_cols.append(col)
            continue
        try:
            parsed = pd.to_datetime(s, errors="coerce")
            if parsed.notna().mean() >= 0.8:
                date_cols.append(col)
                continue
        except Exception:
            pass
        if s.nunique(dropna=True) <= max(50, int(len(df) * 0.8)):
            cat_cols.append(col)

    # 维度优先：有像样的时间列就先看趋势，否则选取值适中的分类列
    dim, chart_type = None, "bar"
    if date_cols and df[date_cols[0]].nunique(dropna=True) >= 4:
        dim, chart_type = date_cols[0], "line"
    elif cat_cols:
        order = {c: i for i, c in enumerate(df.columns)}
        good = [c for c in cat_cols if 2 <= df[c].nunique(dropna=True) <= 30]
        dim = (good or cat_cols)[0] if (good or cat_cols) else None
        if dim:
            dim = sorted(good or cat_cols, key=lambda c: order.get(c, 999))[0]
        if dim and df[dim].nunique(dropna=True) > 12:
            chart_type = "hbar"

    # 指标：默认只放一个，优先名字像“主指标”的列（销售额 / 合计 / 人数），否则取第一个数值列
    metrics = []
    if num_cols:
        import re as _re
        primary = _re.compile(r"销售额|金额|收入|营收|合计|总计|总数|人数|销量|数量|分数|得分|占比")
        metrics = [next((c for c in num_cols if primary.search(str(c))), num_cols[0])]

    if not metrics and dim:
        chart_type = "pie"

    agg = "sum" if metrics else "count"

    return {
        "dim": dim,
        "metrics": metrics,
        "chart_type": chart_type,
        "agg": agg,
        "numeric_columns": num_cols,
        "category_columns": cat_cols,
        "date_columns": date_cols,
    }


def _fmt(v: float) -> str:
    if v is None:
        return "-"
    if abs(v) >= 10000:
        return f"{v:,.0f}"
    if abs(v) >= 100:
        return f"{v:,.1f}"
    return f"{v:,.2f}".rstrip("0").rstrip(".")


def build_chart(
    df: pd.DataFrame,
    dim: str,
    metrics: List[str],
    agg: str = "sum",
    chart_type: str = "bar",
    top_n: int = 12,
) -> Dict[str, Any]:
    if dim not in df.columns:
        raise ValueError(f"维度列不存在：{dim}")
    metrics = [m for m in metrics if m in df.columns]
    if chart_type == "scatter":
        raise ValueError("scatter 请调用 build_scatter")

    work = df.copy()
    work["__dim__"] = work[dim].where(work[dim].notna(), "（空）").astype(str)

    # 很多 Excel 末尾带一行“合计/总计”，画进去会把图压扁，默认剔除
    mask = work["__dim__"].str.strip().str.lower().isin(TOTAL_WORDS)
    dropped = int(mask.sum())
    if dropped:
        work = work[~mask]

    if not metrics:  # 只做计数
        grouped = work.groupby("__dim__").size().reset_index(name="计数")
        categories = grouped["__dim__"].tolist()
        series = [{"name": "记录数", "data": [float(x) for x in grouped["计数"]]}]
    else:
        series: List[Dict[str, Any]] = []
        grouped = work.groupby("__dim__")
        frame = pd.DataFrame({"__dim__": [k for k, _ in grouped]})
        for m in metrics:
            frame[m] = [_agg(_num(g[m]), agg) for _, g in grouped]
        categories = frame["__dim__"].tolist()
        for m in metrics:
            series.append({"name": f"{m}（{AGG_LABELS.get(agg, agg)}）", "data": [float(x) for x in frame[m]]})

    # 排序：时间维度按时间，其余按第一个指标降序
    raw_dim = df[dim]
    is_date = pd.api.types.is_datetime64_any_dtype(raw_dim)
    if not is_date and categories:
        hits = sum(1 for c in categories if _DATE_HINT.match(str(c)))
        is_date = hits >= len(categories) * 0.8

    parsed = pd.to_datetime(pd.Series(categories), errors="coerce") if is_date else None
    if is_date and parsed is not None and parsed.notna().all():
        order = parsed.sort_values().index.tolist()
    else:
        is_date = False
        order = sorted(range(len(categories)), key=lambda i: series[0]["data"][i], reverse=True)

    categories = [categories[i] for i in order]
    for s in series:
        s["data"] = [s["data"][i] for i in order]

    # 类别太多时保留前 top_n 个，其余归入「其他」
    truncated = 0
    if len(categories) > top_n and not is_date:
        keep = top_n - 1
        truncated = len(categories) - keep
        if agg in ("sum", "count"):
            tail = categories[keep:]
            categories = categories[:keep] + ["其他"]
            for s in series:
                rest = sum(s["data"][keep:])
                s["data"] = s["data"][:keep] + [rest]
            note = f"已按数值排序，只显示前 {keep} 项，其余 {truncated} 项合并为「其他」"
        else:
            categories = categories[:keep]
            for s in series:
                s["data"] = s["data"][:keep]
            note = f"已按数值排序，只显示前 {keep} 项（{agg} 不适合合并，其余 {truncated} 项未显示）"
    else:
        note = ""

    if dropped:
        note = (note + "；" if note else "") + f"已自动排除 {dropped} 行合计/总计"

    insights = _insights(categories, series, agg, dim, truncated, is_date)

    return {
        "categories": categories,
        "series": series,
        "agg": agg,
        "dim": dim,
        "metrics": metrics,
        "chart_type": chart_type,
        "is_date": is_date,
        "note": note,
        "insights": insights,
        "total_points": len(categories),
    }


def build_scatter(df: pd.DataFrame, x: str, y: str) -> Dict[str, Any]:
    if x not in df.columns or y not in df.columns:
        raise ValueError("散点图需要两个数值列")

    sub = df[[x, y]].copy()
    sub[x] = _num(sub[x])
    sub[y] = _num(sub[y])
    sub = sub.dropna()
    if len(sub) > MAX_POINTS:
        sub = sub.sample(MAX_POINTS, random_state=42)

    points = [[float(r[x]), float(r[y])] for _, r in sub.iterrows()]

    corr = None
    if len(sub) > 2:
        c = sub[x].corr(sub[y])
        corr = None if pd.isna(c) else round(float(c), 3)

    insights = [f"共 {len(points)} 个有效数据点"]
    if corr is not None:
        strength = "强" if abs(corr) >= 0.7 else "中等" if abs(corr) >= 0.4 else "弱"
        direction = "正" if corr > 0 else "负"
        insights.append(f"{x} 与 {y} 呈{strength}{direction}相关（r = {corr}）")

    return {
        "categories": [],
        "series": [{"name": f"{y} ~ {x}", "data": points}],
        "x": x, "y": y,
        "chart_type": "scatter",
        "correlation": corr,
        "insights": insights,
        "total_points": len(points),
        "note": "",
    }


def _insights(categories: List[str], series: List[Dict[str, Any]], agg: str, dim: str,
              truncated: int, is_date: bool = False) -> List[str]:
    out: List[str] = []
    if not categories or not series:
        return out

    data = series[0]["data"]
    if not data:
        return out

    total = sum(abs(v) for v in data)
    top_i = max(range(len(data)), key=lambda i: data[i])
    low_i = min(range(len(data)), key=lambda i: data[i])

    if agg == "sum":
        out.append(f"「{categories[top_i]}」最高，合计 {_fmt(data[top_i])}")
        if total > 0:
            out.append(f"占全部合计的 {data[top_i] / total * 100:.1f}%")
        out.append(f"最低为「{categories[low_i]}」，{_fmt(data[low_i])}")
    elif agg == "avg":
        out.append(f"「{categories[top_i]}」平均值最高，{_fmt(data[top_i])}")
        out.append(f"整体平均 {_fmt(sum(data) / len(data))}")
    elif agg == "count":
        out.append(f"「{categories[top_i]}」记录最多，{_fmt(data[top_i])} 条")
        out.append(f"共 {len(categories)} 个分类，合计 {_fmt(sum(data))} 条")
    else:
        out.append(f"「{categories[top_i]}」最大，{_fmt(data[top_i])}")
        out.append(f"「{categories[low_i]}」最小，{_fmt(data[low_i])}")

    if len(data) >= 2 and is_date:
        first, last = data[0], data[-1]
        if first:
            delta = (last - first) / abs(first) * 100
            if abs(delta) >= 1:
                word = "上升" if delta > 0 else "下降"
                out.append(f"从「{categories[0]}」到「{categories[-1]}」{word} {abs(delta):.1f}%")

    if truncated:
        out.append(f"另有 {truncated} 个分类已合并或省略")
    return out
