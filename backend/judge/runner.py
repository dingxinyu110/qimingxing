"""评测机：编译 + 运行 + 比对。

在服务器上跑学生代码有风险，这里做了三层限制：
1. 静态扫描：出现 system/fork/exec/socket 等直接拒绝；
2. 进程限制：CPU 时间、地址空间、文件大小、无核心转储；
3. 墙钟超时：超时直接 kill。

对比赛/课堂演示足够；真要上线请放进容器或沙箱里跑。
"""

from __future__ import annotations

import os
import re
import resource
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, List

# macOS 上首次启动可执行文件的耗时受系统负载影响较大；保留 3 秒 CPU
# 限制，同时给墙钟留出启动和调度余量，避免正确答案被误判为 TLE。
TIME_LIMIT = 4.0          # 秒（墙钟）
CPU_LIMIT = 3             # 秒（CPU）
MEM_LIMIT = 512 * 1024 * 1024
OUTPUT_LIMIT = 64 * 1024

DANGEROUS = re.compile(
    r"\b(system|popen|fork|vfork|exec[lv]p?e?|execl|socket|connect|listen|"
    r"kill|ptrace|setuid|chmod|remove|rename|unlink|fopen\s*\(\s*\"/)\b",
    re.IGNORECASE,
)


class JudgeError(RuntimeError):
    pass


def _limit():
    """子进程资源限制（在 fork 后、exec 前执行）。"""
    resource.setrlimit(resource.RLIMIT_CPU, (CPU_LIMIT, CPU_LIMIT))
    resource.setrlimit(resource.RLIMIT_FSIZE, (1 << 20, 1 << 20))
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    try:
        resource.setrlimit(resource.RLIMIT_AS, (MEM_LIMIT, MEM_LIMIT))
    except (ValueError, OSError):
        pass


def normalize(text: str) -> str:
    """按行去掉行尾空白，再去掉首尾空行。"""
    lines = [ln.rstrip() for ln in (text or "").replace("\r\n", "\n").split("\n")]
    while lines and not lines[-1]:
        lines.pop()
    while lines and not lines[0]:
        lines.pop(0)
    return "\n".join(lines)


def compile_c(code: str, workdir: Path) -> Dict[str, Any]:
    if DANGEROUS.search(code):
        return {"ok": False, "stage": "security",
                "message": "代码里出现了不允许的调用（system / fork / socket 等），已拒绝。"}

    src = workdir / "main.c"
    src.write_text(code, encoding="utf-8")
    exe = workdir / "prog"

    proc = subprocess.run(
        ["cc", "-O2", "-std=c11", "-w", "-o", str(exe), str(src)],
        capture_output=True, text=True, timeout=30,
    )
    if proc.returncode != 0:
        return {"ok": False, "stage": "compile",
                "message": (proc.stderr or proc.stdout or "编译失败")[:2000]}
    return {"ok": True, "exe": str(exe)}


def run_case(exe: str, stdin_data: str, workdir: Path) -> Dict[str, Any]:
    started = time.perf_counter()
    try:
        proc = subprocess.run(
            [exe],
            input=stdin_data,
            capture_output=True, text=True,
            timeout=TIME_LIMIT,
            cwd=str(workdir),
            preexec_fn=_limit,
        )
    except subprocess.TimeoutExpired:
        return {"status": "TLE", "ms": int(TIME_LIMIT * 1000), "out": "", "err": "运行超时"}
    except OSError as exc:
        return {"status": "RE", "ms": 0, "out": "", "err": f"无法启动：{exc}"}

    ms = int((time.perf_counter() - started) * 1000)

    if proc.returncode != 0:
        err = (proc.stderr or "").strip()[:500]
        status = "RE"
        if "Segmentation fault" in err or proc.returncode < 0:
            status = "RE"
        return {"status": status, "ms": ms, "out": (proc.stdout or "")[:OUTPUT_LIMIT], "err": err}

    out = (proc.stdout or "")[:OUTPUT_LIMIT]
    return {"status": "OK", "ms": ms, "out": out, "err": (proc.stderr or "")[:500]}


def judge(code: str, tests: List[Dict[str, str]]) -> Dict[str, Any]:
    """返回 {verdict, cases[], compile_log, total_ms}"""
    if not code.strip():
        return {"verdict": "CE", "cases": [], "compile_log": "代码为空", "total_ms": 0}

    with tempfile.TemporaryDirectory(prefix="judge_") as td:
        workdir = Path(td)
        built = compile_c(code, workdir)
        if not built["ok"]:
            return {"verdict": "CE", "cases": [], "compile_log": built["message"], "total_ms": 0}

        cases: List[Dict[str, Any]] = []
        total_ms = 0
        verdict = "AC"

        # macOS 的动态链接器第一次启动新可执行文件时可能明显偏慢，
        # 导致本应瞬间完成的首个测试点被墙钟误判为 TLE。先用 EOF
        # 做一次极短预热；预热超时不影响后续正式测试。
        try:
            subprocess.run(
                [built["exe"]], input="", capture_output=True, text=True,
                timeout=0.2, cwd=str(workdir), preexec_fn=_limit,
            )
        except (subprocess.TimeoutExpired, OSError):
            pass

        for idx, t in enumerate(tests, start=1):
            res = run_case(built["exe"], t["in"], workdir)
            total_ms += res["ms"]
            expected = normalize(t["out"])
            actual = normalize(res["out"])

            if res["status"] == "TLE":
                status = "TLE"
            elif res["status"] == "RE":
                status = "RE"
            elif actual == expected:
                status = "AC"
            else:
                status = "WA"

            cases.append({
                "no": idx,
                "name": t.get("name", f"测试点 {idx}"),
                "status": status,
                "ms": res["ms"],
                "expected": expected[:500],
                "actual": actual[:500],
                "stderr": res.get("err", "")[:300],
                "input": t["in"][:200],
            })

            if status != "AC" and verdict == "AC":
                verdict = status

        return {"verdict": verdict, "cases": cases, "compile_log": "", "total_ms": total_ms}
