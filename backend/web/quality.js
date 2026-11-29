(function () {
  "use strict";
  var $ = function (id) { return document.getElementById(id); };
  var api = "/agent/api";
  var userId = localStorage.getItem("xl_quality_user") || (crypto.randomUUID ? crypto.randomUUID() : String(Date.now()));
  localStorage.setItem("xl_quality_user", userId);
  var fields = ["question", "knowledge", "standard", "accuracy", "points", "example", "causal"];
  var labels = {accuracy: "准确性", completeness: "完整性", specificity: "具体性", causality: "因果性"};

  async function request(path, options) {
    var response = await fetch(api + path, options);
    if (response.status === 401) throw new Error("请先返回首页登录，再使用 AI 评分。")
    var data = await response.json().catch(function () { return {}; });
    if (!response.ok) throw new Error(data.error || "请求失败（" + response.status + "）");
    return data;
  }
  function post(path, data) {
    return request(path, {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(data)});
  }
  function text(tag, value, cls) {
    var node = document.createElement(tag);
    if (cls) node.className = cls;
    node.textContent = value;
    return node;
  }
  function rubricBody() {
    return {
      user_id: userId, question: $("question").value.trim(), knowledge: $("knowledge").value.trim(),
      standard_answer: $("standard").value.trim(), accuracy_focus: $("accuracy").value.trim(),
      key_points: $("points").value.split(/\r?\n/).map(function (s) { return s.trim(); }).filter(Boolean),
      example_requirement: $("example").value.trim(), causal_requirement: $("causal").value.trim()
    };
  }
  function fillRubric(item) {
    $("question").value = item.question;
    $("knowledge").value = item.knowledge;
    $("standard").value = item.standard_answer;
    $("accuracy").value = item.accuracy_focus;
    $("points").value = item.key_points.join("\n");
    $("example").value = item.example_requirement;
    $("causal").value = item.causal_requirement;
  }
  async function loadRubrics(selectedId) {
    var list = (await request("/rubrics?user_id=" + encodeURIComponent(userId))).rubrics;
    $("rubricSelect").replaceChildren(new Option("新建评分依据", ""));
    list.forEach(function (item) { $("rubricSelect").add(new Option(item.knowledge + " · " + item.question.slice(0, 32), item.id)); });
    if (selectedId) $("rubricSelect").value = String(selectedId);
    return list;
  }
  function line(label, value) {
    var row = text("div", "", "detail");
    row.append(text("b", label), text("p", value || "无"));
    return row;
  }
  function showResult(record) {
    var score = record.scoring, diagnosis = record.diagnosis, feedback = record.feedback;
    var source = record.source === "local" ? "本地规则" : "模型";
    $("result").hidden = $("evidenceBox").hidden = $("feedbackBox").hidden = false;
    $("total").textContent = score.total;
    $("status").textContent = source + "判断：" + diagnosis.status;
    $("dimensions").replaceChildren();
    ["accuracy", "completeness", "specificity", "causality"].forEach(function (key) {
      var item = score.dimensions[key], card = text("div", "", "dimension"), head = text("div", "", "head");
      head.append(text("span", labels[key]), text("span", item.score + "/2", "num"));
      card.append(head, text("p", item.evidence));
      if (key === "completeness") item.coverage.forEach(function (point) {
        card.append(text("div", (point.level === 2 ? "已覆盖" : "待补充") + " · " + point.point + "（" + point.level + "/2）", "point"));
      });
      $("dimensions").append(card);
    });
    $("evidence").replaceChildren(line("正确性判断", diagnosis.reason));
    if (diagnosis.primary) $("evidence").append(line("主要错因 · " + diagnosis.primary.type, diagnosis.primary.evidence));
    if (diagnosis.secondary) $("evidence").append(line("次要错因 · " + diagnosis.secondary.type, diagnosis.secondary.evidence));
    $("advice").textContent = feedback.advice;
    $("followup").textContent = feedback.followup || "本题已达到要求，可以继续学习下一题。";
  }
  async function loadHistory() {
    var id = $("rubricSelect").value;
    $("history").replaceChildren();
    if (!id) { $("historyHint").textContent = "选择一道已保存的题目查看该知识点的历次得分。"; return; }
    var records = (await request("/history/knowledge?user_id=" + encodeURIComponent(userId) + "&knowledge=" + encodeURIComponent($("knowledge").value))).history;
    $("historyHint").textContent = records.length ? "同一知识点的得分变化（最新在上）" : "这个知识点还没有评分记录。";
    records.slice().reverse().forEach(function (record) {
      var row = text("div", "", "history-row");
      var date = new Date(record.created_at * 1000).toLocaleString("zh-CN");
      row.append(text("b", date + " · " + record.scoring.total + "/8"));
      row.append(text("div", record.question, "small"));
      row.append(text("div", "准确 " + record.scoring.dimensions.accuracy.score + " · 完整 " + record.scoring.dimensions.completeness.score + " · 具体 " + record.scoring.dimensions.specificity.score + " · 因果 " + record.scoring.dimensions.causality.score));
      var bar = text("div", "", "bar"), fill = document.createElement("i");
      fill.style.width = (record.scoring.total / 8 * 100) + "%"; bar.append(fill); row.append(bar);
      $("history").append(row);
    });
  }

  $("sample").addEventListener("click", function () {
    $("rubricSelect").value = "";
    fillRubric({
      question: "什么是 C 语言指针？请解释作用，并用代码举例说明如何访问对象。",
      knowledge: "C语言基础 · 指针",
      standard_answer: "指针变量是一种变量，保存对象的地址；通过解引用 *p 可访问该地址对应的对象。例如 int a=3; int *p=&a; 此时 p 存储 a 的地址，*p 的值为 3。",
      accuracy_focus: "区分指针变量、地址和解引用结果；不能说 p 直接存储 a 的值。",
      key_points: ["指针变量是一种变量", "指针变量保存对象的地址", "通过解引用访问指向的对象"],
      example_requirement: "用代码展示地址存储和解引用，并说明运行结果",
      causal_requirement: "说明保存地址如何使解引用访问对应对象"
    });
    $("answer").value = "指针就是地址，它能存 a 的地址。";
  });
  fields.forEach(function (id) { $(id).addEventListener("input", function () { $("rubricSelect").value = ""; }); });
  $("rubricSelect").addEventListener("change", async function () {
    $("error").textContent = "";
    if (!this.value) { fields.forEach(function (id) { $(id).value = ""; }); $("result").hidden = $("evidenceBox").hidden = $("feedbackBox").hidden = true; await loadHistory(); return; }
    try {
      var list = await loadRubrics(this.value), chosen = list.find(function (item) { return String(item.id) === $("rubricSelect").value; });
      if (chosen) fillRubric(chosen);
      await loadHistory();
    } catch (error) { $("error").textContent = error.message; }
  });
  $("saveRubric").addEventListener("click", async function () {
    this.disabled = true; $("error").textContent = "";
    try {
      var saved = await post("/rubrics", rubricBody());
      await loadRubrics(saved.id); await loadHistory();
    } catch (error) { $("error").textContent = "保存失败：" + error.message; }
    finally { this.disabled = false; }
  });
  $("assess").addEventListener("click", async function () {
    if (!$("rubricSelect").value) { $("error").textContent = "请先保存并选中这道题的评分依据。"; return; }
    if (!$("answer").value.trim()) { $("error").textContent = "请填写学生回答。"; return; }
    this.disabled = true; $("error").textContent = "";
    try {
      var result = await post("/assess", {user_id: userId, rubric_id: Number($("rubricSelect").value), student_answer: $("answer").value.trim()});
      showResult(result); await loadHistory();
    } catch (error) { $("error").textContent = "评价失败：" + error.message; }
    finally { this.disabled = false; }
  });
  loadRubrics().catch(function (error) { $("error").textContent = "题目加载失败：" + error.message; });
})();
