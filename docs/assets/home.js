/* PickByGenRank home: search, domain tabs, verdict filters, category cards. */
(function () {
  "use strict";
  const PBG = window.PBG;
  const $ = function (sel) { return document.querySelector(sel); };

  const state = { index: null, domain: "all", filter: "all", sort: "curated", q: "" };
  const METER_COLOR = { unanimous: "#1b7f5a", leaning: "#c98a00", split: "#b42318" };

  function norm(s) { return String(s || "").toLowerCase().replace(/\s+/g, ""); }

  function counts() {
    const cs = state.index.categories;
    return {
      unanimous: cs.filter(function (c) { return c.verdict === "unanimous"; }).length,
      split: cs.filter(function (c) { return c.verdict === "split"; }).length,
      leaning: cs.filter(function (c) { return c.verdict === "leaning"; }).length,
      changed: cs.filter(function (c) { return c.top1Changed; }).length,
      risers: cs.filter(function (c) { return !!c.riser; }).length,
    };
  }

  function renderSummary() {
    const cs = state.index.categories;
    const n = counts();
    const el = $("#summary");
    el.innerHTML =
      '<div class="stat"><b>' + cs.length + '곳</b><span>이번 주 판독한 카테고리</span></div>' +
      '<div class="stat ok"><b>' + n.unanimous + '곳</b><span>사실상 만장일치 (합의 75+)</span></div>' +
      '<div class="stat split"><b>' + n.split + '곳</b><span>의견 분열 (합의 50 미만)</span></div>' +
      '<div class="stat"><b>' + n.changed + '곳</b><span>이번 주 1위가 바뀐 곳</span></div>';
  }

  function renderTabs() {
    const doms = state.index.domains;
    const el = $("#domainTabs");
    const total = state.index.categories.length;
    let html = '<button class="tab" role="tab" data-domain="all" aria-selected="' + (state.domain === "all") + '">전체 <small>' + total + "</small></button>";
    doms.forEach(function (d) {
      html += '<button class="tab" role="tab" data-domain="' + PBG.esc(d.id) + '" aria-selected="' + (state.domain === d.id) + '">' +
        '<span aria-hidden="true">' + PBG.esc(d.emoji) + "</span>" + PBG.esc(d.name) + " <small>" + d.count + "</small></button>";
    });
    el.innerHTML = html;
    el.querySelectorAll(".tab").forEach(function (b) {
      b.addEventListener("click", function () {
        state.domain = b.dataset.domain;
        el.querySelectorAll(".tab").forEach(function (x) { x.setAttribute("aria-selected", x === b ? "true" : "false"); });
        apply();
      });
    });
  }

  function renderFilters() {
    const chips = [
      { id: "all", label: "전체" },
      { id: "unanimous", label: "만장일치급" },
      { id: "split", label: "의견 분열" },
      { id: "moving", label: "순위 변동" },
    ];
    const el = $("#filterChips");
    el.innerHTML = chips.map(function (c) {
      return '<button type="button" class="chip" data-filter="' + c.id + '" aria-pressed="' + (state.filter === c.id) + '">' + c.label + "</button>";
    }).join("");
    el.querySelectorAll(".chip").forEach(function (b) {
      b.addEventListener("click", function () {
        state.filter = b.dataset.filter;
        el.querySelectorAll(".chip").forEach(function (x) { x.setAttribute("aria-pressed", x === b ? "true" : "false"); });
        apply();
      });
    });
  }

  function filtered() {
    const q = norm(state.q);
    const tokens = q ? q.split(/\s+/) : [];
    let list = state.index.categories.slice();
    if (q) {
      list = list.filter(function (c) {
        const hay = norm(c.search);
        return tokens.every(function (t) { return hay.indexOf(t) !== -1; });
      });
    } else if (state.domain !== "all") {
      list = list.filter(function (c) { return c.domain === state.domain; });
    }
    if (state.filter === "unanimous") list = list.filter(function (c) { return c.verdict === "unanimous"; });
    if (state.filter === "split") list = list.filter(function (c) { return c.verdict === "split"; });
    if (state.filter === "moving") list = list.filter(function (c) { return c.top1Changed || !!c.riser; });

    const bySort = {
      curated: function (a, b) { return a._i - b._i; },
      split: function (a, b) { return a.consensus - b.consensus; },
      unanimous: function (a, b) { return b.consensus - a.consensus; },
      moving: function (a, b) { return moveScore(b) - moveScore(a); },
    };
    list.sort(bySort[state.sort] || bySort.curated);
    return list;
  }

  function moveScore(c) {
    let s = c.top1Changed && c.top1 ? Math.abs(c.top1.delta || 0) * 2 : 0;
    if (c.riser) s += c.riser.delta;
    return s;
  }

  function cardHtml(c) {
    const v = PBG.verdictOf(c.verdict);
    const dom = state.index.domains.find(function (d) { return d.id === c.domain; }) || { name: c.domain, emoji: "" };
    const t1 = c.top1 || {};
    const ai = (c.aiFirst || []).map(function (a) {
      const pick = a.name ? PBG.esc(a.name) : "언급 없음";
      return '<div class="ai-mini-cell" style="--c:' + PBG.esc(a.color) + '" title="' + PBG.esc(a.label + " 1순위: " + (a.name || "상위 15개 브랜드 언급 없음")) + '">' +
        '<span class="who">' + PBG.esc(a.short || a.label) + "</span>" +
        '<span class="pick' + (a.name ? "" : " none") + '">' + pick + "</span></div>";
    }).join("");
    const top3 = (c.top3 || []).map(function (t) { return t.rank + "위 " + PBG.esc(t.name); }).join(" · ");
    let mover = "";
    if (c.riser) mover = '<span class="mover">▲ ' + PBG.esc(c.riser.name) + " " + c.riser.prev + "→" + c.riser.rank + "</span>";
    else if (c.top1Changed && t1.delta > 0) mover = '<span class="mover">1위 교체 ' + PBG.esc(t1.name) + " ▲" + t1.delta + "</span>";
    const sample = c.lowSample ? ' <span class="tag minor" title="최근 4주 답변이 12개 미만">표본 적음</span>' : "";
    return '<a class="card" href="category.html?key=' + encodeURIComponent(c.key) + '" aria-label="' +
      PBG.esc(c.name + " — " + v.label + ", 합의 지수 " + c.consensus + ", 1위 " + (t1.name || "-") + ". 자세히 보기") + '">' +
      '<div class="card-top">' +
        '<span class="dom-tag"><i aria-hidden="true">' + PBG.esc(dom.emoji) + "</i>" + PBG.esc(dom.name) + "</span>" +
        PBG.pill(c.verdict, v.label) +
      "</div>" +
      "<h3>" + PBG.esc(c.name) + sample + "</h3>" +
      '<div class="winner"><span class="label">1위</span><strong>' + PBG.esc(t1.name || "-") + "</strong>" + PBG.deltaChip(t1.delta, t1.isNew) + "</div>" +
      '<div class="consensus">' +
        '<div class="meter" style="--v:' + c.consensus + ';--c:' + METER_COLOR[c.verdict] + '" role="img" aria-label="합의 지수 100점 만점에 ' + c.consensus + '점"><i></i></div>' +
        '<span class="meter-label">합의 <b>' + c.consensus + '</b><small>/100</small></span>' +
      "</div>" +
      '<div class="ai-mini" aria-label="6개 AI가 각자 1순위로 꼽은 브랜드">' + ai + "</div>" +
      '<div class="card-foot"><span class="rest">' + top3 + "</span>" + mover + '<span class="card-cta">판독 보기 →</span></div>' +
      "</a>";
  }

  function apply() {
    const list = filtered();
    const cards = $("#cards");
    const info = $("#resultInfo");
    const total = state.index.categories.length;
    cards.setAttribute("aria-busy", "false");
    if (state.q) {
      info.textContent = "‘" + state.q.trim() + "’ 검색 결과 " + list.length + "곳";
    } else {
      info.textContent = list.length === total ? "전체 " + total + "곳" : total + "곳 중 " + list.length + "곳";
    }
    if (!list.length) {
      cards.innerHTML = '<div class="notice" style="grid-column:1/-1"><strong>검색 결과가 없어요</strong>' +
        "<span>‘" + PBG.esc(state.q.trim() || "이 조건") + "’와 맞는 카테고리나 브랜드가 없습니다. ‘장난감’, ‘학원’, ‘분유’처럼 짧게 입력해 보세요.</span>" +
        '<div><button class="btn ghost" type="button" id="resetAll">전체 판독 보기</button></div></div>';
      const r = $("#resetAll");
      if (r) r.addEventListener("click", resetAll);
      return;
    }
    cards.innerHTML = list.map(cardHtml).join("");
  }

  function resetAll() {
    state.q = ""; state.filter = "all"; state.domain = "all";
    const inp = $("#q");
    inp.value = "";
    $("#searchBox").classList.remove("has-value");
    renderTabs(); renderFilters(); apply();
  }

  function showError() {
    $("#cards").innerHTML = '<div class="notice" style="grid-column:1/-1"><strong>판독 데이터를 불러오지 못했어요</strong>' +
      "<span>인터넷 연결을 확인한 뒤 다시 시도해 주세요.</span>" +
      '<div><button class="btn" type="button" id="retry">다시 시도</button></div></div>';
    $("#summary").innerHTML = "";
    $("#domainTabs").innerHTML = "";
    const r = $("#retry");
    if (r) r.addEventListener("click", boot);
  }

  async function boot() {
    const cards = $("#cards");
    cards.setAttribute("aria-busy", "true");
    cards.innerHTML = '<div class="skeleton sk-card"></div><div class="skeleton sk-card"></div><div class="skeleton sk-card"></div><div class="skeleton sk-card"></div>';
    try {
      const index = await PBG.fetchJSON("data/index.json");
      index.categories.forEach(function (c, i) { c._i = i; });
      state.index = index;
      const dom = PBG.param("domain");
      if (dom && index.domains.some(function (d) { return d.id === dom; })) state.domain = dom;
      PBG.fillChrome(index.meta);
      renderSummary(); renderTabs(); renderFilters(); apply();
    } catch (e) {
      showError();
    }
  }

  function wire() {
    const inp = $("#q");
    const box = $("#searchBox");
    let t = null;
    inp.addEventListener("input", function () {
      box.classList.toggle("has-value", !!inp.value);
      clearTimeout(t);
      t = setTimeout(function () {
        state.q = inp.value;
        if (state.q && state.domain !== "all") {
          state.domain = "all";
          renderTabs();
        }
        apply();
      }, 90);
    });
    $("#clearQ").addEventListener("click", function () {
      inp.value = ""; box.classList.remove("has-value"); state.q = ""; apply(); inp.focus();
    });
    document.querySelectorAll("[data-suggest]").forEach(function (b) {
      b.addEventListener("click", function () {
        inp.value = b.dataset.suggest; box.classList.add("has-value");
        state.q = b.dataset.suggest; state.domain = "all"; renderTabs(); apply();
        document.getElementById("results").scrollIntoView({ behavior: "smooth", block: "start" });
      });
    });
    $("#sort").addEventListener("change", function (e) { state.sort = e.target.value; apply(); });
  }

  wire();
  boot();
})();
