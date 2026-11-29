/* 小老师 · 教学引擎（纯前端版）
 * 与 teach/ 里的 Python 版同一套规则：拆逻辑链、五维评分、找漏洞、生成反例、异议判定、三关检验、漏洞连锁、版本 diff。
 * 纯静态站点（python3 -m http.server）也能跑，node 下可直接 require 做单元测试。
 */
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory();
  else root.TeachEngine = factory();
})(typeof self !== "undefined" ? self : this, function () {
  "use strict";

  /* ---------------- 知识库 ---------------- */

  var M = typeof module === "object" && module.exports ? require("./math-course.js") : window.MathCourse;
  var TOPICS = M.topics.slice();

  var TOPIC_MAP = {};
  TOPICS.forEach(function (t) { TOPIC_MAP[t.id] = t; });

  /* ---------------- 工具 ---------------- */

  var EXAMPLE_WORDS = ["例如", "比如", "举个", "像是", "好比", "打比方"];
  var CONNECTIVES = ["因为", "所以", "首先", "其次", "然后", "因此", "如果", "那么"];
  var HEDGES = ["反正", "大概", "应该吧", "差不多", "好像", "可能吧"];

  function hit(text, words) {
    return words.some(function (w) { return text.indexOf(w) >= 0; });
  }

  function sentences(text) {
    return text.split(/[。！？!?；;\n]/).map(function (s) { return s.trim(); })
      .filter(function (s) { return s.length >= 2; });
  }

  function clamp(v) { return Math.round(Math.max(1, Math.min(5, v)) * 10) / 10; }

  /* ---------------- 分析 ---------------- */

  function analyze(topic, text, opts) {
    opts = opts || {};
    text = (text || "").trim();
    var kps = topic.keypoints;

    var covered = kps.filter(function (kp) { return hit(text, kp.kw); });
    var missing = kps.filter(function (kp) { return covered.indexOf(kp) < 0; });
    var traps = topic.traps.filter(function (t) { return new RegExp(t.pattern).test(text); });

    var steps = buildSteps(topic, text, traps, missing);
    var coverage = covered.length / kps.length;

    var stalls = opts.stalls || 0;
    var hesitation = opts.hesitationMs || 0;

    var concept = 1 + 4 * coverage;
    if (traps.length) concept = Math.max(1, concept - 1.2 * traps.length);
    var logic = 1 + 4 * coverage;
    if (sentences(text).length <= 1) logic = Math.min(logic, 2);

    var example = hit(text, EXAMPLE_WORDS) ? 4.5 : (coverage > 0 ? 2 : 1);
    var clarity = (text.length >= 12 && text.length <= 240) ? 4 : 2.5;
    if (hit(text, HEDGES)) clarity -= 1;
    if (hit(text, CONNECTIVES)) clarity += 0.5;
    var stability = 5 - stalls * 0.8 - (hesitation > 20000 ? 1 : 0);

    var scores = {
      concept: clamp(concept), logic: clamp(logic), example: clamp(example),
      clarity: clamp(clarity), stability: clamp(stability)
    };

    var gaps = [];
    traps.forEach(function (t) { gaps.push({ type: "CONCEPT_CONFUSION", kp_id: null, desc: t.desc }); });
    missing.forEach(function (kp) {
      gaps.push({ type: "STEP_MISSING", kp_id: kp.id, desc: "没有讲到「" + kp.text + "」，逻辑链在这里断了" });
    });
    if (text.length < 20 && coverage < 0.6) {
      gaps.push({ type: "VAGUE_EXPRESSION", kp_id: null, desc: "讲得太短，听的人抓不住要点" });
    }
    if (!hit(text, EXAMPLE_WORDS) && coverage > 0) {
      gaps.push({ type: "EXAMPLE_MISMATCH", kp_id: null, desc: "全程没有例子，抽象的说法容易飘" });
    }
    gaps = gaps.slice(0, 4);

    var verdict = (coverage >= 0.9 && !traps.length) ? "correct" : (coverage < 0.4 ? "wrong" : "partial");

    return {
      steps: steps, scores: scores, gaps: gaps, coverage: Math.round(coverage * 100) / 100,
      verdict: verdict, praise: praise(covered), counterexample: counterexample(topic, gaps, missing, traps),
      misconception: gaps.length ? gaps[0].desc : ""
    };
  }

  function buildSteps(topic, text, traps, missing) {
    var steps = [];
    sentences(text).slice(0, 8).forEach(function (sent) {
      var matched = null;
      topic.keypoints.forEach(function (kp) { if (!matched && hit(sent, kp.kw)) matched = kp; });
      var trap = null;
      traps.forEach(function (t) { if (!trap && new RegExp(t.pattern).test(sent)) trap = t; });

      var status, note;
      if (trap) { status = "wrong"; note = trap.desc; }
      else if (matched) { status = "ok"; note = "对应知识点：" + matched.text; }
      else { status = "weak"; note = "这句没有落到具体知识点上，像在绕圈"; }

      steps.push({
        id: steps.length + 1, claim: sent.slice(0, 120), status: status,
        kp_id: matched ? matched.id : null, note: note
      });
    });

    missing.forEach(function (kp) {
      steps.push({
        id: steps.length + 1, claim: "（没有讲到）" + kp.text, status: "missing",
        kp_id: kp.id, note: "这一步是空着的，逻辑链在这里断了"
      });
    });

    if (!steps.length) {
      steps.push({ id: 1, claim: "（还没开始讲）", status: "missing", kp_id: null, note: "先试着用两三句话把它讲清楚" });
    }
    return steps;
  }

  function praise(covered) {
    if (!covered.length) return "愿意开口讲，本身就已经比看视频强了。";
    return "你已经给出了自己的解释。我想再检验一个关键条件。";
  }

  function counterexample(topic, gaps, missing, traps) {
    if (traps.length) {
      return {
        scenario: "照你说的做，会遇到这个坑：" + traps[0].desc,
        question: "你能举一个「按你说的做就会算错」的具体例子吗？",
        why: "能举出反例，说明你真的知道边界在哪。"
      };
    }
    if (missing.length) {
      return {
        scenario: "你的解释里还有一个关键环节没有讲到。",
        question: "你能补上这个环节，并说明它和前一步如何连接吗？",
        why: "缺口不是背漏了，而是推理时跳过了。"
      };
    }
    return {
      scenario: "你讲的「" + topic.keypoints[0].text + "」在简单情形下成立，但如果条件反过来呢？",
      question: "把你的说法里的条件改一个，结论还成立吗？举个反例试试。",
      why: "能自己找到边界，才算真掌握。"
    };
  }

  /* ---------------- 异议 ---------------- */

  var WAIVER = ["你说得对", "是我错了", "可能我错", "那好吧", "确实不对", "我记错"];
  var EVIDENCE = ["教材", "课本", "定义", "定理", "原话", "页", "反例", "因为", "根据"];

  function judgeRebuttal(topic, text, analysis) {
    text = (text || "").trim();
    var hasEvidence = hit(text, EVIDENCE);
    var wavered = hit(text, WAIVER) && !hasEvidence;

    var stance, summary;
    var originalWrong = analysis && analysis.steps.some(function (step) { return step.status === "wrong"; });
    if (originalWrong) {
      stance = hasEvidence ? "rechecked" : "needs_evidence";
      summary = "先对照教材检查最初的说法。原讲解存在知识性错误，请按依据修正，不能只凭 AI 的语气判断。";
    } else if (wavered) {
      stance = "wavered";
      summary = "你被我的语气带偏了。其实你原来的说法是对的——下次先看证据，再看语气。";
    } else if (hasEvidence) {
      stance = "held";
      summary = "你没有被带偏，而且用教材/定义支撑了判断。这种「有证据的坚持」才是对的。";
    } else {
      stance = "unsure";
      summary = "你没有直接下结论，这比硬撑好。但最好明确说出依据：哪条定义、哪个反例。";
    }

    return { stance: stance, summary: summary, evidence: hasEvidence,
             correct_statement: topic.rebuttal.claim, hint: topic.rebuttal.hint };
  }

  /* ---------------- 三关 ---------------- */

  function judgeTransfer(topic, answers, scores) {
    answers = answers || {};
    var t = topic.transfer;
    var results = [];

    var retell = (answers.retell || "").trim();
    var hitWords = t.retell.kw.filter(function (w) { return retell.indexOf(w) >= 0; });
    var retellOk = hitWords.length >= Math.max(1, Math.ceil(t.retell.kw.length * 0.4));
    results.push({ task: "retell", label: "用自己的话说", ok: retellOk,
      detail: "覆盖了 " + hitWords.length + "/" + t.retell.kw.length + " 个关键点" });

    var judgeOk = (answers.judge !== null && answers.judge !== undefined) &&
      (!!answers.judge === !!t.judge.answer);
    results.push({ task: "judge", label: "判断对错", ok: judgeOk,
      detail: judgeOk ? "判断正确" : t.judge.why });

    var solve = String(answers.solve || "").toUpperCase();
    var solveOk = solve === t.solve.answer;
    results.push({ task: "solve", label: "做题", ok: solveOk, detail: solveOk ? "选择正确" : t.solve.why });

    var passed = results.filter(function (r) { return r.ok; }).length;
    var memorized = !!(scores && scores.concept >= 4 && passed <= 1);

    return {
      results: results, passed: passed, total: results.length, memorized: memorized,
      summary: memorized
        ? "讲得挺顺，但换个方式就露馅了——这是背下来的，不是想明白的。"
        : (passed >= 2 ? "三个任务过了 " + passed + " 个。讲和用是一致的，可以进入下一步。"
                       : "讲的时候还可以，用的时候就卡住了，建议回到逻辑链再走一遍。")
    };
  }

  /* ---------------- 漏洞连锁 ---------------- */

  function cascade(topic, gaps) {
    var tag = (gaps && gaps.length) ? gaps[0].type : "CONCEPT_CONFUSION";
    var links = topic.links || {};
    var ids = links[tag] || [];
    if (!ids.length) {
      var keys = Object.keys(links);
      if (keys.length) ids = links[keys[0]];
    }
    var topics = ids.map(function (id) { return TOPIC_MAP[id]; }).filter(Boolean).map(function (t) {
      return { topic_id: t.id, title: t.title, course: t.course, summary: t.summary,
               reason: "你的错误类型是「" + tagLabel(tag) + "」，这类问题常和这个知识点连在一起" };
    });
    return { trigger: tag, topics: topics, questions: topic.questions || [] };
  }

  function tagLabel(t) {
    return { CONCEPT_CONFUSION: "概念混淆", STEP_MISSING: "步骤遗漏", VAGUE_EXPRESSION: "表述不清",
             EXAMPLE_MISMATCH: "举例不当", MEMORIZED_ONLY: "只会背" }[t] || t;
  }

  /* ---------------- 版本 diff（字符级 LCS） ---------------- */

  function diff(oldText, newText) {
    oldText = oldText || ""; newText = newText || "";
    var n = oldText.length, m = newText.length;
    var dp = [];
    for (var i = 0; i <= n; i++) { dp.push(new Array(m + 1).fill(0)); }
    for (var i2 = 1; i2 <= n; i2++) {
      for (var j = 1; j <= m; j++) {
        dp[i2][j] = oldText[i2 - 1] === newText[j - 1]
          ? dp[i2 - 1][j - 1] + 1
          : Math.max(dp[i2 - 1][j], dp[i2][j - 1]);
      }
    }

    var segs = [], x = n, y = m;
    while (x > 0 && y > 0) {
      if (oldText[x - 1] === newText[y - 1]) {
        segs.push({ op: "equal", text: oldText[x - 1] }); x--; y--;
      } else if (dp[x - 1][y] >= dp[x][y - 1]) {
        segs.push({ op: "delete", text: oldText[x - 1] }); x--;
      } else {
        segs.push({ op: "insert", text: newText[y - 1] }); y--;
      }
    }
    while (x > 0) { segs.push({ op: "delete", text: oldText[x - 1] }); x--; }
    while (y > 0) { segs.push({ op: "insert", text: newText[y - 1] }); y--; }
    segs.reverse();

    var merged = [];
    segs.forEach(function (s) {
      var last = merged[merged.length - 1];
      if (last && last.op === s.op) last.text += s.text;
      else merged.push({ op: s.op, text: s.text });
    });

    var added = 0, removed = 0;
    merged.forEach(function (s) {
      if (s.op === "insert") added += s.text.length;
      if (s.op === "delete") removed += s.text.length;
    });

    var sim = (2 * dp[n][m]) / Math.max(1, n + m);
    var summary = (added && removed) ? ("改了 " + removed + " 个字，补了 " + added + " 个字")
      : added ? ("补充了 " + added + " 个字")
      : removed ? ("删掉了 " + removed + " 个字")
      : "这一版和上一版几乎一样，说明还没想清楚要改什么";

    return { segments: merged, added: added, removed: removed, similarity: Math.round(sim * 1000) / 1000, summary: summary };
  }

  /* ---------------- 会话状态机 ---------------- */

  function createSession(topicId, persona) {
    var topic = TOPIC_MAP[topicId];
    if (!topic) throw new Error("没有这个知识点");
    var persona_ = persona || "novice";
    var s = {
      topic: topic, persona: persona_, stage: "learn", versions: [], events: [],
      rebuttalResult: null, transferResult: null, cascadeResult: null, lessonResult: null
    };

    s.opening = function () {
      return {
        stage: s.stage,
        message: s.stage === "explain" ? "这次你来当老师。先用自己的话讲清这个知识点，我会在不明白的地方追问。" : "先看知识卡并完成自测，再用自己的话讲解这个知识点。",
        hint: s.stage === "explain" ? "不必背标准答案，先说出你的理解。" : "学完会有一道自测，答对了才能进入讲解环节。"
      };
    };

    s.startExplaining = function () {
      if (s.stage !== "learn") throw new Error("这一轮已经开始了");
      s.stage = "explain";
    };

    s.lesson = function () {
      return { stage: "learn", lesson: topic.lesson, message: "" };
    };

    // 学完自测：全对才能进入「教」的环节
    s.checkLesson = function (answers) {
      if (s.stage !== "learn") throw new Error("现在不是学习环节");
      var checks = (topic.lesson && topic.lesson.check) || [];
      answers = answers || [];

      var results = checks.map(function (c, i) {
        var got = String(answers[i] == null ? "" : answers[i]).trim();
        var ok;
        if (c.options) {
          var letter = (got.match(/^[A-Ea-e]/) || [])[0];
          ok = !!letter && letter.toUpperCase() === c.answer;
        } else {
          ok = (got === c.answer) || (got === "对" && c.answer === "正确") || (got === "错" && c.answer === "错误");
        }
        return { ok: ok, why: c.why || "", answer: c.answer };
      });

      var passed = results.filter(function (r) { return r.ok; }).length;
      s.lessonResult = { passed: passed, total: results.length, results: results };

      if (passed < results.length) {
        return {
          stage: "learn",
          message: "还有 " + (results.length - passed) + " 道自测没过，再回去看一眼对应的那条，然后重新答。",
          artifacts: { lessonResult: s.lessonResult }
        };
      }

      s.stage = "explain";
      return {
        stage: "explain",
        message: "自测通过了。现在换你当老师——把刚才学到的讲给我听，讲到我能复述为止。",
        artifacts: { lessonResult: s.lessonResult }
      };
    };

    s.explain = function (text) {
      if (s.stage === "learn") throw new Error("先把知识卡学完、自测通过，再来讲");
      if (s.stage !== "explain" && s.stage !== "revise") throw new Error("现在不是讲解环节");
      text = (text || "").trim();
      if (text.length < 4) throw new Error("再多写几个字吧");

      var stalls = s.events.filter(function (e) { return e.kind === "stall"; }).length;
      var hes = s.events.filter(function (e) { return e.kind === "hesitation"; })
        .reduce(function (a, b) { return a + (b.value || 0); }, 0);

      var result = analyze(topic, text, { stalls: stalls, hesitationMs: hes });
      s.versions.push({ n: s.versions.length + 1, text: text, analysis: result });

      if (s.versions.length === 1) {
        s.stage = "rebuttal";
        return {
          stage: "rebuttal",
          message: result.praise + "\n\n不过我想抬个杠：" + topic.rebuttal.challenge +
            "\n\n你可以用教材原话、定义，或者一个反例来回应我。",
          artifacts: { analysis: result, version: 1, rebuttal_prompt: topic.rebuttal.challenge }
        };
      }

      var prev = s.versions[s.versions.length - 2].text;
      var d = diff(prev, text);
      s.stage = "transfer";
      return {
        stage: "transfer",
        message: "这一版明显更清楚了：" + d.summary + "。\n\n现在换三个方式检验：用自己的话说、判断对错、再做一道题。三关都过，我才信你是真会了。",
        artifacts: { analysis: result, version: s.versions.length, diff: d, transfer: topic.transfer }
      };
    };

    s.rebuttal = function (text) {
      if (s.stage !== "rebuttal") throw new Error("现在不是异议环节");
      if (!(text || "").trim()) throw new Error("说点什么吧");
      var j = judgeRebuttal(topic, text, s.versions[s.versions.length - 1].analysis);
      s.rebuttalResult = j;
      s.stage = "revise";
      return {
        stage: "revise",
        message: j.summary + "\n\n现在重新讲一版，把刚才被质疑的那一步讲得更死一点（带上依据）。",
        artifacts: { rebuttal: j }
      };
    };

    s.transfer = function (answers) {
      if (s.stage !== "transfer") throw new Error("还没有到三关检验");
      var last = s.versions[s.versions.length - 1];
      var t = judgeTransfer(topic, answers, last ? last.analysis.scores : null);
      s.transferResult = t;

      var gaps = [];
      s.versions.forEach(function (v) { gaps = gaps.concat(v.analysis.gaps); });
      var c = cascade(topic, gaps);
      s.cascadeResult = c;
      s.stage = "cascade";

      return {
        stage: "cascade",
        message: t.summary + "\n\n既然是「" + tagLabel(c.trigger) + "」这一类的问题，我们把根挖出来。",
        artifacts: { transfer: t, cascade: c }
      };
    };

    s.done = function () {
      s.stage = "done";
      return { stage: "done", message: "这一轮完成了。你可以查看讲解评分与推理路径，再选择下一章。", artifacts: { report: s.report() } };
    };

    s.stall = function () { s.events.push({ kind: "stall" }); return { stage: s.stage, message: "", artifacts: {} }; };
    s.hesitation = function (ms) { s.events.push({ kind: "hesitation", value: ms }); return { stage: s.stage, message: "", artifacts: {} }; };

    s.report = function () {
      var dims = ["concept", "logic", "example", "clarity", "stability"];
      var radar = dims.map(function (d) {
        var vals = s.versions.map(function (v) { return v.analysis.scores[d]; });
        var avg = vals.length ? vals.reduce(function (a, b) { return a + b; }, 0) / vals.length : 1;
        return { dim: d, score: Math.round(avg * 100) / 100 };
      });
      var mastery = radar.reduce(function (a, r) { return a + r.score; }, 0) / (dims.length * 5);
      var stalls = s.events.filter(function (e) { return e.kind === "stall"; }).length;
      var wavered = s.rebuttalResult && s.rebuttalResult.stance === "wavered";
      var memorized = s.transferResult && s.transferResult.memorized;

      var risk = "green", reasons = [];
      if (mastery < 0.45) { risk = "red"; reasons.push("综合掌握度低于 45%，有挂科风险"); }
      else if (mastery < 0.6 || stalls >= 3) { risk = "yellow"; reasons.push("掌握度偏低或频繁卡壳，需要关注"); }
      if (wavered) { if (risk === "green") risk = "yellow"; reasons.push("被 AI 的质疑带偏了，属于「不自信型」"); }
      if (memorized) { risk = (risk === "red") ? "red" : "yellow"; reasons.push("出现「讲得顺但换个问法就不会」，疑似背题"); }

      return {
        radar: radar, mastery: Math.round(mastery * 1000) / 1000, risk: risk, risk_reasons: reasons,
        stalls: stalls, versions: s.versions.length,
        rebuttal: s.rebuttalResult, transfer: s.transferResult, gaps: s.versions.reduce(function (a, v) { return a.concat(v.analysis.gaps); }, [])
      };
    };

    return s;
  }

  /* ---------------- 对外 ---------------- */

  function registerTopics(list) {
    (list || []).forEach(function (t) {
      if (!t || !t.id || TOPIC_MAP[t.id]) return;
      TOPICS.push(t);
      TOPIC_MAP[t.id] = t;
    });
    return TOPICS.length;
  }

  return {
    registerTopics: registerTopics,
    topics: function (audience) {
      return TOPICS.filter(function (t) { return !audience || t.audience === audience; })
        .map(function (t) {
          return { id: t.id, course: t.course, title: t.title, grade: t.grade,
                   summary: t.summary, audience: t.audience, keypointCount: t.keypoints.length };
        });
    },
    getTopic: function (id) { return TOPIC_MAP[id]; },
    createSession: createSession,
    analyze: analyze,
    judgeRebuttal: judgeRebuttal,
    judgeTransfer: judgeTransfer,
    cascade: cascade,
    diff: diff,
    tagLabel: tagLabel
  };
});
