const app = document.querySelector('#app');

const state = { screen: 'home', authMode: 'login', nick: JSON.parse(localStorage.getItem('xl_current') || '{}').nick || '同学', messages: [] };
function progressData() { const records = window.XLProgress.read(); return Object.fromEntries(Object.entries(records).filter(([, r]) => r.course !== '微观经济学')); }
function safeText(value) { return String(value).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }
function shell(content, extra = '') { app.innerHTML = `<div class="app-shell ${extra}">${content}</div>`; }
function tag(value) { return `<span class="eyebrow">${value}</span>`; }
function avatar() { return `<button class="avatar" onclick="go('login')" aria-label="账户">${safeText(state.nick.slice(0, 1))}</button>`; }
function topbar() { return `<header class="topbar"><button class="brand-mini" onclick="go('home')"><span class="brand-star">启</span><span>启明星</span><small>小老师</small></button><nav class="main-nav" aria-label="主导航"><a href="teach.html">开始讲解</a><a href="c-lab.html">章节练习</a><button onclick="go('report')">学习记录</button></nav><div class="topbar-actions">${avatar()}</div></header>`; }
function go(screen) { state.screen = screen; render(); }
function render() {
  if (state.screen === 'login') return renderLogin();
  if (state.screen === 'home') return renderHome();
  if (state.screen === 'teach') { location.href = 'teach.html'; return; }
  if (state.screen === 'chat') return renderChat();
  if (state.screen === 'translate') return renderTranslate();
  if (state.screen === 'report') return renderReport();
  return renderFeature(state.screen);
}

function renderLogin() {
  shell(`<section class="login-page"><div class="login-visual"><div class="orb orb-one"></div><div class="orb orb-two"></div><div class="visual-copy">${tag('大学生讲解式学习平台')}<h1>把“听懂了”<br><em>变成“讲给我听”</em></h1><p>小老师会装作有点糊涂，陪你讲解、出题、纠错，把知识真正变成自己的。</p><div class="visual-points"><span>✦ 讲解式学习</span><span>◌ 证据驱动反馈</span><span>↗ 章节学习画像</span></div></div></div><div class="login-card"><div class="brand-lockup"><div class="brand-mark">✦</div><div><strong>小老师</strong><small>AI 学习助手</small></div></div><div class="auth-tabs"><button class="${state.authMode === 'login' ? 'active' : ''}" onclick="toggleAuth('login')">登录</button><button class="${state.authMode === 'register' ? 'active' : ''}" onclick="toggleAuth('register')">注册</button></div><form onsubmit="submitAuth(event)"><label>手机号或邮箱<input id="account" required placeholder="请输入手机号或邮箱"></label><label>${state.authMode === 'register' ? '设置密码' : '密码'}<input id="password" type="password" required placeholder="至少 8 位密码"></label>${state.authMode === 'register' ? '<label>昵称<input id="nickname" placeholder="例如：小林"></label>' : ''}<button class="primary-btn" type="submit">${state.authMode === 'login' ? '登录并开始' : '注册并开始'} <span>→</span></button></form><button class="guest-btn" onclick="guestLogin()">先体验一下 · 游客进入</button><p class="login-note">游客学习记录只保存在当前浏览器；注册登录后可同步章节记录。</p></div></section>`);
}
function toggleAuth(mode) { state.authMode = mode; renderLogin(); }
async function submitAuth(e) {
  e.preventDefault();
  const account = document.querySelector('#account').value.trim();
  const password = document.querySelector('#password').value;
  const nick = document.querySelector('#nickname')?.value.trim() || '学习者';
  if (state.authMode === 'register' && password.length < 8) return alert('密码至少需要 8 位');
  try {
    const form = new URLSearchParams({account, password});
    if (state.authMode === 'register') {
      const registered = await fetch('/api/auth/register', {method:'POST', body:form});
      if (!registered.ok) { const data = await registered.json().catch(() => ({})); return alert(data.error || '注册失败'); }
    }
    const response = await fetch('/api/auth/login', {method:'POST', body:form});
    if (!response.ok) { const data = await response.json().catch(() => ({})); return alert(data.error || '登录失败'); }
    const previous = JSON.parse(localStorage.getItem('xl_current') || '{}');
    state.nick = state.authMode === 'register' ? nick : (previous.account === account ? previous.nick : '学习者');
    window.XLProgress.setAccount(account);
    localStorage.setItem('xl_current', JSON.stringify({account, nick:state.nick}));
    localStorage.removeItem('xl_users');
    await window.XLProgress.sync();
    go('home');
  } catch (_) { alert('无法连接登录服务，请确认网站已启动。'); }
}
function guestLogin() {
  state.nick = '体验者';
  localStorage.removeItem('xl_current');
  window.XLProgress.setAccount('');
  go('home');
}

