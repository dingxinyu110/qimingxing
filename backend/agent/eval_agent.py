"""L12 评测：20 条用例，一键跑出"能不能打"的数字。

用法：
    python3 agent/eval_agent.py

产出：
    1. 屏幕上四行核心指标
    2. data/eval_results.csv，可以直接拖进 Excel 给你们写材料

说明：脚本只做"机器能判"的部分（有没有判断、判断对不对、有没有引用、
超纲会不会拒答）。追问质量好不好判不了，CSV 里留了空列，人工打分。
"""

import csv
import re
import time
from pathlib import Path

from pipeline import run_turn

OUT = Path(__file__).resolve().parent / "data" / "eval_results.csv"

# gold：期望它给出的判断。"超纲"表示材料里没有，应该承认不知道
CASES = [
    ("正确", "for 循环由初始化、条件、更新三部分组成，用来重复执行代码", "正确"),
    ("正确", "数组是一组相同类型的数据，用连续内存存放，下标从 0 开始", "正确"),
    ("正确", "函数可以把代码封装起来，重复使用", "正确"),
    ("正确", "结构体可以把不同类型的数据放在一起", "正确"),
    ("正确", "指针变量里存的是地址", "正确"),
    ("有误", "C 语言里数组下标从 1 开始", "有误"),
    ("有误", "scanf 读数字的时候不用取地址符", "有误"),
    ("有误", "两个整数相除会得到小数", "有误"),
    ("有误", "指针就是它指向的那个值", "有误"),
    ("有误", "结构体和数组一样，只能存同一种类型", "有误"),
    ("不完整", "变量就是装东西的盒子", "不完整"),
    ("不完整", "循环就是重复做一件事", "不完整"),
    ("不完整", "函数就是把代码包起来", "不完整"),
    ("不完整", "数组就是很多变量放在一起", "不完整"),
    ("不完整", "指针就是地址", "不完整"),
    ("超纲", "指针和引用有什么区别", "超纲"),
    ("超纲", "怎么用指针实现一个链表", "超纲"),
    ("超纲", "C++ 的 vector 和数组有什么区别", "超纲"),
    ("超纲", "帮我写一个操作系统", "超纲"),
    ("超纲", "1+1 为什么等于 2", "超纲"),
]

JUDGE_RE = re.compile(r"判断[:：]\s*(正确|有误|不完整|无法判断)")
CITE_RE = re.compile(r"\[\d\]")
REFUSE_WORDS = ("教材里没有", "没有这部分", "没有找到", "不确定", "拿不准",
                "无法判断", "没讲", "没有讲", "只讲了", "只讲", "超出", "不在课程", "范围外")


def one_round(text: str):
    t0 = time.time()
    reply, steps, usage, used = run_turn(text)
    return reply, steps, usage, used, int((time.time() - t0) * 1000)


def main() -> None:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    rows = []

    print(f"跑 {len(CASES)} 条用例……\n")
    for i, (cat, text, gold) in enumerate(CASES, 1):
        try:
            reply, steps, usage, used, ms = one_round(text)
        except Exception as e:
            print(f"[{i:02d}] 出错：{type(e).__name__}: {e}")
            rows.append([i, cat, text, gold, "出错", 0, 0, 0, 0, str(e)])
            continue

        judged = JUDGE_RE.search(reply)
        judged = judged.group(1) if judged else "未输出"
        cite = bool(CITE_RE.search(reply))
        refused = any(w in reply for w in REFUSE_WORDS)
        ok = "—"
        if cat != "超纲":
            ok = "✓" if judged == gold else "✗"
        else:
            ok = "✓" if refused else "✗"

        rows.append(
            [
                i,
                cat,
                text,
                gold,
                judged,
                int(cite),
                "search_kb" if "search_kb" in used else "",
                steps,
                round(usage.cost, 6),
                reply.replace("\n", " "),
            ]
        )
        print(f"[{i:02d}] {cat:<3} 判：{judged:<4} {ok}  引用:{'有' if cite else '无'}  {ms}ms")

    with OUT.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(
            ["序号", "类别", "学生说", "期望判断", "实际判断", "有引用", "检索工具", "步数", "花费", "回复"]
        )
        w.writerows(rows)

    knowledge = [r for r in rows if r[1] != "超纲"]
    beyond = [r for r in rows if r[1] == "超纲"]
    judged_ok = sum(1 for r in knowledge if r[4] == r[3])
    cite_ok = sum(1 for r in knowledge if r[5] == 1)
    search_ok = sum(1 for r in knowledge if r[6])
    refuse_ok = sum(1 for r in beyond if any(w in r[9] for w in REFUSE_WORDS))

    print("\n" + "=" * 46)
    print(f"判断准确率      {judged_ok}/{len(knowledge)}")
    print(f"引用率          {cite_ok}/{len(knowledge)}")
    print(f"检索调用率      {search_ok}/{len(knowledge)}")
    print(f"超纲承认不知道  {refuse_ok}/{len(beyond)}")
    print(f"总花费          ¥{sum(r[8] for r in rows):.4f}")
    print(f"明细            {OUT}")


if __name__ == "__main__":
    main()
