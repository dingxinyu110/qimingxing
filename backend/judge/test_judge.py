"""评测机测试：python3 -m pytest test_judge.py -q"""

import pytest
from fastapi.testclient import TestClient

import problems as pb
import runner
from app import app

client = TestClient(app)

REF = pb.PROBLEM_MAP["a-plus-b"]["reference"]


def test_reference_ac():
    res = runner.judge(REF, pb.PROBLEM_MAP["a-plus-b"]["tests"])
    assert res["verdict"] == "AC"
    assert len(res["cases"]) == 3


def test_wrong_answer():
    code = '#include <stdio.h>\nint main(void){printf("0\\n");return 0;}'
    res = runner.judge(code, pb.PROBLEM_MAP["a-plus-b"]["tests"])
    assert res["verdict"] == "WA"
    assert any(c["status"] == "WA" for c in res["cases"])


def test_compile_error():
    res = runner.judge("int main(){ syntax error }", pb.PROBLEM_MAP["a-plus-b"]["tests"])
    assert res["verdict"] == "CE"
    assert res["compile_log"]


def test_time_limit():
    code = "#include <stdio.h>\nint main(void){while(1){}return 0;}"
    res = runner.judge(code, pb.PROBLEM_MAP["a-plus-b"]["tests"])
    assert res["verdict"] in ("TLE", "RE")


def test_security_block():
    code = '#include <stdlib.h>\nint main(void){system("ls");return 0;}'
    res = runner.judge(code, pb.PROBLEM_MAP["a-plus-b"]["tests"])
    assert res["verdict"] == "CE"
    assert "不允许" in res["compile_log"]


def test_empty_code():
    assert runner.judge("", pb.PROBLEM_MAP["a-plus-b"]["tests"])["verdict"] == "CE"


def test_output_normalization():
    # 行尾空格和多余空行不算错
    code = '#include <stdio.h>\nint main(void){printf("3   \\n\\n");return 0;}'
    res = runner.judge(code, [{"in": "1 2\n", "out": "3"}])
    assert res["verdict"] == "AC"


def test_all_problems_selfcheck():
    for p in pb.PROBLEMS:
        res = runner.judge(p["reference"], p["tests"])
        assert res["verdict"] == "AC", f'{p["id"]} 的参考答案没通过：{res["verdict"]}'


def test_api_submit_ac():
    r = client.post("/api/judge/submit", json={"problem_id": "a-plus-b", "code": REF, "user": "测试"})
    assert r.status_code == 200
    body = r.json()
    assert body["verdict"] == "AC"
    assert body["passed"] == body["total"] == 3


def test_api_submit_unknown_problem():
    r = client.post("/api/judge/submit", json={"problem_id": "nope", "code": REF})
    assert r.status_code == 404


def test_api_selfcheck_endpoint():
    r = client.post("/api/judge/selfcheck", json={"use_cache": False})
    assert r.status_code == 200
    data = r.json()
    assert data["ok"] is True
    assert len(data["problems"]) == len(pb.PROBLEMS)


def test_api_stats_after_submit():
    client.post("/api/judge/submit", json={"problem_id": "gcd", "code": "int main(){return 1;}"})
    s = client.get("/api/judge/stats").json()
    assert s["total"] >= 1
    assert "verdicts" in s
