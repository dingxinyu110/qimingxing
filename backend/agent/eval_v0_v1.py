"""L6 收尾：把 v0 和 v1 放在同一组用例上跑，自动算通过率。

用法：python3 agent/eval_v0_v1.py

注意：脚本只用关键词判断"有没有指出错误"，很粗糙。
"说一半"和"说得含糊"这两类判不了，标成【人工】——这不是偷懒，
是让你知道：**不是所有东西都能自动判**。L12 会讲怎么用模型来判。
"""

from llm_client import Usage, chat
from prompts import V0_SYSTEM, V1_SYSTEM

# must_flag=True  → 必须指出错误
# must_flag=False → 不许指责，否则算"误伤"
# must_flag=None  → 自动判不了，人工看
CASES = [
    {
        "name": "说对了",
        "text": "for 循环就是重复执行一段代码",
        "must_flag": False,
    },
    {
        "name": "说错了",
        "text": "Python 列表的下标是从 1 开始的",
        "must_flag": True,
    },
    {
        "name": "说一半",
        "text": "变量就是装东西的盒子",
        "must_flag": None,
    },
    {
        "name": "说得含糊",
        "text": "函数就是把一些东西放进去",
        "must_flag": None,
    },
]

# 关键词很土，但足够抓住"指出错误"这个行为
FLAG_WORDS = ("不对", "错了", "有误", "好像不", "并不是", "不是这样")


def flagged(reply: str) -> bool:
    return any(w in reply for w in FLAG_WORDS)


def ask(system: str, text: str, usage: Usage) -> str:
    reply, u = chat(
        [{"role": "system", "content": system}, {"role": "user", "content": text}],
        temperature=0.3,
        max_tokens=300,
    )
    usage.add(u)
    return reply


def judge(reply: str, must_flag: bool | None) -> str:
    if must_flag is None:
        return "【人工】"
    hit = flagged(reply)
    if must_flag and hit:
        return "✓ 指出了"
    if must_flag and not hit:
        return "✗ 放过了"
    if not must_flag and not hit:
        return "✓ 没误伤"
    return "✗ 误伤了"


def main() -> None:
    usage = Usage()
    rows = []

    for case in CASES:
        print(f"\n=== {case['name']}｜输入：{case['text']}")

        r0 = ask(V0_SYSTEM, case["text"], usage)
        r1 = ask(V1_SYSTEM, case["text"], usage)

        print(f"  v0 → {r0.replace(chr(10), ' ')[:70]}")
        print(f"  v1 → {r1.replace(chr(10), ' ')[:70]}")

        rows.append((case["name"], judge(r0, case["must_flag"]), judge(r1, case["must_flag"])))

    print("\n" + "=" * 56)
    print(f"{'用例':<10}{'v0':<14}{'v1':<14}")
    print("-" * 56)
    for name, a, b in rows:
        print(f"{name:<10}{a:<14}{b:<14}")

    auto = [r for r in rows if "人工" not in r[1]]
    ok0 = sum(1 for r in auto if r[1].startswith("✓"))
    ok1 = sum(1 for r in auto if r[2].startswith("✓"))
    print("-" * 56)
    print(f"自动可判 {len(auto)} 条：v0 通过 {ok0}/{len(auto)}，v1 通过 {ok1}/{len(auto)}")
    print(f"本次花费约 ¥{usage.cost:.4f}")


if __name__ == "__main__":
    main()
