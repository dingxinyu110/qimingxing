"""Agent 的一轮对话：拼上下文 → 模型要工具 → 执行 → 回填 → 直到它开口。

CLI（agent_v1.py）和 FastAPI（app.py）都调这里，保证"测的"和"上线的"是同一套逻辑。
"""

from guard import check_input, check_output, wrap_untrusted
from llm_client import Usage, chat_raw
from prompts import AGENT_SYSTEM
from tools import TOOLS, execute_tool

MAX_STEPS = 6


def build_system(facts: list[str] | None) -> str:
    system = AGENT_SYSTEM
    if facts:
        system += "\n\n【已知学生情况】\n" + "\n".join(f"- {f}" for f in facts)
    return system


def run_turn(
    text: str,
    history: list[dict] | None = None,
    facts: list[str] | None = None,
    max_steps: int = MAX_STEPS,
    verbose: bool = False,
):
    """返回 (回复, 步数, 用量, 用到的工具名列表)。"""
    text = check_input(text)  # 不合规直接抛 GuardError，不送进模型

    messages = (
        [{"role": "system", "content": build_system(facts)}]
        + list(history or [])
        + [{"role": "user", "content": text}]
    )
    usage = Usage()
    used: list[str] = []

    for step in range(1, max_steps + 1):
        msg, u = chat_raw(messages, tools=TOOLS, temperature=0.3, max_tokens=800)
        usage.add(u)
        msg = {**msg, "content": msg.get("content") or ""}
        messages.append(msg)

        calls = msg.get("tool_calls") or []
        if not calls:
            cited = "search_kb" in used
            return check_output(msg["content"], require_citation=cited), step, usage, used

        for tc in calls:
            name = tc["function"]["name"]
            result, args = execute_tool(name, tc["function"].get("arguments"))
            if name == "search_kb":
                result = wrap_untrusted(result, name)
            used.append(name)
            if verbose:
                print(f"  [{step}] {name}({args})")
                print(f"      ← {result[:80].replace(chr(10), ' ')}…")
            messages.append(
                {"role": "tool", "tool_call_id": tc["id"], "content": result[:2000]}
            )

    return "（达到最大步数，先停在这里）", max_steps, usage, used
