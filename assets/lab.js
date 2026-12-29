// 1주 실습실: 메모(open coding)와 범주 고르기(axial coding). 이 브라우저의 localStorage에만 저장됩니다.
(function () {
  var P = "agents_study:w1lab:";
  function get(k) { try { return localStorage.getItem(P + k); } catch (e) { return null; } }
  function set(k, v) { try { localStorage.setItem(P + k, v); } catch (e) {} }

  var catInputs = document.querySelectorAll("input[data-cat]");
  var selects = document.querySelectorAll("select[data-trace]");
  var notes = document.querySelectorAll("textarea[data-trace]");

  function cats() {
    var out = [];
    catInputs.forEach(function (inp) { var v = inp.value.trim(); if (v && out.indexOf(v) < 0) out.push(v); });
    return out;
  }
  function fillSelects() {
    var list = ["정상"].concat(cats().filter(function (c) { return c !== "정상"; }));
    selects.forEach(function (sel) {
      var cur = get("cat:" + sel.getAttribute("data-trace")) || "";
      sel.innerHTML = "";
      var o0 = document.createElement("option"); o0.value = ""; o0.textContent = "범주 고르기"; sel.appendChild(o0);
      list.forEach(function (c) { var o = document.createElement("option"); o.value = c; o.textContent = c; sel.appendChild(o); });
      if (cur && list.indexOf(cur) < 0) { var ox = document.createElement("option"); ox.value = cur; ox.textContent = cur + " (지운 범주)"; sel.appendChild(ox); }
      sel.value = cur;
    });
  }
  function tally() {
    var counts = {}, noted = 0, picked = 0;
    selects.forEach(function (sel) { if (sel.value) { picked++; counts[sel.value] = (counts[sel.value] || 0) + 1; } });
    notes.forEach(function (ta) { if (ta.value.trim()) noted++; });
    var box = document.getElementById("tally");
    var rows = Object.keys(counts).sort(function (a, b) { return counts[b] - counts[a]; });
    var max = rows.length ? counts[rows[0]] : 1;
    box.innerHTML = rows.length ? rows.map(function (c) {
      return '<div class="tally-row"><span class="tally-name"></span><span class="tally-bar"><i style="width:' + Math.round(counts[c] / max * 100) + '%"></i></span><b>' + counts[c] + '</b></div>';
    }).join("") : '<p class="muted small" style="margin:0">아직 고른 범주가 없어요.</p>';
    box.querySelectorAll(".tally-name").forEach(function (el, i) { el.textContent = rows[i]; });
    document.getElementById("noted").textContent = noted;
    document.getElementById("picked").textContent = picked;
    document.querySelectorAll("[data-trace-card]").forEach(function (card) {
      var id = card.getAttribute("data-trace-card");
      var has = (get("note:" + id) || "").trim() && get("cat:" + id);
      card.classList.toggle("is-done", !!has);
    });
  }

  var saved = [];
  try { saved = JSON.parse(get("cats") || "[]"); } catch (e) { saved = []; }
  catInputs.forEach(function (inp, i) {
    inp.value = saved[i] || "";
    inp.addEventListener("input", function () {
      var vals = []; catInputs.forEach(function (x) { vals.push(x.value); });
      set("cats", JSON.stringify(vals)); fillSelects(); tally();
    });
  });
  notes.forEach(function (ta) {
    var id = ta.getAttribute("data-trace");
    ta.value = get("note:" + id) || "";
    var t;
    ta.addEventListener("input", function () { clearTimeout(t); t = setTimeout(function () { set("note:" + id, ta.value); tally(); }, 300); });
  });
  fillSelects();
  selects.forEach(function (sel) {
    sel.addEventListener("change", function () { set("cat:" + sel.getAttribute("data-trace"), sel.value); tally(); });
  });
  tally();

  document.getElementById("export").addEventListener("click", function () {
    function q(s) { return '"' + String(s || "").replace(/"/g, '""') + '"'; }
    var lines = ["id,category,note"];
    selects.forEach(function (sel) {
      var id = sel.getAttribute("data-trace");
      lines.push([id, q(sel.value), q(get("note:" + id))].join(","));
    });
    var blob = new Blob(["\ufeff" + lines.join("\n")], { type: "text/csv;charset=utf-8" });
    var a = document.createElement("a");
    a.href = URL.createObjectURL(blob); a.download = "my_labels.csv";
    document.body.appendChild(a); a.click(); a.remove();
  });
})();
(function () {
  var btn = document.getElementById("clearlab");
  if (!btn) return;
  btn.addEventListener("click", function () {
    if (!window.confirm("실습실의 메모와 범주를 모두 지울까요?")) return;
    try { Object.keys(localStorage).forEach(function (k) { if (k.indexOf("agents_study:w1lab:") === 0) localStorage.removeItem(k); }); } catch (e) {}
    location.reload();
  });
})();
