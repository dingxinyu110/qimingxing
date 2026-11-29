"""Minimal SQLite cookie auth for teacher endpoints."""
import hashlib, hmac, secrets, sqlite3, time
from pathlib import Path
from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse
DB=Path(__file__).resolve().parent/'data'/'users.db'; DB.parent.mkdir(exist_ok=True)
def init():
 with sqlite3.connect(DB) as c:
  c.execute('CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, account TEXT UNIQUE NOT NULL, password_hash TEXT NOT NULL, role TEXT NOT NULL DEFAULT "student", created_at REAL NOT NULL)')
  c.execute('CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY, user_id INTEGER NOT NULL, expires_at REAL NOT NULL)')
  c.execute("CREATE TABLE IF NOT EXISTS profiles(user_id INTEGER PRIMARY KEY, data TEXT NOT NULL DEFAULT '{}', updated_at REAL NOT NULL)")
  c.commit()
def _hash(p,s=None):
 s=s or secrets.token_hex(16); return s+':'+hashlib.scrypt(p.encode(),salt=bytes.fromhex(s),n=2**14,r=8,p=1).hex()
def create_user(account,password,role='student'):
 if len(account)<2 or len(password)<8: raise ValueError('账号至少 2 位，密码至少 8 位')
 try:
  with sqlite3.connect(DB) as c:
   cur=c.execute('INSERT INTO users(account,password_hash,role,created_at) VALUES(?,?,?,?)',(account,_hash(password),role,time.time())); c.commit(); return cur.lastrowid
 except sqlite3.IntegrityError: raise ValueError('账号已存在')
def login(account,password):
 with sqlite3.connect(DB) as c: row=c.execute('SELECT id,password_hash,role FROM users WHERE account=?',(account,)).fetchone()
 if not row: return None
 salt,expected=row[1].split(':',1); actual=_hash(password,salt).split(':',1)[1]
 if not hmac.compare_digest(actual,expected): return None
 token=secrets.token_urlsafe(32)
 with sqlite3.connect(DB) as c: c.execute('INSERT INTO sessions VALUES(?,?,?)',(token,row[0],time.time()+86400)); c.commit()
 return token

def logout(token):
 if not token: return
 with sqlite3.connect(DB) as c:
  c.execute('DELETE FROM sessions WHERE token=?',(token,)); c.commit()

def user_from_request(request):
 token=request.cookies.get('xl_session')
 if not token:return None
 with sqlite3.connect(DB) as c: return c.execute('SELECT u.id,u.account,u.role FROM sessions s JOIN users u ON u.id=s.user_id WHERE s.token=? AND s.expires_at>?',(token,time.time())).fetchone()

def require_teacher(request):
 user=user_from_request(request)
 if not user or user[2] != 'teacher': raise HTTPException(status_code=401,detail='需要教师账号登录')
 return user
init()


def profile(user_id):
 import json
 with sqlite3.connect(DB) as c:
  row=c.execute("SELECT data FROM profiles WHERE user_id=?",(user_id,)).fetchone()
 return json.loads(row[0]) if row else {}

def save_profile(user_id,data):
 import json
 with sqlite3.connect(DB) as c:
  c.execute("INSERT INTO profiles(user_id,data,updated_at) VALUES(?,?,?) ON CONFLICT(user_id) DO UPDATE SET data=excluded.data,updated_at=excluded.updated_at",(user_id,json.dumps(data,ensure_ascii=False),time.time())); c.commit()

def save_progress(user_id, topic_id, record):
 import json
 with sqlite3.connect(DB) as c:
  c.execute('BEGIN IMMEDIATE')
  row=c.execute('SELECT data FROM profiles WHERE user_id=?',(user_id,)).fetchone()
  data=json.loads(row[0]) if row else {}
  progress=data.setdefault('progress',{})
  previous=progress.get(topic_id,{})
  if record.get('updatedAt',0) >= previous.get('updatedAt',0):
   progress[topic_id]=record
  c.execute("INSERT INTO profiles(user_id,data,updated_at) VALUES(?,?,?) ON CONFLICT(user_id) DO UPDATE SET data=excluded.data,updated_at=excluded.updated_at",(user_id,json.dumps(data,ensure_ascii=False),time.time()))
  c.commit()
 return progress[topic_id]