function renderHome() {
  const records = Object.values(progressData());
  const attempts = records.reduce((n, r) => n + (r.attempts || 0), 0);
  const minutes = Math.round(records.reduce((n, r) => n + (r.elapsedMs || 0), 0) / 60000);
  const studied = records.filter(r => r.attempts).length;
  shell(`${topbar()}<main class="home-main college-home"><section class="welcome-grid"><div class="welcome-card"><div class="welcome-copy"><span class="eyebrow">学生教 AI · AI 向学生追问</span><h1>你来讲，<br>小老师来问。</h1><p>选一个大学课程知识点，用自己的话解释。它会追问你没讲清的地方，最后再看依据和评价。</p><div class="welcome-actions"><a class="primary-btn" href="teach.html">开始讲解 <span>↗</span></a></div></div><div class="role-preview" aria-label="讲解流程示例"><div class="preview-label">一轮讲解是这样开始的</div><div class="preview-line"><small>学生</small><p>指针变量存储对象的地址。</p></div><div class="preview-line preview-ai"><small>小老师</small><p>那为什么通过它可以访问这个对象？</p></div><div class="preview-foot">讲解 → 追问 → 修正</div></div></div><aside class="progress-card"><span class="section-kicker">学习记录</span><div class="metric-row"><strong>${studied}</strong><span>已讲章节</span></div><div class="metric-row"><strong>${attempts}</strong><span>讲解次数</span></div><div class="metric-row"><strong>${minutes}</strong><span>学习分钟</span></div><button onclick="go('report')">查看学习记录 ↗</button></aside></section><section class="section-head"><div><span class="section-kicker">课程</span><h2>从哪里开始？</h2></div><span class="section-note">选择一门课，再选知识点</span></section><section class="course-paths"><a href="teach.html#c-intro"><span>01 · 程序设计</span><h3>C 语言</h3><p>从程序结构到指针与文件，讲清概念、条件和代码。</p><b>开始讲解 ↗</b></a><a href="teach.html#math-limit"><span>02 · 数学基础</span><h3>高等数学</h3><p>按同济版第八版上、下册 12 章学习与讲解。</p><b>开始讲解 ↗</b></a></section><section class="section-head"><div><span class="section-kicker">按需使用</span><h2>练习与复盘</h2></div></section><section class="support-links"><a href="c-lab.html"><b>章节练习</b><span>按题型练习 C 语言，再回到讲解中解释思路</span><i>↗</i></a><a href="quality.html"><b>讲解质量评价</b><span>按题目评分依据，查看四维得分与证据</span><i>↗</i></a><button onclick="go('report')"><b>学习记录</b><span>回看讲解次数、用时与知识点变化</span><i>↗</i></button></section></main>`);
}
function checkModuleStatus() {
  const badges = [...document.querySelectorAll('.feature-status')];
  if (!badges.length) return;
  const localHost = location.hostname === 'localhost' || location.hostname === '127.0.0.1';
  const base = localHost && location.port !== '8080' ? 'http://127.0.0.1:8080' : '';
  const finish = (online) => badges.forEach(b => { b.classList.toggle('online', online); b.classList.toggle('demo', !online); b.innerHTML = `<i></i>${online ? '在线' : '演示可用'}`; });
  fetch(`${base}/api/gateway/health`, { signal: AbortSignal.timeout ? AbortSignal.timeout(1800) : undefined }).then(r => r.ok ? r.json() : Promise.reject()).then(() => finish(true)).catch(() => finish(false));
}
function openFeature(id) { if (id === 'diagnose' || id === 'teach') { location.href = 'teach.html'; return; } if (id === 'quality') { location.href = 'quality.html'; return; } if (id === 'cquiz') { location.href = 'c-lab.html'; return; } if (id === 'chat' || id === 'translate' || id === 'report') return go(id); renderFeature(id); }

