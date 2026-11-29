# 启明星 · 大学学习版

> 一个面向大学课程的 AI 学习平台：学生先讲、AI 追问、按四维评分，把「听懂」变成「讲明白」。
>
> 写于 2026 年，是一个学生从零搭起来的完整项目——留作见证。

<p align="left">
  <img alt="Python" src="https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white">
  <img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-0.11x-009688?logo=fastapi&logoColor=white">
  <img alt="License" src="https://img.shields.io/badge/License-MIT-green">
  <img alt="Status" src="https://img.shields.io/badge/status-active-brightgreen">
</p>

## 这是什么

启明星是一个本地运行的「AI 助教」网站。和常见的「问答机器人」不同，它的核心是**角色反转**：

> **学生先讲，AI 后问。** 你把一道题讲给 AI 听，AI 扮演一个"不太懂的同学"不断追问，
> 你的讲解被拆成准确性、完整性、具体性、因果性四个维度打分，卡壳的地方标红并关联到教材。

它把「我好像懂了」变成「我真的讲得出来」，这是这个项目最初的想法，也是全部代码的目的。

## 功能一览

| 模块 | 说明 | 入口 |
| --- | --- | --- |
| **教学台** | 选章节 → 看学习卡与逻辑链 → 独立讲解 → 被追问 → 四维雷达评分 | `/teach.html` |
| 教师演示端 | 查看班级讲解记录、卡壳节点、学习画像导出 CSV | `/teach/teacher` |
| **小老师 Agent** | 多轮对话 + 错因诊断（三分类）+ 六种追问策略 + BM25 检索知识库 | `/agent/` |
| 讲解质量评价 | 每道题先保存评分依据，再评学生讲解 | `/quality.html` |
| C 语言练习 | 10 章课程与题目 | `/` |
| 拍照识题 | 浏览器端 YOLOv8n（ONNX）定位题目区域 | `/photo` |
| 翻译 / 语音变声 | 文本翻译、语音处理 | `/translate`、`/voice` |
| 数据可视化 | 上传数据 → 自动分析与出图 | `/dataviz` |
| 在线判题 | 代码沙箱评测（**默认关闭**，需 Docker 隔离） | `/judge` |
| 账号系统 | 注册 / 登录 / 学习记录同步 | `/api/auth/*` |

## 界面截图

**首页：把你的理解写下来**

![首页](docs/screenshot-home.png)

**章节练习：答题即时判分与薄弱点监测**

![章节练习](docs/screenshot-practice.png)

## 快速开始

```bash
git clone https://github.com/你的用户名/qimingxing.git
cd qimingxing/backend

python3 -m pip install -r requirements.lock

cp ../.env.example ../.env        # 填入 DEEPSEEK_API_KEY（不填也能跑，见下）
export DEEPSEEK_API_KEY=sk-xxxx   # 或在启动终端里设置

python3 gateway.py
```

打开 <http://127.0.0.1:8080/>，教学台是 <http://127.0.0.1:8080/teach.html>。

> 也可以直接看部署好的演示版：<https://43.128.31.204>（演示环境，在线判题已关闭）

**没有 API Key 会怎样**：教学台仍能完成本地参考诊断、动态逻辑链与学习行为记录，
只是「AI 深度诊断」和「四维 AI 评分」不会返回真实结果。**项目不会因为缺 Key 就崩掉**，
这是刻意做的降级设计。

## 目录结构

```
qimingxing/
├── backend/
│   ├── gateway.py          # 统一入口：一个端口托管所有子应用
│   ├── auth.py             # 账号：注册 / 登录 / 会话
│   ├── agent/              # 小老师 Agent：对话、诊断、评分、RAG、评测
│   ├── teach/              # 教学台与教师演示端
│   ├── judge/              # 在线判题（Docker 沙箱，默认关闭）
│   ├── vision/             # 拍照识题（YOLOv8n + onnxruntime-web）
│   ├── translate/ voice/   # 翻译、语音
│   ├── dataviz/            # 数据可视化
│   ├── web/                # 前端页面与静态资源
│   └── requirements.lock   # 依赖锁定
├── .env.example            # 环境变量模板（.env 不提交）
├── .gitignore
└── README.md
```

## 关于 AI

- 模型通过**兼容 OpenAI 的 HTTP 接口**调用，默认 DeepSeek；
- 所有提示词集中在 `backend/agent/prompts.py`，有 v0 / v1 / agent 三个版本可对比；
- 检索用纯 Python 实现的 **BM25**，不引入向量库，降低部署门槛；
- 对话与学习画像存在本地 **SQLite**，不出本机；
- **API Key 只存在后端环境变量里，浏览器永远接触不到。**

## 安全说明

- 在线判题默认关闭（`JUDGE_PUBLIC=0`）。**公网部署前必须**启用 Docker 沙箱
  （`JUDGE_SANDBOX=1`），容器需无网络、非 root、只读文件系统，否则等于开放任意代码执行；
- `.env` 已加入 `.gitignore`，仓库里只有 `.env.example`；
- 账号密码经哈希存储，教师端需要教师身份 Cookie。

## 项目时间线

| 时间 | 事件 |
| --- | --- |
| 2026.10 | 想法：能不能让 AI 逼我把题讲清楚？ |
| 2026.11.08 | 完成「角色反转 UI」合并版，教学台成形 |
| 2026.11.29 | 整理代码、补文档，正式开源 |

## 致谢

感谢在开发过程中给过建议的老师和同学。如果这个项目对你有用，
点一个 **Star** 就是最好的鼓励。

## License

[MIT](LICENSE) © 2026 丁鑫雨
