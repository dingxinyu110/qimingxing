"""文档解析：把 Excel / CSV / Word 里的表格，统一读成「数据集」。

输出结构：
{
  "id": "...", "filename": "...", "kind": "excel|csv|word",
  "sheets": [
     {"name": "Sheet1", "columns": [{"name","type","unique"}],
      "row_count": 123, "preview": [[...]], "insights": [...]}
  ]
}
"""

from __future__ import annotations

import io
import math
import re
import uuid
from typing import Any, Dict, List, Optional

import pandas as pd

MAX_ROWS = 50000
PREVIEW_ROWS = 12
MAX_SIZE = 20 * 1024 * 1024

SUPPORTED = {".xlsx", ".xlsm", ".csv", ".docx"}


class IngestError(Exception):
    pass


# ---------------------------------------------------------------- 类型推断


_NUM_RE = re.compile(r"^-?\d{1,3}(,\d{3})*(\.\d+)?$|^-?\d+(\.\d+)?$")


def _to_number(v: Any) -> Optional[float]:
    if v is None or v == "":
        return None
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        if isinstance(v, float) and (math.isnan(v) or math.isinf(v)):
            return None
        return float(v)
    s = str(v).strip().replace(",", "").replace("，", "")
    if s.endswith("%"):
        try:
            return float(s[:-1]) / 100
        except ValueError:
            return None
    if _NUM_RE.match(s):
        try:
            return float(s)
        except ValueError:
            return None
    return None


def infer_column_type(series: pd.Series) -> str:
    values = [v for v in series.tolist() if v is not None and str(v).strip() != "" and not (
        isinstance(v, float) and math.isnan(v))]
    if not values:
        return "empty"

    numeric = sum(1 for v in values if _to_number(v) is not None)
    if numeric / len(values) >= 0.8:
        return "number"

    parsed = pd.to_datetime(pd.Series(values), errors="coerce")
    if parsed.notna().mean() >= 0.8:
        return "date"

    return "category"


# ---------------------------------------------------------------- 清洗


def _clean_frame(df: pd.DataFrame) -> pd.DataFrame:
    df = df.dropna(how="all").dropna(axis=1, how="all")

    names, seen = [], {}
    for i, col in enumerate(df.columns):
        name = str(col).strip()
        if not name or name.lower().startswith("unnamed"):
            name = f"列{i + 1}"
        if name in seen:
            seen[name] += 1
            name = f"{name}_{seen[name]}"
        else:
            seen[name] = 0
        names.append(name)
    df.columns = names

    if len(df) > MAX_ROWS:
        df = df.head(MAX_ROWS)

    df = df.where(pd.notna(df), None)
    return df


def _json_safe(v: Any) -> Any:
    if v is None:
        return None
    if isinstance(v, (pd.Timestamp,)):
        return v.strftime("%Y-%m-%d")
    if isinstance(v, float):
        if math.isnan(v) or math.isinf(v):
            return None
        return round(v, 6)
    if isinstance(v, (int, str, bool)):
        return v
    return str(v)


def _sheet_payload(name: str, df: pd.DataFrame) -> Dict[str, Any]:
    columns = []
    for col in df.columns:
        t = infer_column_type(df[col])
        columns.append({
            "name": col,
            "type": t,
            "unique": int(df[col].nunique(dropna=True)),
        })

    preview = [
        [_json_safe(v) for v in row]
        for row in df.head(PREVIEW_ROWS).itertuples(index=False, name=None)
    ]

    return {
        "name": name,
        "columns": columns,
        "row_count": int(len(df)),
        "preview": preview,
        "numeric_columns": [c["name"] for c in columns if c["type"] == "number"],
        "category_columns": [c["name"] for c in columns if c["type"] in ("category", "date")],
    }


# ---------------------------------------------------------------- 解析器


def _read_excel(data: bytes) -> Dict[str, pd.DataFrame]:
    book = pd.read_excel(io.BytesIO(data), sheet_name=None, header=0)
    return {name: _clean_frame(df) for name, df in book.items() if not df.empty}


def _read_csv(data: bytes) -> Dict[str, pd.DataFrame]:
    last_err = None
    for enc in ("utf-8-sig", "utf-8", "gbk", "gb18030", "latin-1"):
        try:
            df = pd.read_csv(io.BytesIO(data), header=0, encoding=enc)
            return {"CSV": _clean_frame(df)}
        except UnicodeDecodeError as exc:
            last_err = exc
        except Exception as exc:  # 分隔符等问题
            last_err = exc
    raise IngestError(f"CSV 解析失败：{last_err}")


def _read_docx(data: bytes) -> Dict[str, pd.DataFrame]:
    try:
        from docx import Document
    except ImportError:  # pragma: no cover
        raise IngestError("缺少 python-docx，请先 pip install python-docx")

    doc = Document(io.BytesIO(data))
    sheets: Dict[str, pd.DataFrame] = {}

    for idx, table in enumerate(doc.tables):
        rows = []
        for row in table.rows:
            rows.append([cell.text.strip() for cell in row.cells])
        if not rows or len(rows) < 2:
            continue

        header = rows[0]
        # 表头全空或全是数字时，用通用列名
        if not any(h for h in header) or all(_to_number(h) is not None for h in header if h):
            header = [f"列{i + 1}" for i in range(len(rows[0]))]

        body = rows[1:]
        width = len(header)
        body = [r[:width] + [""] * (width - len(r)) for r in body]
        sheets[f"表格{idx + 1}"] = _clean_frame(pd.DataFrame(body, columns=header))

    if not sheets:
        raise IngestError("这个 Word 里没有可分析的表格。数据可视化需要表格结构（第一行是表头）。")
    return sheets


# ---------------------------------------------------------------- 入口


def _check(filename: str, data: bytes) -> str:
    if len(data) > MAX_SIZE:
        raise IngestError("文件超过 20MB，请先精简")
    ext = "." + filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext not in SUPPORTED:
        raise IngestError(f"暂不支持 {ext}，可用：xlsx / csv / docx")
    return ext


def load_frames(filename: str, data: bytes) -> Dict[str, pd.DataFrame]:
    """把文件解析成 {工作表名: DataFrame}。"""
    ext = _check(filename, data)
    if ext in (".xlsx", ".xlsm"):
        frames = _read_excel(data)
    elif ext == ".csv":
        frames = _read_csv(data)
    else:
        frames = _read_docx(data)
    if not frames:
        raise IngestError("没有读到任何数据表")
    return frames


def load(filename: str, data: bytes, frames: Optional[Dict[str, pd.DataFrame]] = None) -> Dict[str, Any]:
    ext = _check(filename, data)
    kind = "excel" if ext in (".xlsx", ".xlsm") else "csv" if ext == ".csv" else "word"

    if frames is None:
        frames = load_frames(filename, data)

    sheets = [_sheet_payload(name, df) for name, df in frames.items() if len(df) > 0]
    if not sheets:
        raise IngestError("表格是空的")

    return {
        "id": uuid.uuid4().hex,
        "filename": filename,
        "kind": kind,
        "sheets": sheets,
    }
