// 체크 상태와 메모는 이 브라우저의 localStorage에만 저장됩니다. 서버로 보내지 않습니다.
// 키 모양: agents_study:w1:ls1 (레슨), :pr1 (실습 단계), :ck1 (알아야 할 것), Azure 과정은 agents_study:a1:st1 (설정 단계)도 있음.
// 파트 이름: 시작 s0, 평가 w1~w6, Azure a1~a6, 만들기 m1 g1 e1~e5, 운영 sec f1 f2, FDE fde. 순서를 바꿔도 이름은 그대로라 체크가 남습니다.
(function () {
  var PREFIX = "agents_study:";
  var GROUPS = ["ls", "st", "pr", "ck"];
  function get(k) { try { return localStorage.getItem(PREFIX + k); } catch (e) { return null; } }
  function set(k, v) { try { localStorage.setItem(PREFIX + k, v); } catch (e) {} }
  function del(k) { try { localStorage.removeItem(PREFIX + k); } catch (e) {} }

  function countDone(week, group, total) {
    var d = 0;
    for (var i = 1; i <= total; i++) if (get(week + ":" + group + i) === "1") d++;
    return d;
  }
  function totalsOf(el) {
    var t = {};
    GROUPS.forEach(function (g) { t[g] = parseInt(el.getAttribute("data-" + g), 10) || 0; });
    return t;
  }
  function weekStats(week, totals) {
    var s = { done: 0, total: 0 };
    GROUPS.forEach(function (g) {
      var d = countDone(week, g, totals[g] || 0);
      s[g] = { done: d, total: totals[g] || 0 };
      s.done += d; s.total += totals[g] || 0;
    });
    s.pct = s.total ? Math.round((s.done / s.total) * 100) : 0;
    return s;
  }
  function paint(el, done, total) {
    var fill = el.querySelector(".bar > i");
    var num = el.querySelector("[data-num]");
    var pct = total ? Math.round((done / total) * 100) : 0;
    if (fill) fill.style.width = pct + "%";
    if (num) num.textContent = done + " / " + total + (el.hasAttribute("data-pct") ? " (" + pct + "%)" : "");
  }

  // 위 메뉴: 다 끝낸 주 표시
  function markNav() {
    document.querySelectorAll(".weeknav a[data-week]").forEach(function (a) {
      var s = weekStats(a.getAttribute("data-week"), totalsOf(a));
      a.classList.toggle("done", s.total > 0 && s.done === s.total);
      a.title = s.done + " / " + s.total;
    });
  }

  // 이 주의 진행률 (레슨, 실습, 확인)
  var page = document.body.getAttribute("data-week");
  function refreshWeek() {
    if (page) {
      var totals = {};
      GROUPS.forEach(function (g) {
        totals[g] = document.querySelectorAll('input[data-key^="' + page + ":" + g + '"]').length;
      });
      var s = weekStats(page, totals);
      GROUPS.forEach(function (g) {
        document.querySelectorAll('[data-progress="' + g + '"]').forEach(function (el) { paint(el, s[g].done, s[g].total); });
        document.querySelectorAll('[data-step="' + g + '"]').forEach(function (el) {
          el.classList.toggle("done", s[g].total > 0 && s[g].done === s[g].total);
          var n = el.querySelector("[data-num]");
          if (n) n.textContent = s[g].done + "/" + s[g].total;
        });
      });
      document.querySelectorAll("[data-progress=week]").forEach(function (el) { paint(el, s.done, s.total); });
    }
    markNav();
  }

  // 저장되는 체크박스 (data-key)
  document.querySelectorAll("input[type=checkbox][data-key]").forEach(function (box) {
    var key = box.getAttribute("data-key");
    var card = box.closest("[data-done-card]");
    box.checked = get(key) === "1";
    if (card) card.classList.toggle("is-done", box.checked);
    box.addEventListener("change", function () {
      if (box.checked) set(key, "1"); else del(key);
      if (card) card.classList.toggle("is-done", box.checked);
      refreshWeek();
    });
  });
  refreshWeek();

  // 첫 페이지 주차 카드와 전체 진행률
  var od = 0, ot = 0;
  document.querySelectorAll("[data-weekcard]").forEach(function (card) {
    var s = weekStats(card.getAttribute("data-weekcard"), totalsOf(card));
    paint(card, s.done, s.total);
    GROUPS.forEach(function (g) {
      var el = card.querySelector('[data-mini="' + g + '"]');
      if (el) el.textContent = s[g].done + "/" + s[g].total;
    });
    od += s.done; ot += s.total;
  });
  // 학습 지도의 과정 카드: 여러 파트를 합쳐서
  var cd = 0, ct = 0;
  document.querySelectorAll("[data-course]").forEach(function (card) {
    var parts = {}; try { parts = JSON.parse(card.getAttribute("data-course")); } catch (e) {}
    var d = 0, t = 0;
    Object.keys(parts).forEach(function (w) { var s = weekStats(w, parts[w]); d += s.done; t += s.total; });
    paint(card, d, t); cd += d; ct += t;
  });
  var overall = document.querySelector("[data-overall]");
  if (overall) { if (ot) paint(overall, od, ot); else paint(overall, cd, ct); }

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

  // 확인 문제: 펼친 문제 기억
  document.querySelectorAll("[data-quiz]").forEach(function (wk) {
    wk.querySelectorAll("details").forEach(function (d, i) {
      var key = wk.getAttribute("data-quiz") + ":q" + (i + 1);
      d.addEventListener("toggle", function () { if (d.open) set(key, "1"); });
    });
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

  // 좁은 화면에서 지금 페이지 단추가 보이게 메뉴를 옮긴다
  document.querySelectorAll(".weeknav").forEach(function (n) {
    var on = n.querySelector("a.on");
    if (on) n.scrollLeft = Math.max(0, on.offsetLeft - n.offsetLeft - (n.clientWidth - on.offsetWidth) / 2);
  });

  // 진행 초기화
  document.querySelectorAll("[data-reset]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      var scope = btn.getAttribute("data-reset");
      var msg = {
        all: "평가·tracing 과정의 체크와 메모, 실습실 기록을 모두 지울까요? 다른 과정 기록은 남습니다.",
        azure: "Azure 과정의 체크와 메모를 모두 지울까요? 다른 과정 기록은 남습니다.",
        agent: "만들기 과정(MCP, LangGraph, E1~E5)의 체크와 메모를 모두 지울까요? 다른 과정 기록은 남습니다.",
        ops: "운영 과정(보안, FastAPI, Docker)의 체크와 메모를 모두 지울까요? 다른 과정 기록은 남습니다."
      }[scope] || (/^a\d$/.test(scope) ? "이 파트의 체크(레슨·설정·실습·확인)를 지울까요? 메모는 남습니다." : /^w\d$/.test(scope) ? "이 주의 체크(레슨·실습·확인)를 지울까요? 메모는 남습니다." : "이 파트의 체크(레슨·실습·확인)를 지울까요? 메모는 남습니다.");
      if (!window.confirm(msg)) return;
      try {
        Object.keys(localStorage).forEach(function (k) {
          if (k.indexOf(PREFIX) !== 0) return;
          var rest = k.slice(PREFIX.length);
          var course = /^(a\d|azure):/.test(rest) ? "azure" : /^(e\d|m1|g1|agent):/.test(rest) ? "agent" : /^(sec|f\d|ops):/.test(rest) ? "ops" : /^(fde|s0):/.test(rest) ? "other" : "all";
          if (scope === "all" || scope === "azure" || scope === "agent" || scope === "ops") {
            if (course === scope) localStorage.removeItem(k);
            return;
          }
          GROUPS.forEach(function (g) { if (rest.indexOf(scope + ":" + g) === 0) localStorage.removeItem(k); });
        });
      } catch (e) {}
      location.reload();
    });
  });
})();
