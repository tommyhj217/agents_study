// 체크 상태와 메모는 이 브라우저의 localStorage에만 저장됩니다. 서버로 보내지 않습니다.
(function () {
  var PREFIX = "agents_study:";
  function get(k) { try { return localStorage.getItem(PREFIX + k); } catch (e) { return null; } }
  function set(k, v) { try { localStorage.setItem(PREFIX + k, v); } catch (e) {} }
  function del(k) { try { localStorage.removeItem(PREFIX + k); } catch (e) {} }

  // 주차별 진행률: 체크 항목 수 / 전체
  function weekStats(week, total) {
    var done = 0;
    for (var i = 1; i <= total; i++) {
      if (get(week + ":ck" + i) === "1") done++;
    }
    return { done: done, total: total, pct: total ? Math.round((done / total) * 100) : 0 };
  }

  function paintBar(el, s) {
    var fill = el.querySelector(".bar > i");
    var num = el.querySelector("[data-num]");
    if (fill) fill.style.width = s.pct + "%";
    if (num) num.textContent = s.done + " / " + s.total + " (" + s.pct + "%)";
  }

  // 체크리스트
  var lists = document.querySelectorAll("[data-checklist]");
  lists.forEach(function (list) {
    var week = list.getAttribute("data-checklist");
    var boxes = list.querySelectorAll("input[type=checkbox]");
    var head = document.querySelector('[data-progress="' + week + '"]');
    function refresh() {
      var s = weekStats(week, boxes.length);
      if (head) paintBar(head, s);
      markNav();
    }
    boxes.forEach(function (box, idx) {
      var key = week + ":ck" + (idx + 1);
      box.checked = get(key) === "1";
      box.addEventListener("change", function () {
        if (box.checked) set(key, "1"); else del(key);
        refresh();
      });
    });
    refresh();
  });

  // 첫 페이지 주차 카드
  document.querySelectorAll("[data-weekcard]").forEach(function (card) {
    var week = card.getAttribute("data-weekcard");
    var total = parseInt(card.getAttribute("data-total"), 10) || 0;
    paintBar(card, weekStats(week, total));
  });

  // 전체 진행률
  var overall = document.querySelector("[data-overall]");
  if (overall) {
    var d = 0, t = 0;
    document.querySelectorAll("[data-weekcard]").forEach(function (card) {
      var s = weekStats(card.getAttribute("data-weekcard"), parseInt(card.getAttribute("data-total"), 10) || 0);
      d += s.done; t += s.total;
    });
    paintBar(overall, { done: d, total: t, pct: t ? Math.round((d / t) * 100) : 0 });
  }

  // 위 메뉴에서 다 끝낸 주 표시
  function markNav() {
    document.querySelectorAll(".weeknav a[data-week]").forEach(function (a) {
      var s = weekStats(a.getAttribute("data-week"), parseInt(a.getAttribute("data-total"), 10) || 0);
      a.classList.toggle("done", s.total > 0 && s.done === s.total);
      a.title = s.done + " / " + s.total;
    });
  }
  markNav();

  // 메모
  document.querySelectorAll("textarea[data-note]").forEach(function (ta) {
    var key = ta.getAttribute("data-note") + ":note";
    var label = document.querySelector('[data-saved="' + ta.getAttribute("data-note") + '"]');
    ta.value = get(key) || "";
    var timer;
    ta.addEventListener("input", function () {
      clearTimeout(timer);
      timer = setTimeout(function () {
        set(key, ta.value);
        if (label) label.textContent = "저장됨 " + new Date().toLocaleTimeString("ko-KR", { hour: "2-digit", minute: "2-digit" });
      }, 400);
    });
  });

  // 확인 문제: 펼친 문제 수 기억 (스스로 답해 본 뒤 펼치기)
  document.querySelectorAll(".quiz details").forEach(function (d, i) {
    var wk = d.closest("[data-quiz]");
    if (!wk) return;
    var key = wk.getAttribute("data-quiz") + ":q" + (i + 1);
    d.addEventListener("toggle", function () { if (d.open) set(key, "1"); });
  });

  // 코드 복사
  document.querySelectorAll(".codebox").forEach(function (box) {
    var btn = box.querySelector(".copy");
    var code = box.querySelector("code");
    if (!btn || !code) return;
    btn.addEventListener("click", function () {
      var txt = code.innerText;
      function ok() { btn.textContent = "복사됨"; setTimeout(function () { btn.textContent = "복사"; }, 1500); }
      if (navigator.clipboard) navigator.clipboard.writeText(txt).then(ok, function () {});
      else {
        var r = document.createRange(); r.selectNodeContents(code);
        var sel = window.getSelection(); sel.removeAllRanges(); sel.addRange(r);
        try { document.execCommand("copy"); ok(); } catch (e) {}
        sel.removeAllRanges();
      }
    });
  });

  // 진행 초기화
  document.querySelectorAll("[data-reset]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      var scope = btn.getAttribute("data-reset");
      if (!window.confirm(scope === "all" ? "모든 주차의 체크와 메모를 지울까요?" : "이 주의 체크를 지울까요?")) return;
      try {
        Object.keys(localStorage).forEach(function (k) {
          if (k.indexOf(PREFIX) !== 0) return;
          if (scope === "all" || k.indexOf(PREFIX + scope + ":ck") === 0) localStorage.removeItem(k);
        });
      } catch (e) {}
      location.reload();
    });
  });
})();
