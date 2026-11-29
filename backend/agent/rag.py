"""最小 RAG：BM25 检索 + 带引用的回答。

为什么先用 BM25（关键词），不直接上向量？
1. 零成本、零外部依赖，现在就能跑通全链路
2. 可解释：能看见每个词贡献了多少分
3. 它是"混合检索"里的关键词那一路，本来就必须有

用法：
    python3 agent/rag.py "Python 列表下标从 1 开始"
"""

import json
import math
import os
import re
import sys
from collections import Counter
from pathlib import Path

from llm_client import chat

DATA = Path(__file__).resolve().parent / "data" / "corpus.json"
TOP_K = int(os.getenv("RAG_TOP_K", "3"))

SYSTEM = """你是 C 语言小老师，正在听学生复述知识点。

规则：
1. 只能依据【资料】回答。资料里没有的，直接说"教材里没有这部分"，不许编。
2. 每条结论后面用 [编号] 标注来源，如 [2]。
3. 先判断学生说得对不对（对/有误/不完整），再追问一个问题。
4. 全文不超过 80 字，用初中生能懂的话。"""


def tokenize(text: str) -> list[str]:
    """中文按 单字 + 双字 切，英文/代码按整词切。

    不装 jieba 也能用：中文双字足够表达"指针""数组"这类术语，
    单字兜底，防止问法和原文用词差一个字就完全匹配不上。
    """
    text = text.lower()
    toks = re.findall(r"[a-z0-9_]+", text)
    for run in re.findall(r"[\u4e00-\u9fff]+", text):
        toks.extend(run)  # 单字
        toks.extend(run[i : i + 2] for i in range(len(run) - 1))  # 双字
    return toks


class BM25:
    """经典关键词打分：词越稀有越值钱，文档里出现次数越多分越高，长文档打折。"""

    def __init__(self, docs: list[str], k1: float = 1.5, b: float = 0.75):
        self.tokens = [tokenize(d) for d in docs]
        self.n = len(docs)
        self.avgdl = sum(len(t) for t in self.tokens) / max(self.n, 1)
        self.tf = [Counter(t) for t in self.tokens]

        df = Counter()
        for t in self.tokens:
            df.update(set(t))
        self.idf = {
            w: math.log(1 + (self.n - f + 0.5) / (f + 0.5)) for w, f in df.items()
        }
        self.k1, self.b = k1, b

    def _score(self, q_tokens: list[str], i: int) -> float:
        score = 0.0
        dl = len(self.tokens[i])
        for w in q_tokens:
            f = self.tf[i].get(w, 0)
            if not f:
                continue
            idf = self.idf.get(w, 0.0)
            score += idf * f * (self.k1 + 1) / (
                f + self.k1 * (1 - self.b + self.b * dl / self.avgdl)
            )
        return score

    def search(self, query: str, k: int = 3) -> list[tuple[int, float]]:
        q = tokenize(query)
        scored = [(i, self._score(q, i)) for i in range(self.n)]
        scored.sort(key=lambda x: x[1], reverse=True)
        return scored[:k]


def load_chunks() -> list[dict]:
    return json.loads(DATA.read_text(encoding="utf-8"))


def retrieve(query: str, k: int = TOP_K, chunks: list[dict] | None = None):
    chunks = chunks if chunks is not None else load_chunks()
    bm = BM25([c["text"] for c in chunks])
    hits = bm.search(query, k)
    return [(chunks[i], s) for i, s in hits if s > 0]


def build_user_prompt(question: str, hits) -> str:
    if not hits:
        return f"【资料】\n（没有检索到相关内容）\n\n【学生说】\n{question}"
    ctx = "\n\n".join(
        f"[{i + 1}]（{c['source']}｜{c['title']}）\n{c['text']}" for i, (c, _) in enumerate(hits)
    )
    return f"【资料】\n{ctx}\n\n【学生说】\n{question}"


def answer(question: str) -> tuple[str, list[str], float]:
    hits = retrieve(question)
    user = build_user_prompt(question, hits)
    reply, u = chat(
        [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}],
        temperature=0.2,
        max_tokens=400,
    )
    cost = u.prompt_tokens / 1e6 * 2 + u.completion_tokens / 1e6 * 8
    return reply, [c["id"] for c, _ in hits], cost


def main() -> None:
    q = " ".join(sys.argv[1:]).strip()
    if not q:
        print('用法：python3 agent/rag.py "学生说的一句话"')
        return

    hits = retrieve(q)
    print("检索到：")
    for c, s in hits:
        print(f"  {s:6.2f}  {c['id']:<10} {c['title']}")
    print()

    reply, ids, cost = answer(q)
    print("小老师：", reply)
    print(f"\n引用：{ids}｜本次约 ¥{cost:.4f}")


if __name__ == "__main__":
    main()
