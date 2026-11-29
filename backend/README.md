# 后台源码

入口：`gateway.py`

启动：

```bash
python3 -m pip install -r requirements.txt
python3 gateway.py
```

默认地址：`http://127.0.0.1:8080`

包含翻译、语音、数据可视化、教学、回答诊断、在线评测等后端模块。
课程教学台位于：`http://127.0.0.1:8080/teach.html`。选章后独立讲解，可在右侧查看本地参考诊断，点击「用 AI 细查错因」使用 DeepSeek 诊断。此功能需要在后端设置 `DEEPSEEK_API_KEY`。
讲解质量评价位于：`http://127.0.0.1:8080/quality.html`。每道题先保存评分依据，再提交学生讲解。

## 账号与判题安全

账号接口：`POST /api/auth/register`、`POST /api/auth/login`、`GET /api/auth/me`。教师演示页 `/teach/teacher` 需要教师 Cookie 登录。
在线判题默认关闭。公网部署必须在无网络、非 root、只读文件系统的容器中设置 `JUDGE_PUBLIC=1 JUDGE_SANDBOX=1`。
