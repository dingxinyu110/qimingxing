# 小老师 · 教学引擎（核心创新模块）

> 本文描述原教学服务。当前网站教学台直接从学生讲解开始；同济版第八版高数 12 章与前端对应，详见项目根目录的 `README-大学版.md`。

**学生讲，AI 装不懂。** 讲对了不算数，讲到 AI 能复述、还能经得起三个角度的检验，才算真会。

```
先学（知识卡 + 自测）→ 讲解 → AI 抬杠 → 再讲一版 → 三关检验 → 漏洞连锁 → 报告
```

> 学生没学过就讲不出来，所以流程前面加了「先学」：每章一张知识卡（要点 + 例题 + 常见坑 + 配图），
> 两道自测全对，才能进入讲解。

## 1. 跑起来

```bash
cd teach
pip install -r requirements.txt
python3 app.py            # http://127.0.0.1:8300
```

或从根目录 `python3 gateway.py`，访问 http://127.0.0.1:8080/teach/

- 学生端：`/`（或 `/teach/`）
- 教师端：`/teacher`（或 `/teach/teacher`）

## 1.5 课程内容

内置 15 个知识点：C 语言（第 1~10 章，来自 `data/c_course.json`）+ 高等数学/微观经济学 5 个。

C 语言每章含：知识卡、2 道自测、3 个讲解要点、陷阱正则、AI 抬杠话术、三关题、历年真题。
前端配套 59 道习题（选择/判断/填空/读程序/代码填空/编程），分基础/进阶/挑战三档。

## 2. 大学课程

面向大学生提供 C 语言、高等数学和微观经济学知识点。课程数据、讲解反馈和学习画像共用同一套引擎。

## 3. 11 个创新点落在哪

| # | 创新点 | 代码/界面位置 |
|---|---|---|
| ① | 角色反转：学生教 AI | `engine.py` 的 `explain` 阶段；AI 只提问、不讲课 |
| ② | 由漏洞生成反例 | `analysis._counterexample()`：把错误变成「按你说的做会怎样」 |
| ③ | 校园专属数据库 | `kb.py`（知识点/陷阱/真题/连锁）+ `POST /api/teach/kb/import` |
| ④ | 量化评估（雷达） | `store.student_profile()` 五维 + 卡壳/犹豫/坚持次数 |
| ⑤ | 放弃图片标注，纯文本推理 | 全链路只处理文字，`analysis._build_steps()` 拆句成链 |
| ⑥ | 动态逻辑链 | 前端 `.step` 节点（绿对/黄虚/红错/灰缺），点击回看原因 |
| ⑦ | 跨表达检验（说/判/做） | `analysis.judge_transfer()` + 前端三任务卡 |
| ⑧ | 知识漏洞连锁 | `kb.linked_topics()` + `kb.questions_for()` |
| ⑨ | 异议后的数据支持与纠错 | `analysis.judge_rebuttal()`：held / wavered / unsure，必给明确总结 |
| ⑩ | 学习笔记多版本对比 | `diffing.diff_versions()` 字符级 diff |
| ⑪ | 讲解对象适配 | `persona`：`novice`（零基础）/ `advanced`（有基础） |

## 4. 评分怎么来的（可解释，不是黑箱）

```
概念准确 = 知识点覆盖率 × 4 + 1，踩中陷阱每个 -1.2
逻辑完整 = 同覆盖率；只讲一句封顶 2 分
举例恰当 = 出现「例如/比如/举个」4.5，否则 2
表达清晰 = 长度适中 4 分；有「因为/所以」+0.5；有「反正/大概」-1
表达稳定 = 5 - 卡壳×0.8 - 犹豫超 20 秒 1 分
```

每个分数都能回溯到具体一句话，答辩时可以现场指着逻辑链解释。

## 5. 规则引擎 vs 大模型

默认走规则引擎：**离线、0 延迟、结果可解释**，比赛现场断网也能演示。
需要更细的语义判断时，设 `TEACH_USE_LLM=1` 并配置 `DEEPSEEK_API_KEY`（接口已预留，失败自动回退到规则）。

## 6. 接口

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/api/teach/topics?audience=college` | 知识点列表 |
| POST | `/api/teach/session` | `{topic_id, persona, student_id}` 开始一轮 |
| POST | `/api/teach/turn` | `{session_id, action, text/answers}`，action ∈ explain/rebuttal/transfer/cascade_done/stall/hesitation |
| GET | `/api/teach/report/{session_id}` | 雷达 + 漏洞清单 |
| GET | `/api/teach/class/{班级}` | 教师端班级总览 |
| POST | `/api/teach/kb/import` | 导入校本题库（JSON） |

## 7. 导入学校自己的题库

```json
{
  "topics": [{
    "id": "net-tcp", "course": "计算机网络", "title": "TCP 三次握手",
    "summary": "同步序列号、确认收发能力。",
    "keypoints": [{"id": "k1", "text": "三次握手为了同步序列号", "kw": ["序列号", "同步"]}],
    "traps": [{"pattern": "四次", "desc": "握手是三次。"}],
    "rebuttal": {"claim": "三次握手", "challenge": "两次不够吗？", "hint": "还要同步序列号。"},
    "transfer": {
      "retell": {"prompt": "讲讲为什么是三次", "kw": ["序列号", "确认"]},
      "judge": {"prompt": "TCP 建立连接需要三次握手。", "answer": true, "why": "标准流程。"},
      "solve": {"stem": "TCP 建立连接几次握手", "options": ["2","3","4","5"], "answer": "B", "why": "三次。"}
    }
  }],
  "questions": [{"id": "q1", "topic_id": "net-tcp", "year": 2023, "stem": "握手次数", "answer": "B"}]
}
```

`keypoints[].kw` 是命中的关键词，决定规则引擎的判定；`traps[].pattern` 是正则，用来抓典型错误。

## 8. 已知限制

- 存储是内存版（重启清空），接 SQLite 只需替换 `store.py` 的函数体；
- 教师端「教学调整建议」目前是规则文案，还没有按错误类型做聚类统计；
- 大模型通道只留了开关和回退，未接真实调用（先保证离线稳定）；
- 语音输入未接，`app.py` 已留出 action 位置。

## 9. 下一步

- [ ] 接 ASR：学生直接说，`stall`（停顿）自动检测
- [ ] 班级级错误聚类：「全班 60% 在极限拆分上出错」
- [ ] 大模型通道：用 LLM 做语义级判断，规则做兜底与校验
- [ ] 把 `teach` 的雷达接到家长端周报
