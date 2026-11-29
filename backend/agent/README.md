# 小老师 Agent

挂在 `gateway.py` 的 `/agent` 下，网页地址：`http://127.0.0.1:8080/agent/`

## 文件清单

| 文件 | 作用 |
|---|---|
| `app.py` | HTTP 接口：chat / history / reset / health |
| `pipeline.py` | 一轮对话的完整流程（CLI 和网页共用这一份） |
| `tools.py` | 工具 schema + 实现 + 执行器（判题工具加在这里） |
| `memory.py` | SQLite：历史对话 + 学生画像 |
| `prompts.py` | 所有提示词，v0 / v1 / agent 三版 |
| `llm_client.py` | 模型调用（只用标准库，换厂商改环境变量） |
| `rag.py` | 切块后的 BM25 检索 |
| `agent_v1.py` | 命令行版 |
| `tutor_v0.py` | 最早的"你讲它追问"版本 |
| `eval_v0_v1.py` | v0 vs v1 提示词对比 |
| `eval_rag.py` | 检索命中率（不花钱） |
| `eval_agent.py` | 20 条用例的完整评测，输出 CSV |
| `static/index.html` | 聊天页 |
| `diagnosis.py` | 结构化三分类、错因证据与六种追问策略 |
| `scoring.py` | 题目专属评分依据与四维评分，综合诊断结果追问 |
| `data/corpus.json` | 知识库（从 c-course.js 抽的 10 章） |
| `data/agent.db` | 运行时自动生成：对话和画像 |

## 跑

```bash
cd backend
export DEEPSEEK_API_KEY=sk-xxxx
./run.sh
```

Windows PowerShell：在 `backend` 目录执行 `pip install -r requirements.txt`，设置
`$env:DEEPSEEK_API_KEY='你的密钥'`，再运行 `python gateway.py`。打开
`http://127.0.0.1:8080/teach.html`；首页的「回答诊断」也会进入课程教学台。

「回答诊断」在原有 AI 教学台中，需要题目、知识点、教师确认过的标准答案和学生本次回答。
错误或不完整时返回一个主要错因、可选次要错因及各自证据，并按主要错因
选择追问。学生根据追问重新完整回答原题后再次提交，页面保留本题各次诊断。
当前记录只保存在页面中，刷新后清空；模型调用需要有效 API Key。

「讲解质量评价」页面在 `/quality.html`：为每道题保存题目、知识点、标准答案、
准确性依据、关键知识要点，以及可选的举例和因果要求。保存评分依据不需要模型密钥；
评价时会分别调用错因诊断和四维评分。结果展示 8 分制总分、四维证据、追问及同知识点历史。
未要求举例或因果解释的题目对应维度记 2 分，并明确标注“不因此扣分”。
评分依据和历史保存在 `data/agent.db` 的 `rubrics`、`scores` 表中。

接口：`POST /agent/api/diagnose`，请求体为
`{question, knowledge, standard_answer, student_answer, user_id?}`；返回
`{status, reason, primary, secondary, strategy, followup}`。

评分接口：`POST /agent/api/rubrics` 保存题目依据，`GET /agent/api/rubrics?user_id=...`
列出题目，`POST /agent/api/assess` 传 `{user_id, rubric_id, student_answer}`，
`GET /agent/api/history/knowledge?user_id=...&knowledge=...` 获取该知识点历史。

## 评测

```bash
cd backend
export DEEPSEEK_API_KEY=sk-xxxx
python3 agent/eval_agent.py
# 结果：agent/data/eval_results.csv
```

## 换模型

```bash
export LLM_BASE_URL=https://api.openai.com/v1
export LLM_MODEL=gpt-4o-mini
```

## 加一个工具（比如判题）

1. 在 `tools.py` 写函数
2. 在 `TOOLS` 里加 schema（描述写清"什么时候用"）
3. 在 `REGISTRY` 里注册

`pipeline.py`、`app.py`、前端都不用改。
