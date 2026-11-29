/* 把 OCR 出来的文字，拆成「题干 + 选项 + 答案」
 * 规则解析，不依赖大模型：只认选择题/判断题/填空题的常见排版。
 */
(function (root) {
  "use strict";

  // OCR 常把中文之间的空格也识别出来，先去掉
  function despace(text) {
    var t = String(text || "");
    var out = [];
    for (var i = 0; i < t.length; i++) {
      var ch = t[i];
      if (ch === " ") {
        var prev = out[out.length - 1] || "";
        var next = t[i + 1] || "";
        if (/[\u4e00-\u9fa5]/.test(prev) && /[\u4e00-\u9fa5]/.test(next)) continue;
      }
      out.push(ch);
    }
    return out.join("").replace(/[ \t]{2,}/g, " ").replace(/\n{3,}/g, "\n\n").trim();
  }

  // 选项标记：A. / A、/ A．/ A) / A）/ （A）/ A：
  var MARK = /(?:^|[\s。；;:：\n])([A-H])\s*[.、．)）:：]\s*/g;

  function findMarkers(text) {
    var marks = [], m;
    MARK.lastIndex = 0;
    while ((m = MARK.exec(text))) {
      var idx = m.index + (m[0].length - m[0].replace(/^[\s。；;:：\n]/, "").length);
      marks.push({ key: m[1], start: idx, textStart: MARK.lastIndex });
    }
    return marks;
  }

  // 只保留从 A 开始、字母递增的那一串（避免把正文里的「A」误当选项）
  function pickSequence(marks) {
    var best = [];
    for (var i = 0; i < marks.length; i++) {
      if (marks[i].key !== "A") continue;
      var seq = [marks[i]];
      var expect = "B";
      for (var j = i + 1; j < marks.length; j++) {
        if (marks[j].key === expect) {
          seq.push(marks[j]);
          expect = String.fromCharCode(expect.charCodeAt(0) + 1);
        }
      }
      if (seq.length > best.length) best = seq;
    }
    return best.length >= 2 ? best : [];
  }

  function cleanOption(t) {
    return String(t || "")
      .replace(/\n+/g, " ")
      .replace(/\s{2,}/g, " ")
      .replace(/^[、,，.．:：\s]+/, "")
      .trim();
  }

  function parseAnswer(text) {
    var m = text.match(/(?:答案|参考答案|正确选项|【答案】)\s*[:：]?\s*([A-H])/i);
    return m ? m[1].toUpperCase() : null;
  }

  function parse(raw) {
    var text = despace(raw);
    var result = { ok: false, type: "unknown", stem: "", options: [], answer: null, warnings: [] };
    if (!text) { result.warnings.push("没有文字"); return result; }

    var marks = pickSequence(findMarkers(text));
    var answer = parseAnswer(text);

    if (marks.length >= 2) {
      result.type = "choice";
      result.stem = text.slice(0, marks[0].start).trim();

      for (var i = 0; i < marks.length; i++) {
        var end = i + 1 < marks.length ? marks[i + 1].start : text.length;
        var body = text.slice(marks[i].textStart, end);
        if (i === marks.length - 1) {
          // 最后一个选项里可能混着「答案：B」，切掉
          body = body.replace(/(?:答案|参考答案|正确选项)\s*[:：]?\s*[A-H]?.*$/i, "");
        }
        result.options.push({ key: marks[i].key, text: cleanOption(body) });
      }

      // 题干里如果有「（ ）」被算进选项，保留原样即可
      result.stem = result.stem.replace(/^\s*[\d一二三四五六七八九十]+[.、．)）]\s*/, "");
      result.answer = answer;
      result.ok = result.options.length >= 2 && result.stem.length >= 2;
      if (!result.ok) result.warnings.push("题干或选项不完整");
      if (!answer) result.warnings.push("没识别到答案，做题时会让你自己核对");
      return result;
    }

    // 判断题：出现「判断」「对错」「√」「×」，或以（ ）结尾的短句
    var isJudge = /判断|对错|是否正确|√|×/.test(text) || /[（(]\s*[）)]\s*$/.test(text);
    if (isJudge && text.length <= 120) {
      result.type = "judge";
      result.stem = text.replace(/答案.*$/i, "").trim();
      result.answer = answer || (/对|正确|√/.test((text.match(/答案\s*[:：]\s*(\S+)/) || [])[1] || "") ? "对" : null);
      result.ok = result.stem.length >= 4;
      if (!result.answer) result.warnings.push("没识别到答案，做题时会让你自己核对");
      return result;
    }

    // 没有中文、也没有题目符号的（比如纯数字），不当成题目
    var cjk = (text.match(/[\u4e00-\u9fa5]/g) || []).length;
    if (cjk < 4 && !/[？?（）()]/.test(text)) {
      result.warnings.push("没识别到题目文字");
      return result;
    }

    // 其余按填空/主观题处理：至少给一个题干
    if (text.length >= 4) {
      result.type = "fill";
      result.stem = text.replace(/答案.*$/i, "").trim();
      result.ok = true;
      result.warnings.push("没识别到选项，按填空/主观题处理");
    } else {
      result.warnings.push("文字太短，没法结构化");
    }
    return result;
  }

  /* 按题号（1. 2. 3.）切分多道题 */
  function splitNumbered(text) {
    var re = /(?:^|\n)\s*(\d{1,2})\s*[.、．)）]\s*/g;
    var marks = [], m;
    while ((m = re.exec(text))) {
      var raw = m[0];
      var lead = raw.length - raw.replace(/^[\s\n]/, "").length;
      marks.push({ no: parseInt(m[1], 10), start: m.index + lead, textStart: re.lastIndex });
    }
    if (marks.length < 2) return [];

    // 只接受「从 1 开始、连续递增」的最长序列
    var best = [];
    for (var i = 0; i < marks.length; i++) {
      if (marks[i].no !== 1) continue;
      var seq = [marks[i]];
      for (var j = i + 1; j < marks.length; j++) {
        if (marks[j].no === seq[seq.length - 1].no + 1) seq.push(marks[j]);
      }
      if (seq.length > best.length) best = seq;
    }
    if (best.length < 2) return [];

    return best;
  }

  function parseMany(raw) {
    var text = despace(raw);
    if (!text) return { count: 0, questions: [] };

    var marks = splitNumbered(text);
    if (!marks.length) {
      var one = parse(raw);
      return { count: one.ok ? 1 : 0, questions: one.ok ? [one] : [] };
    }

    var out = [];
    for (var i = 0; i < marks.length; i++) {
      var end = (i + 1 < marks.length) ? marks[i + 1].start : text.length;
      var seg = text.slice(marks[i].start, end).trim();
      if (seg.length < 6) continue;
      var q = parse(seg);
      if (!q.ok) continue;
      q.no = marks[i].no;
      out.push(q);
    }
    return { count: out.length, questions: out };
  }

  root.QParser = { parse: parse, parseMany: parseMany, despace: despace };
})(typeof window !== "undefined" ? window : global);
