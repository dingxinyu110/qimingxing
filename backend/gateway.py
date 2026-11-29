"""统一入口：一个端口托管「首页 + 翻译 + 变声 + 数据可视化」。

    python3 gateway.py      # http://127.0.0.1:8080

三个模块也仍然可以各自单独启动（见各目录 README）。
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

from fastapi import FastAPI, Request, Form
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

BASE = Path(__file__).resolve().parent


def _load(alias: str, path: Path):
    """按文件路径加载子应用，避免三个 app.py 重名互相覆盖。"""
    sys.path.insert(0, str(path.parent))
    spec = importlib.util.spec_from_file_location(alias, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"无法加载 {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[alias] = module
    spec.loader.exec_module(module)
    return module


translate_app = _load("translate_app", BASE / "translate" / "app.py").app
voice_app = _load("voice_app", BASE / "voice" / "app.py").app
dataviz_app = _load("dataviz_app", BASE / "dataviz" / "app.py").app
teach_app = _load("teach_app", BASE / "teach" / "app.py").app

app = FastAPI(title="小老师 · 智能助手", version="1.0.0")

@app.get("/api/profile")
def get_profile(request: Request):
    u=user_from_request(request)
    if not u: return JSONResponse(status_code=401, content={"error":"未登录"})
    return {"profile": profile(u[0])}

@app.put("/api/profile")
async def put_profile(request: Request):
    u=user_from_request(request)
    if not u: return JSONResponse(status_code=401, content={"error":"未登录"})
    data=await request.json()
    if not isinstance(data,dict): return JSONResponse(status_code=400,content={"error":"画像必须是 JSON 对象"})
    if len(str(data)) > 200000: return JSONResponse(status_code=413, content={"error":"画像数据过大"})
    save_profile(u[0],data); return {"ok":True,"profile":data}

@app.put("/api/profile/progress/{topic_id}")
async def put_progress(topic_id: str, request: Request):
    u = user_from_request(request)
    if not u: return JSONResponse(status_code=401, content={"error":"未登录"})
    if not 1 <= len(topic_id) <= 80: return JSONResponse(status_code=400, content={"error":"章节编号无效"})
    try: data = await request.json()
    except ValueError: return JSONResponse(status_code=400, content={"error":"数据格式无效"})
    if not isinstance(data,dict) or len(str(data)) > 10000:
        return JSONResponse(status_code=400, content={"error":"学习记录无效或过大"})
    if data.get("course") not in ("C 语言", "高等数学") or data.get("attempts",0) < 0 or not isinstance(data.get("updatedAt"),int):
        return JSONResponse(status_code=400, content={"error":"学习记录字段无效"})
    return {"ok":True,"record":save_progress(u[0],topic_id,data)}

@app.middleware("http")
async def api_auth(request: Request, call_next):
    if request.url.path.startswith(("/agent/api/", "/teach/api/")) and request.url.path not in ("/agent/api/health", "/teach/api/teach/health"):
        if not user_from_request(request): return JSONResponse(status_code=401, content={"error":"请先登录"})
    return await call_next(request)
from auth import create_user, login, logout, user_from_request, require_teacher, profile, save_profile, save_progress

@app.post("/api/auth/register")
def register(account: str = Form(...), password: str = Form(...)):
    try: create_user(account, password, "student")
    except ValueError as e: return JSONResponse(status_code=400, content={"error": str(e)})
    return {"ok": True}

@app.post("/api/auth/login")
def auth_login(account: str = Form(...), password: str = Form(...)):
    token=login(account,password)
    if not token: return JSONResponse(status_code=401, content={"error":"账号或密码错误"})
    out=JSONResponse({"ok":True}); out.set_cookie("xl_session",token,httponly=True,samesite="lax",max_age=86400); return out

@app.get("/api/auth/me")
def auth_me(request: Request):
    u=user_from_request(request)
    if not u: return JSONResponse(status_code=401, content={"error":"未登录"})
    return {"id":u[0],"account":u[1],"role":u[2]}

@app.post("/api/auth/logout")
def auth_logout(request: Request):
    logout(request.cookies.get("xl_session"))
    out=JSONResponse({"ok":True}); out.delete_cookie("xl_session"); return out


@app.get("/api/gateway/health")
def health():
    return {
        "ok": True,
        "modules": [
            {"name": "翻译", "path": "/translate/"},
            {"name": "变声", "path": "/voice/"},
            {"name": "数据可视化", "path": "/dataviz/"},
            {"name": "教学台", "path": "/teach.html"},
            {"name": "物体识别", "path": "/vision/"},
            {"name": "拍照识题", "path": "/photo/"},
            {"name": "拍摄与编辑", "path": "/camera/"},
            {"name": "在线评测", "path": "/judge/"},
        ],
    }


app.mount("/translate", translate_app)
app.mount("/voice", voice_app)
app.mount("/dataviz", dataviz_app)
@app.get("/teach/teacher")
def teacher_guard(request: Request):
    require_teacher(request)
    from fastapi.responses import FileResponse
    return FileResponse(BASE / "teach" / "static" / "teacher.html")

app.mount("/teach", teach_app)
app.mount("/vision", StaticFiles(directory=str(BASE / "vision"), html=True), name="vision")
app.mount("/photo", StaticFiles(directory=str(BASE / "photo"), html=True), name="photo")
app.mount("/camera", StaticFiles(directory=str(BASE / "camera"), html=True), name="camera")
judge_app = _load("judge_app", BASE / "judge" / "app.py").app
app.mount("/judge", judge_app)
agent_app = _load("agent_app", BASE / "agent" / "app.py").app
app.mount("/agent", agent_app)

app.mount("/", StaticFiles(directory=str(BASE / "web"), html=True), name="web")


def main():
    import uvicorn

    uvicorn.run("gateway:app", host="127.0.0.1", port=8080, reload=False)


if __name__ == "__main__":
    main()
