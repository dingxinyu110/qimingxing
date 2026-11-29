"""版本对比：学生讲了两版，看看他到底改了什么。"""

from __future__ import annotations

import difflib
from typing import Any, Dict, List


def diff_versions(old: str, new: str) -> Dict[str, Any]:
    old = old or ""
    new = new or ""

    matcher = difflib.SequenceMatcher(None, old, new, autojunk=False)
    segments: List[Dict[str, str]] = []
    added = removed = 0

    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        old_part, new_part = old[i1:i2], new[j1:j2]
        segments.append({"op": tag, "old": old_part, "new": new_part})
        if tag in ("insert", "replace"):
            added += len(new_part)
        if tag in ("delete", "replace"):
            removed += len(old_part)

    similarity = matcher.ratio()

    if added and removed:
        summary = f"改了 {removed} 个字，补了 {added} 个字"
    elif added:
        summary = f"补充了 {added} 个字"
    elif removed:
        summary = f"删掉了 {removed} 个字"
    else:
        summary = "这一版和上一版几乎一样，说明还没想清楚要改什么"

    return {
        "segments": segments,
        "added": added,
        "removed": removed,
        "similarity": round(similarity, 3),
        "summary": summary,
    }
