/* 答题检测 + 学习监测
 * 负责：判分（选择/判断/填空/读程序）、作答记录、按章统计、薄弱点识别、导出。
 * 纯前端，localStorage 持久化，静态站点直接用。
 */
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory();
  else root.Quiz = factory();
})(typeof self !== "undefined" ? self : this, function () {
  "use strict";

  var KEY = "xl_c_monitor_v1";
  var memory = null;

  /* ---------------- 归一化 ---------------- */

  function toHalfWidth(s) {
    return s.replace(/[\uFF01-\uFF5E]/g, function (ch) {
      return String.fromCharCode(ch.charCodeAt(0) - 0xFEE0);
    }).replace(/\u3000/g, " ");
  }

  function norm(s) {
    return toHalfWidth(String(s == null ? "" : s))
      .replace(/\s+/g, " ")
      .trim()
      .replace(/[。；;，,、]+$/g, "")
      .toLowerCase();
  }

  function stripAll(s) {
    return toHalfWidth(String(s == null ? "" : s)).replace(/\s+/g, "").toLowerCase();
  }

  var TRUE_WORDS = ["对", "正确", "是", "√", "true", "t", "yes", "y", "1"];
  var FALSE_WORDS = ["错", "错误", "否", "×", "x", "false", "f", "no", "n", "0"];

  function parseJudge(input) {
    var v = norm(input);
    if (TRUE_WORDS.indexOf(v) >= 0) return true;
    if (FALSE_WORDS.indexOf(v) >= 0) return false;
    if (v.indexOf("对") === 0 || v.indexOf("正确") === 0) return true;
    if (v.indexOf("错") === 0) return false;
    return null;
  }

  /* ---------------- 判分 ---------------- */

  function checkProgram(q, input) {
    var code = toHalfWidth(String(input || "")).toLowerCase().replace(/\s+/g, "");
    var missing = (q.must || []).filter(function (k) {
      return code.indexOf(String(k).toLowerCase().replace(/\s+/g, "")) < 0;
    });
    var forbidden = (q.not || []).filter(function (k) {
      return code.indexOf(String(k).toLowerCase().replace(/\s+/g, "")) >= 0;
    });
    return {
      ok: missing.length === 0 && forbidden.length === 0,
      program: true, missing: missing, forbidden: forbidden,
      expected: "见参考答案", got: String(input || "").trim()
    };
  }

  function check(q, input) {
    if (q.type === "program") return checkProgram(q, input);

    var got = String(input == null ? "" : input).trim();
    var ok = false, expected = q.answer;

    if (q.type === "choice") {
      var letter = (got.match(/^[A-Ea-e]/) || [])[0];
      var pick = letter ? letter.toUpperCase() : "";
      if (!pick && q.options) {
        var idx = q.options.findIndex(function (o) { return norm(o) === norm(got); });
        if (idx >= 0) pick = String.fromCharCode(65 + idx);
      }
      ok = pick === String(q.answer).toUpperCase();
      expected = q.answer;
    } else if (q.type === "judge") {
      var b = parseJudge(got);
      var want = parseJudge(q.answer);
      ok = (b !== null) && (b === want);
      expected = q.answer;
    } else {
      var accepts = [q.answer].concat(q.answers || []);
      ok = accepts.some(function (a) {
        return stripAll(a) === stripAll(got) || norm(a) === norm(got);
      });
    }

    return { ok: ok, expected: expected, got: got };
  }

  /* ---------------- 记录 ---------------- */

  function read() {
    if (memory) return memory;
    try {
      memory = JSON.parse(localStorage.getItem(KEY) || "[]");
      if (!Array.isArray(memory)) memory = [];
    } catch (e) { memory = []; }
    return memory;
  }

  function save() {
    try { localStorage.setItem(KEY, JSON.stringify(memory.slice(-500))); } catch (e) {}
  }

  function record(entry) {
    read().push({
      qid: entry.qid, topicId: entry.topicId, chapter: entry.chapter,
      type: entry.type, ok: !!entry.ok, ms: entry.ms || 0,
      input: String(entry.input || "").slice(0, 120),
      ts: Date.now()
    });
    save();
  }

  function reset() { memory = []; save(); }

  /* ---------------- 统计 ---------------- */

  function stats(topicIds) {
    var rows = read().filter(function (r) { return !topicIds || topicIds.indexOf(r.topicId) >= 0; });

    var byChapter = {};
    rows.forEach(function (r) {
      var k = r.topicId;
      if (!byChapter[k]) byChapter[k] = { topicId: k, chapter: r.chapter, total: 0, correct: 0, ms: 0, last: 0 };
      var c = byChapter[k];
      c.total += 1;
      c.correct += r.ok ? 1 : 0;
      c.ms += r.ms;
      c.last = Math.max(c.last, r.ts);
    });

    var chapters = Object.keys(byChapter).map(function (k) {
      var c = byChapter[k];
      c.accuracy = c.total ? Math.round(c.correct / c.total * 100) / 100 : 0;
      c.avgMs = c.total ? Math.round(c.ms / c.total) : 0;
      return c;
    }).sort(function (a, b) { return a.accuracy - b.accuracy; });

    var total = rows.length;
    var correct = rows.filter(function (r) { return r.ok; }).length;
    var guessed = rows.filter(function (r) { return !r.ok && r.ms > 0 && r.ms < 2000; }).length;

    return {
      total: total, correct: correct,
      accuracy: total ? Math.round(correct / total * 100) / 100 : 0,
      guessed: guessed,
      chapters: chapters,
      weak: chapters.filter(function (c) { return c.total >= 2 && c.accuracy < 0.6; }),
      recent: rows.slice(-8).reverse()
    };
  }

  /* ---------------- 自适应难度 ---------------- */

  // 最近一次结果决定起点：错→基础，连对两次→升一档
  function nextTarget(target, ok, streak) {
    if (!ok) return { target: Math.max(1, target - 1), streak: 0 };
    var s2 = (streak || 0) + 1;
    if (s2 >= 2) return { target: Math.min(3, target + 1), streak: 0 };
    return { target: target, streak: s2 };
  }

  // 按与目标难度的距离排序（同距离时基础题优先，避免一上来就劝退）
  function orderByLevel(questions, target) {
    return questions.slice().sort(function (a, b) {
      var da = Math.abs((a.level || 1) - target), db = Math.abs((b.level || 1) - target);
      if (da !== db) return da - db;
      return (a.level || 1) - (b.level || 1);
    });
  }

  // 根据历史记录给一个起始难度
  function suggestStart(topicId) {
    var rows = read().filter(function (r) { return !topicId || r.topicId === topicId; });
    if (!rows.length) return 1;
    var acc = rows.filter(function (r) { return r.ok; }).length / rows.length;
    return acc >= 0.8 ? 3 : acc >= 0.6 ? 2 : 1;
  }

  return {
    check: check,
    nextTarget: nextTarget,
    orderByLevel: orderByLevel,
    suggestStart: suggestStart,
    checkProgram: checkProgram,
    record: record,
    stats: stats,
    reset: reset,
    norm: norm,
    read: read
  };
});
