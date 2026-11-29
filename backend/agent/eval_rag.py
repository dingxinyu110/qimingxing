"""RAG 评测：只测检索层，不花钱、不调 API。

用法：python3 agent/eval_rag.py

每个问题标了"应该命中哪一块"（gold）。看两件事：
1. 命中率：gold 排第几
2. 没命中的那些，错在哪——是切块的问题，还是关键词对不上
"""

from rag import load_chunks, retrieve

# (学生的问题, 应该命中的块 id)
QUESTIONS = [
    ("C 程序从哪里开始执行", "c-intro"),
    ("两个整数相除会怎么样", "c-data"),
    ("scanf 为什么没读到值", "c-io"),
    ("for 循环什么时候停", "c-loop"),
    ("数组下标从几开始", "c-array"),
    ("函数能不能自己调用自己", "c-func"),
    ("指针里存的是什么", "c-ptr"),
    ("结构体怎么存到文件里", "c-struct"),
    ("if 和 switch 有什么区别", "c-if"),
    ("算法必须满足什么条件", "c-algo"),
    ("变量到底存在哪", "c-ptr"),
    ("程序跑不起来，报错了", "c-intro"),
]


def main() -> None:
    chunks = load_chunks()
    hit1 = hit3 = 0
    misses = []

    print(f"{'问题':<22}{'gold':<10}{'排名':<6}命中")
    print("-" * 56)
    for q, gold in QUESTIONS:
        ids = [c["id"] for c, _ in retrieve(q, k=3, chunks=chunks)]
        rank = ids.index(gold) + 1 if gold in ids else 0
        if rank == 1:
            hit1 += 1
        if rank <= 3:
            hit3 += 1
        else:
            misses.append((q, gold, ids))
        print(f"{q:<22}{gold:<10}{rank:<6}{'✓' if rank else '✗'}")

    n = len(QUESTIONS)
    print("-" * 56)
    print(f"命中@1：{hit1}/{n}　命中@3：{hit3}/{n}")

    if misses:
        print("\n没命中的（这些就是下一步要修的）：")
        for q, gold, ids in misses:
            print(f"  问：{q}\n    该命中 {gold}，实际 {ids}")


if __name__ == "__main__":
    main()
