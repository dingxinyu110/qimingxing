# 逐句翻译模块

适用于大学课程资料。支持自动检测语言、逐句对照、标准或口语化译法、术语表与浏览器朗读。

从 `backend` 目录运行统一服务：

```bash
python -m pip install -r requirements.txt
python gateway.py
```

打开 `http://127.0.0.1:8080/translate/`。配置 `DEEPSEEK_API_KEY` 后使用模型翻译；未配置时仅提供内置示例的演示译文。接口为 `POST /translate/api/translate`。