function renderChat() { if (!state.messages.length) state.messages = [{ role: 'ai', text: '你好，我可以陪你整理思路，也可以从课程目录开始。' }]; shell(`${topbar()}<main class="workspace chat-workspace"><div class="workspace-head"><button class="back-link" onclick="go('home')">← 返回首页</button>${tag('S3 · 主对话')}<h1>学习对话</h1><p>把问题说出来，答案才有机会变成自己的。</p></div><section class="chat-panel"><div class="chat-messages">${state.messages.map(m => `<div class="chat-row ${m.role}"><div class="chat-avatar">${m.role === 'ai' ? '✦' : state.nick.slice(0, 1)}</div><div class="chat-bubble">${safeText(m.text)}</div></div>`).join('')}</div><div class="quick-prompts"><button onclick="sendChat('帮我把今天学的内容整理成三句话')">整理成三句话</button><button onclick="sendChat('我想用教 AI 的方法复习')">开始复习</button><button onclick="sendChat('给我一个简单例子')">举个例子</button></div><form class="chat-input" onsubmit="submitChat(event)"><input id="chatInput" placeholder="输入你想聊的内容…"><button aria-label="发送">↑</button></form></section></main>`); }
function submitChat(e) { e.preventDefault(); const input = document.querySelector('#chatInput'); if (input.value.trim()) sendChat(input.value.trim()); }
async function sendChat(text) {
  state.messages.push({role:'user', text});
  renderChat();
  const current = JSON.parse(localStorage.getItem('xl_current') || '{}');
  if (!current.account) {
    state.messages.push({role:'ai', text:'请先在首页登录，再使用 AI 对话。'});
    renderChat();
    return;
  }
  const sessionKey = 'xl_chat_session_' + current.account;
  let sessionId = localStorage.getItem(sessionKey);
  if (!sessionId) {
    sessionId = crypto.randomUUID ? crypto.randomUUID() : String(Date.now());
    localStorage.setItem(sessionKey, sessionId);
  }
  try {
    const response = await fetch('/agent/api/chat', {
      method:'POST', headers:{'Content-Type':'application/json'},
      body:JSON.stringify({session_id:sessionId, user_id:current.account, text})
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(response.status === 401 ? '登录已失效，请返回首页重新登录。' : data.error || 'AI 暂不可用。');
    state.messages.push({role:'ai', text:data.reply});
  } catch (error) {
    state.messages.push({role:'ai', text:'AI 暂不可用：' + error.message});
  }
  renderChat();
}

function renderTranslate() { shell(`${topbar()}<main class="workspace"><div class="workspace-head"><button class="back-link" onclick="go('home')">← 返回首页</button>${tag('S3 · 翻译工具')}<h1>逐句对照翻译</h1><p>标准与口语化表达，按需要切换。</p></div><section class="translate-panel"><div class="translate-row"><select id="sourceLang"><option value="auto">自动检测</option><option value="zh">中文</option><option value="en">英语</option><option value="ja">日语</option></select><span>→</span><select id="targetLang"><option value="en">英语</option><option value="zh">中文</option><option value="ja">日语</option></select><select id="translateStyle"><option value="standard">标准</option><option value="casual">口语化</option></select></div><textarea id="translateInput" placeholder="输入要翻译的文字，例如：The earth goes around the sun."></textarea><input id="glossaryInput" class="glossary-input" placeholder="术语表（可选）：光合作用=photosynthesis；每行一个"><button class="primary-btn" onclick="runTranslate()">开始翻译 <span>→</span></button><div id="translateResult" class="translate-result">翻译结果会按句子逐条显示</div></section></main>`); }
async function runTranslate() { const q = document.querySelector('#translateInput').value.trim(); const out = document.querySelector('#translateResult'); if (!q) { out.textContent = '请先输入文字'; return; } out.textContent = '翻译中…'; const glossary = document.querySelector('#glossaryInput').value.split('\n').map(x => x.split('=')).filter(x => x.length === 2).map(x => ({ term: x[0].trim(), translation: x[1].trim() })); try { const localHost = location.hostname === 'localhost' || location.hostname === '127.0.0.1'; const apiBase = location.protocol === 'file:' ? 'http://127.0.0.1:8000' : (localHost && location.port === '8000' ? '' : '/translate'); const r = await fetch(`${apiBase}/api/translate`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ text: q, source: document.querySelector('#sourceLang').value, target: document.querySelector('#targetLang').value, style: document.querySelector('#translateStyle').value, glossary }) }); const d = await r.json(); if (!r.ok) throw new Error(d.detail || '翻译失败'); out.innerHTML = `<b>检测语言：${safeText(d.detected)} · ${d.mode === 'llm' ? 'DeepSeek' : '演示模式'}</b>${d.segments.map(x => `<div class="segment"><div>${safeText(x.src)}</div><strong>${safeText(x.dst)}</strong></div>`).join('')}`; } catch (e) { const demo = document.querySelector('#targetLang').value === 'zh' ? '这是一个演示翻译结果。连接翻译服务后会返回逐句对照内容。' : 'This is a demo translation. Connect the translation service for sentence-by-sentence results.'; out.innerHTML = `<b>演示模式 · 翻译服务不可用</b><div class="segment"><div>${safeText(q)}</div><strong>${safeText(demo)}</strong></div>`; } }

