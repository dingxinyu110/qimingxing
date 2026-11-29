"""小老师 v0：你讲，AI 扮演学生追问。

这是"孩子教 AI"的最小可运行版本，用来验证一件事：
模型能不能只靠一段 system prompt，就扮演好一个"需要被教会的学生"。
"""

import sys

from llm_client import Usage, chat

from prompts import V1_SYSTEM as SYSTEM  # 想退回 v0 就改成 V0_SYSTEM



def trim(history, keep: int = 12):
    """只保留最近 keep 条，防止每轮重复传全部历史（省钱）。"""
    if len(history) <= keep:
        return history
    tail = history[-keep:]
    if tail[0]["role"] == "assistant":
        tail = tail[1:]
    return history[:1] + tail


def main() -> None:
    history = [{"role": "system", "content": SYSTEM}]
    usage = Usage()

    print("小老师 v0｜你讲一段知识，AI 扮演学生追问")
    print("命令：/reset 重开   /cost 看花费   /exit 退出\n")

    while True:
        try:
            text = input("你讲：").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n下次见。")
            break

        if not text:
            continue
        if text in {"/exit", "exit", "quit"}:
            break
        if text == "/reset":
            history = [{"role": "system", "content": SYSTEM}]
            print("（已重开）\n")
            continue
        if text == "/cost":
            print(
                f"累计：输入 {usage.prompt_tokens} / 输出 {usage.completion_tokens} token，"
                f"约 ¥{usage.cost:.4f}\n"
            )
            continue

        history.append({"role": "user", "content": text})
        try:
            reply, u = chat(trim(history))
        except Exception as e:  # 网络、余额、限流都落在这里
            history.pop()  # 失败就把这轮撤回，别把历史弄脏
            print(f"[出错] {type(e).__name__}: {e}\n")
            continue

        usage.add(u)
        history.append({"role": "assistant", "content": reply})
        print(f"小豆：{reply}")
        print(f"      [本轮 in {u.prompt_tokens} / out {u.completion_tokens}]\n")

    print(f"本次共花约 ¥{usage.cost:.4f}")


if __name__ == "__main__":
    main()
