"""Agent v1 的命令行版。和网页版共用 pipeline.run_turn，逻辑只有一份。

用法：
    python3 agent/agent_v1.py
"""

from llm_client import Usage
from pipeline import run_turn


def main() -> None:
    print("Agent v1｜会查教材、会算数的小老师（命令行版）")
    print("命令：/exit 退出\n")
    total = Usage()

    while True:
        try:
            text = input("你讲：").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if text in {"/exit", "exit", "quit"}:
            break
        if not text:
            continue

        try:
            reply, steps, u, used = run_turn(text, verbose=True)
        except Exception as e:
            print(f"[出错] {type(e).__name__}: {e}\n")
            continue

        total.add(u)
        print(f"小老师：{reply}")
        print(
            f"        （{steps} 步｜{('、'.join(used) or '无工具')}｜"
            f"本轮 in {u.prompt_tokens} / out {u.completion_tokens}）\n"
        )

    print(f"合计约 ¥{total.cost:.4f}")


if __name__ == "__main__":
    main()
