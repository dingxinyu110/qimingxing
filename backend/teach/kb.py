"""校园专属知识库：示例课程 + 知识点 + 真题 + 漏洞连锁关系。

真实项目里这块来自「历年真题导入」，这里先用结构化示例数据把链路跑通，
导入接口在 app.py 的 /api/teach/kb/import。
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

TOPICS: List[Dict[str, Any]] = [
    {
        "id": "math-limit",
        "audience": "college",
        "course": "高等数学",
        "title": "极限的四则运算",
        "grade": "大一",
        "summary": "只有当参与运算的两个极限都存在时，才能拆开加减乘；商的法则还要求分母极限不为 0。",
        "keypoints": [
            {"id": "k1", "text": "拆开的前提是两个极限分别存在", "kw": ["存在", "都有极限", "前提", "都存在"]},
            {"id": "k2", "text": "商的极限要求分母极限不为 0", "kw": ["分母", "不为0", "不等于0", "非零"]},
            {"id": "k3", "text": "0/0 型要先化简、约分或有理化再求极限", "kw": ["约分", "有理化", "化简", "0比0", "未定式"]},
        ],
        "traps": [
            {"pattern": r"直接代入|直接代|代进去", "desc": "分母趋近于 0 时直接代入会得到 0/0，这是未定式，不能直接算。"},
            {"pattern": r"先拆开再算|拆成两个极限.*再判断", "desc": "拆开之前必须先确认两个极限都存在，否则拆开是无依据的。"},
        ],
        "rebuttal": {
            "claim": "只要分子分母都有极限，商的极限就能直接等于极限的商。",
            "challenge": "我记得课本上写的是「商的极限等于极限的商」，那我直接把 lim(x→0) sinx/x 算成 0/0 不行吗？",
            "hint": "教材原话有前提：分母的极限不为 0。",
        },
        "transfer": {
            "retell": {"prompt": "不用公式，用自己的话讲讲：为什么有些极限不能直接代进去算？",
                       "kw": ["分母", "0", "未定式", "化简", "不存在"]},
            "judge": {"prompt": "判断：只要分子、分母的极限都存在，lim f/g 就一定等于 lim f / lim g。",
                      "answer": False, "why": "还要分母极限不为 0。"},
            "solve": {"stem": "lim(x→2) (x²-4)/(x-2) = ?",
                      "options": ["0", "2", "4", "不存在"], "answer": "C",
                      "why": "0/0 型，先约分得 x+2，代入得 4。"},
        },
        "links": {
            "CONCEPT_CONFUSION": ["math-derivative"],
            "STEP_MISSING": ["math-continuity"],
        },
    },
    {
        "id": "math-derivative",
        "audience": "college",
        "course": "高等数学",
        "title": "导数的定义与可导性",
        "grade": "大一",
        "summary": "导数是一个差商的极限；左右导数都存在且相等才可导，可导必连续，连续不一定可导。",
        "keypoints": [
            {"id": "k1", "text": "导数是差商的极限", "kw": ["极限", "差商", "增量", "比值"]},
            {"id": "k2", "text": "可导要求左右导数存在且相等", "kw": ["左导数", "右导数", "相等", "左右"]},
            {"id": "k3", "text": "可导必连续，连续不一定可导", "kw": ["连续", "不一定", "可导必连续"]},
        ],
        "traps": [
            {"pattern": r"连续.*就.*可导|连续必可导", "desc": "连续不一定可导，例如 y=|x| 在 0 点。"},
        ],
        "rebuttal": {
            "claim": "可导一定连续，连续不一定可导。",
            "challenge": "既然函数在这一点连续，那它在那里总该有个切线吧？没有切线怎么会有导数？",
            "hint": "|x| 在 0 点连续，但左右导数不等，所以不可导。",
        },
        "transfer": {
            "retell": {"prompt": "用自己的话说说：为什么「连续」不能保证「可导」？",
                       "kw": ["尖点", "左右导数", "相等", "切线", "|x|"]},
            "judge": {"prompt": "判断：函数在某点连续，则在该点一定可导。",
                      "answer": False, "why": "反例 y=|x| 在 x=0。"},
            "solve": {"stem": "f(x)=|x| 在 x=0 处：",
                      "options": ["可导且导数为0", "连续但不可导", "不连续", "可导但导数不存在"],
                      "answer": "B", "why": "左右导数分别为 -1 和 1，不相等。"},
        },
        "links": {"CONCEPT_CONFUSION": ["math-continuity"]},
    },
    {
        "id": "math-continuity",
        "audience": "college",
        "course": "高等数学",
        "title": "函数连续性的三个条件",
        "grade": "大一",
        "summary": "连续 = 该点有定义 + 极限存在 + 极限等于函数值，三者缺一不可。",
        "keypoints": [
            {"id": "k1", "text": "函数在该点有定义", "kw": ["有定义", "定义"]},
            {"id": "k2", "text": "该点极限存在", "kw": ["极限存在", "左右极限", "相等"]},
            {"id": "k3", "text": "极限值等于函数值", "kw": ["等于函数值", "相等", "f(x0)"]},
        ],
        "traps": [
            {"pattern": r"有定义.*就.*连续", "desc": "有定义只是第一条，还要极限存在且等于函数值。"},
        ],
        "rebuttal": {
            "claim": "连续要同时满足三个条件。",
            "challenge": "这个函数在这一点明明有定义，图像也画得出来，为什么你说它不连续？",
            "hint": "有定义 ≠ 极限存在；还要看左右极限是否相等、是否等于函数值。",
        },
        "transfer": {
            "retell": {"prompt": "用自己的话说：判断一个点连不连续，要检查哪几件事？", "kw": ["定义", "极限", "等于"]},
            "judge": {"prompt": "判断：函数在某点有定义，就一定在该点连续。", "answer": False, "why": "还需要极限存在且等于函数值。"},
            "solve": {"stem": "f(x)=1/x 在 x=0 处：", "options": ["连续", "无定义因而不连续", "可导", "极限为0"],
                      "answer": "B", "why": "0 不在定义域内，谈不上连续。"},
        },
        "links": {"CONCEPT_CONFUSION": ["math-limit"]},
    },
    {
        "id": "econ-elasticity",
        "audience": "college",
        "course": "微观经济学",
        "title": "需求价格弹性",
        "grade": "大二",
        "summary": "需求价格弹性 = 需求量变动百分比 / 价格变动百分比，取绝对值判断富有弹性还是缺乏弹性。",
        "keypoints": [
            {"id": "k1", "text": "弹性是百分比之比，不是绝对量之比", "kw": ["百分比", "变动率", "比例", "不是绝对"]},
            {"id": "k2", "text": "需求曲线向下倾斜，弹性通常取绝对值", "kw": ["绝对值", "负", "向下"]},
            {"id": "k3", "text": "富有弹性降价增收，缺乏弹性涨价增收", "kw": ["富有弹性", "缺乏弹性", "收入", "降价", "涨价"]},
        ],
        "traps": [
            {"pattern": r"弹性等于斜率|斜率就是弹性", "desc": "弹性是相对变化之比，斜率的倒数关系只在同一条直线上的不同点比较时才成立。"},
        ],
        "rebuttal": {
            "claim": "富有弹性的商品降价能增加总收益。",
            "challenge": "降价不是少赚钱吗？卖得便宜了，总收入怎么会变多？",
            "hint": "销量增加的幅度超过了价格下降的幅度。",
        },
        "transfer": {
            "retell": {"prompt": "用自己的话讲：为什么「薄利多销」只对某些商品有效？", "kw": ["富有弹性", "销量", "收入", "降价"]},
            "judge": {"prompt": "判断：需求价格弹性越大的商品，降价后总收益越可能增加。", "answer": True, "why": "富有弹性时销量增幅大于降价幅度。"},
            "solve": {"stem": "某商品需求富有弹性，若降价 10%，则总收益：",
                      "options": ["增加", "减少", "不变", "无法判断"], "answer": "A", "why": "销量增幅超过 10%。"},
        },
        "links": {"CONCEPT_CONFUSION": ["econ-supply"]},
    },
    {
        "id": "econ-supply",
        "audience": "college",
        "course": "微观经济学",
        "title": "供给弹性与市场均衡",
        "grade": "大二",
        "summary": "供给弹性衡量供给量对价格的反应程度；均衡价格由供求共同决定。",
        "keypoints": [
            {"id": "k1", "text": "供给弹性 = 供给量变动百分比 / 价格变动百分比", "kw": ["百分比", "供给量", "价格"]},
            {"id": "k2", "text": "均衡时供给量等于需求量", "kw": ["相等", "均衡", "供求"]},
            {"id": "k3", "text": "供给增加会使均衡价格下降、均衡数量上升", "kw": ["价格下降", "数量上升", "供给增加"]},
        ],
        "traps": [{"pattern": r"供给增加.*价格上升", "desc": "供给增加会压低价格，不是抬高。"}],
        "rebuttal": {
            "claim": "供给增加会让均衡价格下降。",
            "challenge": "东西变多了不是应该更值钱吗？物以稀为贵，多了怎么反而便宜？",
            "hint": "供给曲线右移，在需求不变时均衡价格下降。",
        },
        "transfer": {
            "retell": {"prompt": "用自己的话说：供给变多以后，价格和成交量会怎么变？", "kw": ["价格下降", "数量增加", "供给"]},
            "judge": {"prompt": "判断：其他条件不变，供给增加会导致均衡价格上升。", "answer": False, "why": "会下降。"},
            "solve": {"stem": "需求不变，供给曲线右移，则：",
                      "options": ["价格上升数量增加", "价格下降数量增加", "价格上升数量减少", "价格下降数量减少"],
                      "answer": "B", "why": "供给右移，均衡价格下降、数量上升。"},
        },
        "links": {"CONCEPT_CONFUSION": ["econ-elasticity"]},
    },

]

TOPICS = [topic for topic in TOPICS if topic["course"] not in {"微观经济学", "高等数学"}]
_MATH_DATA = Path(__file__).parent / "data" / "math_chapters.json"
TOPICS.extend(json.loads(_MATH_DATA.read_text(encoding="utf-8")))
TOPIC_MAP = {t["id"]: t for t in TOPICS}

# 由前端课程包导出的 C 语言课程（teach-web/c-course.js → data/c_course.json）
_C_DATA = Path(__file__).parent / "data" / "c_course.json"
if _C_DATA.exists():
    try:
        for _t in json.loads(_C_DATA.read_text(encoding="utf-8")):
            if _t["id"] not in TOPIC_MAP:
                TOPICS.append(_t)
                TOPIC_MAP[_t["id"]] = _t
    except Exception as _exc:  # 数据坏了也不能影响主流程
        print("加载 C 课程失败:", _exc)

# 内置知识点的学习卡（由 engine.js 导出）
_L_DATA = Path(__file__).parent / "data" / "lessons.json"
if _L_DATA.exists():
    try:
        for _row in json.loads(_L_DATA.read_text(encoding="utf-8")):
            if _row["id"] in TOPIC_MAP and _row.get("lesson") and not _row["id"].startswith("math-"):
                TOPIC_MAP[_row["id"]]["lesson"] = _row["lesson"]
    except Exception as _exc:
        print("加载学习卡失败:", _exc)

# 历年真题（示例）：导入真实题库时替换这张表
EXAMS = [
    {"id": "q1", "topic_id": "math-limit", "year": 2023, "type": "选择",
     "stem": "lim(x→0) sin3x/x = ?", "options": ["0", "1", "3", "不存在"], "answer": "C"},
    {"id": "q2", "topic_id": "math-limit", "year": 2022, "type": "填空",
     "stem": "若 lim f(x)=2, lim g(x)=0，则 lim f(x)/g(x)：", "options": [], "answer": "不存在（无穷大）"},
    {"id": "q3", "topic_id": "math-derivative", "year": 2023, "type": "选择",
     "stem": "f(x)=|x| 在 x=0 处", "options": ["可导", "连续不可导", "不连续", "无定义"], "answer": "B"},
    {"id": "q4", "topic_id": "econ-elasticity", "year": 2023, "type": "选择",
     "stem": "需求富有弹性时，降价会使总收益", "options": ["增加", "减少", "不变", "不确定"], "answer": "A"},
    {"id": "q5", "topic_id": "econ-supply", "year": 2022, "type": "选择",
     "stem": "供给曲线右移，均衡价格与数量", "options": ["价升量增", "价降量增", "价升量减", "价降量减"], "answer": "B"},
]

# 演示用的学生与班级
STUDENTS = [
    {"id": "s1", "name": "林一", "audience": "college", "class_name": "人工智能 2502"},
    {"id": "s2", "name": "周然", "audience": "college", "class_name": "人工智能 2502"},
    {"id": "s3", "name": "陈默", "audience": "college", "class_name": "人工智能 2502"},
]


def topics_for(audience: Optional[str] = None) -> List[Dict[str, Any]]:
    items = [t for t in TOPICS if not audience or t["audience"] == audience]
    return [
        {
            "id": t["id"], "course": t["course"], "title": t["title"],
            "grade": t["grade"], "summary": t["summary"],
            "keypoint_count": len(t["keypoints"]),
        }
        for t in items
    ]


def questions_for(topic_id: str, limit: int = 3) -> List[Dict[str, Any]]:
    qs = [q for q in EXAMS if q["topic_id"] == topic_id]
    return qs[:limit]


def linked_topics(topic_id: str, tag: str) -> List[Dict[str, Any]]:
    topic = TOPIC_MAP.get(topic_id, {})
    ids = (topic.get("links") or {}).get(tag) or []
    out = []
    for tid in ids:
        t = TOPIC_MAP.get(tid)
        if not t:
            continue
        out.append({
            "topic_id": t["id"], "title": t["title"], "course": t["course"],
            "summary": t["summary"], "reason": f"你的错误类型是「{_tag_label(tag)}」，这类问题常和这个知识点连在一起",
        })
    return out


def _tag_label(tag: str) -> str:
    return {
        "CONCEPT_CONFUSION": "概念混淆",
        "STEP_MISSING": "步骤遗漏",
        "VAGUE_EXPRESSION": "表述不清",
        "EXAMPLE_MISMATCH": "举例不当",
        "MEMORIZED_ONLY": "只会背不会用",
    }.get(tag, tag)


def split_clauses(text: str) -> List[str]:
    parts = re.split(r"[。；;！!？?\n]+|(?<=[，,])", text)
    return [p.strip(" ，,") for p in parts if p and p.strip(" ，,")]
