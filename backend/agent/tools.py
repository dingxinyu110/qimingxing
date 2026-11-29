"""工具层：schema + 实现 + 执行器。

模型只能"提议"调用，真正执行的是 execute_tool()。
所有权限、校验、限额都在这层加，不要在 prompt 里求它守规矩。
"""

import ast
import json
import operator

from rag import load_chunks, retrieve

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "search_kb",
            "description": "在 C 语言课程知识库中检索。当需要教材原文、判断学生说得对不对时使用。",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "检索词，用学生话里的关键词"}
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "calc",
            "description": "计算四则运算表达式，例如平均分、百分比。只支持数字和 + - * / **。",
            "parameters": {
                "type": "object",
                "properties": {
                    "expression": {"type": "string", "description": "如 (82+91+76)/3"}
                },
                "required": ["expression"],
            },
        },
    },
]

_CHUNKS = load_chunks()

# 只允许这几个运算符，函数调用、变量名一律拒绝
_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
}


def _eval(node):
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
        return _OPS[type(node.op)](_eval(node.left), _eval(node.right))
    if isinstance(node, ast.UnaryOp) and type(node.op) in _OPS:
        return _OPS[type(node.op)](_eval(node.operand))
    raise ValueError("只支持数字和 + - * / **")


def calc(expression: str) -> str:
    if len(expression) > 200:
        return "表达式太长"
    try:
        return str(_eval(ast.parse(expression, mode="eval").body))
    except Exception as e:
        return f"计算失败：{e}"


def search_kb(query: str) -> str:
    hits = retrieve(query, k=3, chunks=_CHUNKS)
    if not hits:
        return "知识库里没有找到相关内容。"
    return "\n\n".join(
        f"[{i + 1}]（{c['source']}｜{c['title']}）\n{c['text']}"
        for i, (c, _) in enumerate(hits)
    )


REGISTRY = {"search_kb": search_kb, "calc": calc}


def execute_tool(name: str, raw_args: str | None) -> tuple[str, dict]:
    """执行一个工具调用。任何异常都变成字符串返回给模型，让它自己纠正。"""
    try:
        args = json.loads(raw_args or "{}")
    except json.JSONDecodeError:
        args = {}

    fn = REGISTRY.get(name)
    if fn is None:
        return f"没有名为 {name} 的工具", args

    try:
        return fn(**args), args
    except TypeError as e:
        return f"参数错误：{e}", args
