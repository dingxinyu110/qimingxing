/* 知识点匹配：把 OCR 出来的文字，对上最可能的知识点
 * 打分 = 命中的关键词长度加权（越长越具体），再归一化成 0~1 的置信度
 */
(function (root) {
  "use strict";

  function normalize(t) {
    return String(t || "").replace(/\s+/g, "").replace(/[，。；：？！、,.!?;:（）()【】\[\]]/g, "");
  }

  function match(text, kb, limit) {
    var t = normalize(text);
    if (!t || !kb || !kb.length) return [];

    var scored = [];
    kb.forEach(function (item) {
      var score = 0, hits = [];
      (item.keywords || []).forEach(function (k) {
        // 兼容两种格式：字符串，或 {w, df}
        var word = (typeof k === "string") ? k : k.w;
        var dfv = (typeof k === "string") ? 1 : (k.df || 1);
        var kk = normalize(word);
        if (kk.length < 2) return;
        if (t.indexOf(kk) >= 0) {
          // 太常见的词（出现在 4 个以上知识点里）降权，避免「括号」这类词抢走判断
          var weight = Math.pow(kk.length, 1.5) * (dfv >= 4 ? 0.35 : 1);
          score += weight;
          hits.push(word);
        }
      });
      if (score > 0) scored.push({ item: item, score: score, hits: hits });
    });

    scored.sort(function (a, b) { return b.score - a.score; });
    var max = scored.length ? scored[0].score : 1;

    return scored.slice(0, limit || 3).map(function (x) {
      return {
        id: x.item.id,
        title: x.item.title,
        course: x.item.course,
        grade: x.item.grade,
        summary: x.item.summary,
        hits: x.hits,
        confidence: Math.round((x.score / max) * 100) / 100
      };
    });
  }

  root.KBMatcher = { match: match, normalize: normalize };
})(typeof window !== "undefined" ? window : global);
