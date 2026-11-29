# 判题沙箱部署

公网启用前必须在隔离容器中运行，并设置 `JUDGE_PUBLIC=1 JUDGE_SANDBOX=1`。

建议容器参数：

```bash
docker run --network=none --read-only --tmpfs /tmp:rw,noexec,nosuid,size=64m \
  --pids-limit=64 --memory=512m --cpus=1 --security-opt=no-new-privileges \
  --cap-drop=ALL qiming-judge
```

应用层默认关闭公开判题；未设置 `JUDGE_SANDBOX=1` 时即使设置 `JUDGE_PUBLIC=1` 也返回 503。