function renderReport() {
  const records = Object.values(progressData()).filter(r => r.attempts);
  const totalAttempts = records.reduce((n, r) => n + r.attempts, 0);
  const stalls = records.reduce((n, r) => n + (r.stalls || 0), 0);
  const minutes = Math.round(records.reduce((n, r) => n + (r.elapsedMs || 0), 0) / 60000);
  const rows = records.sort((a, b) => (b.updatedAt || 0) - (a.updatedAt || 0)).map(r => `<div class="report-topic"><div><b>${safeText(r.title)}</b><small>${safeText(r.course)} · ${r.attempts} 次讲解 · 卡壳 ${r.stalls || 0} 次 · 作答前思考 ${Math.round((r.hesitationMs || 0) / 1000)} 秒</small></div><strong>${r.total == null ? '待评估' : r.total + '/8' + (r.scoreSource === 'model' ? ' · AI' : ' · 本地参考')}</strong></div>`).join('') || '<p class="muted">还没有学习记录。选一章并完成第一次讲解后，这里会出现真实数据。</p>';
  shell(`${topbar()}<main class="workspace college-report"><div class="workspace-head"><button class="back-link" onclick="go('home')">← 返回首页</button>${tag('LEARNING PROFILE')}<h1>学习画像</h1><p>按章节记录作答、卡壳和讲解质量，帮助你决定下一步复习什么。</p></div><div class="report-overview"><div><span>已学章节</span><strong>${records.length}</strong></div><div><span>讲解次数</span><strong>${totalAttempts}</strong></div><div><span>卡壳次数</span><strong>${stalls}</strong></div><div><span>学习分钟</span><strong>${minutes}</strong></div></div><section class="report-card"><div class="report-card-head"><h2>章节记录</h2><div><button onclick="exportProgress()">导出记录 CSV</button><button onclick="location.href='teach.html'">继续学习 →</button></div></div>${rows}</section><p class="report-note">登录后章节记录会同步到账号，游客记录仅在当前浏览器。导出的 CSV 可用于课程讨论。</p></main>`);
}
function exportProgress() { const rows = Object.values(progressData()).filter(r => r.attempts); const csv = [['课程','章节','讲解次数','卡壳次数','作答前思考秒数','最近评分（满分8）','更新时间'].join(','), ...rows.map(r => [r.course,r.title,r.attempts,r.stalls || 0,Math.round((r.hesitationMs || 0)/1000),r.total ?? '',new Date(r.updatedAt || Date.now()).toLocaleString('zh-CN')].map(v => '"' + String(v).replace(/"/g,'""') + '"').join(','))].join('\r\n'); const url = URL.createObjectURL(new Blob(['\ufeff',csv],{type:'text/csv;charset=utf-8'})); const link = document.createElement('a'); link.href=url; link.download='启明星-章节学习画像.csv'; link.click(); setTimeout(() => URL.revokeObjectURL(url),1000); }

function renderVoice() {
  shell(`${topbar()}<main class="workspace"><div class="workspace-head"><button class="back-link" onclick="go('home')">← 返回首页</button>${tag('S3 · 文字变声')}<h1>让文字换一种声音</h1><p>选择音色和语速，用浏览器自带语音引擎朗读你的文字。</p></div><section class="voice-panel"><textarea id="voiceText" maxlength="500" placeholder="输入要变成声音的文字……\n建议 3 句话以内，生成更快"></textarea><div class="voice-meta"><span id="voiceCount">0 / 500</span><button class="link-btn" onclick="loadVoiceSample()">载入示例</button><button class="link-btn" onclick="document.querySelector('#voiceText').value=''; updateVoiceCount()">清空</button></div><div class="voice-controls"><label>音色<select id="voiceName"><option>自然女声</option><option>清晰女声</option><option>稳重男声</option><option>机器人</option></select></label><label>语速 <span id="voiceRateLabel">1.0×</span><input id="voiceRate" type="range" min="0.7" max="1.3" step="0.05" value="1" oninput="updateVoiceRate()"></label></div><div class="voice-presets"><button class="voice-preset selected" onclick="selectVoicePreset(this,'原声')">◉<span>原声</span></button><button class="voice-preset" onclick="selectVoicePreset(this,'轻快')">✦<span>轻快</span></button><button class="voice-preset" onclick="selectVoicePreset(this,'大叔')">◒<span>大叔</span></button><button class="voice-preset" onclick="selectVoicePreset(this,'机器人')">▦<span>机器人</span></button></div><button class="primary-btn wide" onclick="generateVoice()">生成声音 <span>→</span></button><div id="voiceResult" class="voice-result"><div class="voice-wave">${Array.from({length: 28}, (_, i) => `<i style="--h:${20 + (i * 17) % 58}%"></i>`).join('')}</div><span>点击“生成声音”后开始朗读</span></div></section></main>`);
  updateVoiceCount();
}
function updateVoiceCount() { const el = document.querySelector('#voiceText'), out = document.querySelector('#voiceCount'); if (el && out) { out.textContent = `${el.value.length} / 500`; el.oninput = updateVoiceCount; } }
function loadVoiceSample() { const el = document.querySelector('#voiceText'); if (el) { el.value = '指针变量存储对象的地址，通过解引用可以访问该对象。'; updateVoiceCount(); } }
function updateVoiceRate() { const el = document.querySelector('#voiceRate'), out = document.querySelector('#voiceRateLabel'); if (el && out) out.textContent = `${Number(el.value).toFixed(2)}×`; }
function selectVoicePreset(button, preset) { document.querySelectorAll('.voice-preset').forEach(x => x.classList.remove('selected')); button.classList.add('selected'); const voice = document.querySelector('#voiceName'); if (voice && preset !== '原声') voice.value = preset === '轻快' ? '自然女声' : preset; }
function generateVoice() { const text = document.querySelector('#voiceText')?.value.trim(); const result = document.querySelector('#voiceResult'); if (!text) { result.innerHTML = '<span class="demo-result"><span>!</span>请先输入一段文字</span>'; return; } const rate = Number(document.querySelector('#voiceRate')?.value || 1); const voiceName = document.querySelector('#voiceName')?.value || '自然女声'; if ('speechSynthesis' in window) { speechSynthesis.cancel(); const utter = new SpeechSynthesisUtterance(text); utter.lang = /[a-zA-Z]/.test(text) ? 'zh-CN' : 'zh-CN'; utter.rate = rate; speechSynthesis.speak(utter); } result.innerHTML = `<div class="voice-wave playing">${Array.from({length: 28}, (_, i) => `<i style="--h:${24 + (i * 23) % 58}%"></i>`).join('')}</div><div class="voice-result-meta"><b>正在朗读 · ${voiceName}</b><span>${rate.toFixed(2)}× · 浏览器语音引擎</span></div>`; }

function renderDataViz() {
  shell(`${topbar()}<main class="workspace"><div class="workspace-head"><button class="back-link" onclick="go('home')">← 返回首页</button>${tag('S3 · 数据可视化')}<h1>把表格变成一张图</h1><p>上传 CSV，自动识别维度和指标，先在浏览器里生成一张可读的图表。</p></div><section class="viz-panel"><label class="dropzone" for="vizFile"><span class="dropzone-icon">📊</span><b>把 CSV 拖进来，或点击选择文件</b><small>也可以先看演示数据 · 支持本地浏览器解析</small></label><input id="vizFile" type="file" accept=".csv,text/csv" hidden onchange="handleVizFile(event)"><div class="viz-actions"><button class="soft-btn" onclick="loadVizSample()">载入示例数据</button><span id="vizFileName">尚未选择文件</span></div><div id="vizOutput" class="viz-output"><div class="viz-empty">上传或载入示例后，这里会出现图表和结论。</div></div></section></main>`); }
function loadVizSample() { renderVizData('示例-月度销售.csv', [['月份','销售额','订单数'],['1月','128000','320'],['2月','146000','352'],['3月','139000','341'],['4月','172000','418'],['5月','185000','456'],['6月','210000','512']]); }
function handleVizFile(event) { const file = event.target.files?.[0]; if (!file) return; const reader = new FileReader(); reader.onload = () => { const rows = parseCSV(String(reader.result || '')); renderVizData(file.name, rows); }; reader.readAsText(file, 'UTF-8'); }
function parseCSV(text) { return text.split(/\r?\n/).map(line => line.trim()).filter(Boolean).map(line => { const cells=[]; let cell='', quoted=false; for (let i=0;i<line.length;i++){ const ch=line[i]; if(ch==='"'){ quoted=!quoted; continue; } if(ch===',' && !quoted){ cells.push(cell.trim()); cell=''; } else cell+=ch; } cells.push(cell.trim()); return cells; }); }
function renderVizData(name, rows) { const output = document.querySelector('#vizOutput'), fileName = document.querySelector('#vizFileName'); if (!output || !rows || rows.length < 2) return; if (fileName) fileName.textContent = name; const headers = rows[0], data = rows.slice(1).filter(r => r.length); const numericIndex = headers.findIndex((_, i) => data.some(row => !Number.isNaN(Number(row[i])) && row[i] !== '')); const dimIndex = numericIndex === 0 ? 1 : 0; const points = data.map(r => ({ label: r[dimIndex] || `项目 ${data.indexOf(r)+1}`, value: Number(r[numericIndex]) || 0 })).filter(p => p.label); const max = Math.max(...points.map(p => p.value), 1); const total = points.reduce((sum,p) => sum+p.value,0); const top = [...points].sort((a,b)=>b.value-a.value)[0]; const rowsHtml = data.slice(0,8).map(row => `<tr>${headers.map((h,i)=>`<td>${row[i] || ''}</td>`).join('')}</tr>`).join(''); output.innerHTML = `<div class="viz-summary"><span class="viz-chip">已识别 ${data.length} 行</span><span class="viz-chip">维度：${headers[dimIndex]}</span><span class="viz-chip">指标：${headers[numericIndex]}</span></div><div class="viz-chart">${points.map(p => `<div class="viz-bar-col"><span class="viz-value">${formatVizNumber(p.value)}</span><div class="viz-bar" style="height:${Math.max(8,p.value/max*100)}%"></div><small>${p.label}</small></div>`).join('')}</div><div class="viz-insights"><b>自动结论</b><span>${top.label}最高，${formatVizNumber(top.value)}；合计 ${formatVizNumber(total)}。</span><span>已根据“${headers[dimIndex]}”和“${headers[numericIndex]}”自动生成柱状图。</span></div><details class="viz-table"><summary>查看数据预览</summary><table><thead><tr>${headers.map(h=>`<th>${h}</th>`).join('')}</tr></thead><tbody>${rowsHtml}</tbody></table></details>`; }
function formatVizNumber(value) { return Number(value).toLocaleString('zh-CN'); }

function renderFeature(id) { if (id === "sound") return renderVoice(); if (id === "dataviz") return renderDataViz(); go("home"); }

window.toggleAuth = toggleAuth; window.submitAuth = submitAuth; window.guestLogin = guestLogin; window.go = go; window.openFeature = openFeature; window.submitChat = submitChat; window.sendChat = sendChat; window.runTranslate = runTranslate; window.loadVoiceSample = loadVoiceSample; window.updateVoiceRate = updateVoiceRate; window.selectVoicePreset = selectVoicePreset; window.generateVoice = generateVoice; window.loadVizSample = loadVizSample; window.handleVizFile = handleVizFile; window.exportProgress = exportProgress;

render();
window.XLProgress.sync().then(() => { if (state.screen === 'home' || state.screen === 'report') render(); }).catch(() => {});
