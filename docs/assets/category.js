/* PickByGenRank category page: verdict, six AI views, global vs Korean gap,
   consensus board, weekly movement, questions, citations. */
(function () {
  "use strict";
  const PBG = window.PBG;
  const $ = function (s) { return document.querySelector(s); };
  const esc = PBG.esc;
  const DOM_EMOJI = { food: "🍚", education: "📚", toys: "🧸", baby: "🍼", travel: "🧳", living: "🏠" };

  function pct(x) { return (x == null ? "-" : Number(x).toFixed(1)) + "%"; }
  function dateDot(iso) { return iso ? iso.slice(5).replace("-", ".") : ""; }

  // ------------------------------------------------------------ header
  function headerHtml(d) {
    const c = d.category, v = d.verdict, m = d.meta;
    const emoji = DOM_EMOJI[c.domain] || "";
    const brands = c.brands ? " · 전체 " + Number(c.brands).toLocaleString("ko-KR") + "개 브랜드" : "";
    return '<div class="cat-head">' +
      '<span class="dom-tag"><i aria-hidden="true">' + emoji + "</i>" + esc(c.domainName || c.domain) +
      ' · <a href="index.html?domain=' + encodeURIComponent(c.domain) + '">' + esc(c.domainName || "") + " 목록</a></span>" +
      "<h1>" + esc(c.name) + "</h1>" +
      '<p class="sub">GenRank.com 주간 순위 상위 15개 판독' + brands + " · 측정 주 " + esc(PBG.weekLong(v.weekStart)) +
      ' 시작 · <span class="src-strong">출처: GenRank.com</span></p>' +
      "</div>";
  }

  // ------------------------------------------------------------ verdict
  function tipText(d) {
    const v = d.verdict, t1 = d.top1;
    const best = d.entities.slice().sort(function (a, b) {
      return (b.top3By - a.top3By) || ((a.rank || 999) - (b.rank || 999));
    })[0];
    if (v.verdict === "unanimous") {
      return "<b>어느 AI에 물어도</b> 상위 3위 안에 드는 후보가 여럿 있어요. " + (t1 ? "<b>" + esc(t1.name) + "</b>" + PBG.josa(t1.name, "을", "를") + " 먼저 보되, " : "") + "2·3위도 함께 비교해 보세요.";
    }
    if (v.verdict === "leaning") {
      return t1 ? "<b>" + esc(t1.name) + "</b>" + PBG.josa(t1.name, "은", "는") + " 6곳 중 <b>" + t1.top3By + "곳</b>이 상위 3위에 올렸어요. 나머지 AI가 더 민 브랜드는 아래 ‘AI별 1순위’에서 확인하세요." :
        "아래 ‘AI별 1순위’에서 두 곳 이상이 겹쳐 뽑은 브랜드를 확인하세요.";
    }
    return best ? "한 AI만 믿으면 다른 결과가 나올 수 있어요. 6곳 중 가장 많이 겹쳐 뽑은 브랜드는 <b>" + esc(best.name) + "</b>(" + best.top3By + "/6곳)입니다. 이 브랜드를 중심으로 두세 개를 비교하세요." :
      "한 AI만 믿지 말고, 아래 ‘AI별 1순위’에서 두 곳 이상이 겹쳐 뽑은 브랜드를 고르세요.";
  }

  function verdictHtml(d) {
    const v = d.verdict, t1 = d.top1, n = d.surfaces.length;
    const vm = PBG.verdictOf(v.verdict);
    const slots = n * 3;
    const on = Math.round(v.consensus / 100 * slots);
    const gaugeCls = v.verdict === "split" ? " weak" : v.verdict === "leaning" ? " mid" : "";

    let p1;
    if (v.distinctLeaders <= 1) p1 = n + "개 AI 모두 같은 브랜드를 1순위로 꼽았어요.";
    else p1 = n + "개 AI가 1순위로 꼽은 브랜드는 <b>" + v.distinctLeaders + "갈래</b>로 나뉩니다.";

    let p2 = "";
    if (t1) {
      p2 = "GenRank 주간 순위 1위는 <b>" + esc(t1.name) + "</b>, " + n + "곳 중 <b>" + t1.top3By + "곳</b>이 상위 3위에 올렸어요.";
    }

    let slotHtml = "";
    for (let i = 0; i < slots; i++) slotHtml += '<i class="' + (i < on ? "on" : "") + '"></i>';

    const alert = v.lowSample ?
      '<div class="alert">최근 4주 동안 AI 한 곳당 받은 답이 ' + v.trials + '개뿐이라 1순위가 쉽게 흔들릴 수 있어요. 참고용으로만 봐 주세요.</div>' : "";

    return '<section class="panel verdict-card" aria-labelledby="verdict-h">' +
      '<div class="verdict-main">' +
        '<span class="stamp ' + vm.cls + '">' + esc(vm.label) + "</span>" +
        '<h2 class="big" id="verdict-h">' + esc(vm.desc) + "</h2>" +
        "<p>" + p1 + " " + p2 + "</p>" +
        '<p class="hint">' + (v.window ? "AI별 언급률은 최근 4주(" + esc(dateDot(v.window.from_week)) + "~" + esc(dateDot(v.window.to_week)) + ") 창 기준, 주간 순위는 " + esc(PBG.weekShort(v.weekStart)) + " 주 기준입니다." : "") + "</p>" +
        '<div class="tip">그래서? ' + tipText(d) + "</div>" +
        alert +
      "</div>" +
      '<div class="verdict-gauge' + gaugeCls + '">' +
        '<div class="score"><b>' + v.consensus + '</b><span>/ 100 · 합의 지수</span></div>' +
        '<div class="slots" role="img" aria-label="18칸 중 ' + on + '칸 일치">' + slotHtml + "</div>" +
        "<p>6개 AI가 각자 뽑은 상위 3위 <b>" + slots + "칸</b> 중 GenRank 주간 1~3위가 차지한 칸은 <b>" + on + "칸</b>입니다.</p>" +
        (t1 ? "<p>1위 <b>" + esc(t1.name) + "</b> · " + esc(t1.badgeLabel) + " " + t1.top3By + "/" + n + "곳</p>" : "") +
      "</div>" +
    "</section>";
  }

  // ------------------------------------------------------------ six AI views
  function aiRowHtml(v) {
    const lead = v.top3[0];
    let first, also = "";
    if (!lead) {
      first = '<div class="first none">상위 15개 브랜드를 한 번도 언급하지 않았어요.</div>';
    } else {
      const co = v.leaders && v.leaders.length > 1;
      first = '<div class="first">' + esc(lead.name) + "<small>답 " + v.trials + "개 중 " + lead.mentions + "회 언급 (" + pct(lead.rate) + ")" + (co ? " · 공동 1위 " + v.leaders.length + "곳" : "") + "</small></div>";
      const parts = [];
      if (co) parts.push("<span>공동 1위: " + v.leaders.map(function (l) { return "<b>" + esc(l.name) + "</b>"; }).join(", ") + "</span>");
      const leaderIds = (v.leaders || []).map(function (l) { return l.id; });
      v.top3.slice(1).filter(function (t) { return leaderIds.indexOf(t.id) === -1; }).forEach(function (t, i) {
        parts.push("<span>" + (co ? "그다음" : (i + 2) + "위") + " <b>" + esc(t.name) + "</b> " + t.mentions + "회</span>");
      });
      if (parts.length) also = '<p class="also">' + parts.join("") + "</p>";
    }
    const w = v.weight != null ? " · 가중치 " + v.weight + "%" : "";
    return '<div class="ai-row" style="--c:' + esc(v.color) + '">' +
      '<div class="head"><span class="dot" aria-hidden="true"></span><span class="name">' + esc(v.label) + '</span><span class="model">' + esc(v.model || "") + w + "</span></div>" +
      first + also + "</div>";
  }

  function aiPanelHtml(d) {
    const v = d.verdict;
    const global = d.aiViews.filter(function (a) { return a.group === "global"; });
    const korean = d.aiViews.filter(function (a) { return a.group === "korean"; });
    const win = v.window ? "최근 4주(" + dateDot(v.window.from_week) + "~" + dateDot(v.window.to_week) + ")" : "최근 4주";
    return '<section class="panel" aria-labelledby="ai-h">' +
      '<h2 id="ai-h"><span class="num">1</span>AI 6곳은 각자 누구를 1순위로 꼽았나</h2>' +
      '<p class="desc">' + win + " 동안 각 AI가 받은 답 " + v.trials + "개에서 가장 많이 언급된 브랜드입니다. 괄호 안은 언급 횟수와 비율.</p>" +
      '<div class="ai-group-title">글로벌 AI ' + global.length + "곳 — ChatGPT · Claude · Gemini · 구글 AI 개요</div>" +
      '<div class="ai-rows two">' + global.map(aiRowHtml).join("") + "</div>" +
      '<div class="ai-group-title">한국 AI ' + korean.length + "곳 — 네이버</div>" +
      '<div class="ai-rows two">' + korean.map(aiRowHtml).join("") + "</div>" +
      "</section>";
  }

  // ------------------------------------------------------------ global vs korean
  function gapItemHtml(e, maxShare) {
    const g = Math.max(2, Math.round(e.globalShare / maxShare * 100));
    const k = Math.max(2, Math.round(e.koreanShare / maxShare * 100));
    const isG = e.gap > 0;
    const abs = Math.abs(e.gap).toFixed(1);
    return '<div class="gap-item">' +
      '<div class="row1"><span class="bn">' + esc(e.name) + '</span><span class="pp ' + (isG ? "g" : "k") + '">' + (isG ? "글로벌" : "한국") + " +" + abs + "%p</span></div>" +
      '<div class="gap-bars">' +
        '<div class="gap-bar g"><span>글로벌</span><span class="track"><i style="width:' + g + '%"></i></span><em>' + pct(e.globalShare) + "</em></div>" +
        '<div class="gap-bar k"><span>한국</span><span class="track"><i style="width:' + k + '%"></i></span><em>' + pct(e.koreanShare) + "</em></div>" +
      "</div></div>";
  }

  function gapPanelHtml(d) {
    const ents = d.entities;
    const g = ents.filter(function (e) { return e.gap > 0.4; }).sort(function (a, b) { return b.gap - a.gap; }).slice(0, 3);
    const k = ents.filter(function (e) { return e.gap < -0.4; }).sort(function (a, b) { return a.gap - b.gap; }).slice(0, 3);
    const maxShare = Math.max.apply(null, [1].concat(g.concat(k).map(function (e) { return Math.max(e.globalShare, e.koreanShare); })));
    const gHtml = g.length ? g.map(function (e) { return gapItemHtml(e, maxShare); }).join("") :
      '<div class="gap-empty">글로벌 AI가 특별히 더 미는 브랜드는 없었어요.</div>';
    const kHtml = k.length ? k.map(function (e) { return gapItemHtml(e, maxShare); }).join("") :
      '<div class="gap-empty">한국 AI(네이버)가 특별히 더 미는 브랜드는 없었어요.</div>';
    return '<section class="panel" aria-labelledby="gap-h">' +
      '<h2 id="gap-h"><span class="num">2</span>글로벌 AI vs 한국 AI — 누가 더 미나</h2>' +
      '<p class="desc">각 AI가 상위 15개 브랜드를 언급한 횟수 중 이 브랜드가 차지한 몫(%)을 비교했습니다. <b>+</b>면 글로벌 4곳이 더 자주, <b>−</b>면 네이버 2곳이 더 자주 꺼냅니다.</p>' +
      '<div class="gap-cols">' +
        '<div class="gap-col"><h3>글로벌 AI가 더 미는 브랜드 <span>ChatGPT · Claude · Gemini · 구글 AI 개요</span></h3>' + gHtml + "</div>" +
        '<div class="gap-col"><h3>한국 AI가 더 미는 브랜드 <span>네이버 AI 브리핑 · 네이버 AI탭</span></h3>' + kHtml + "</div>" +
      "</div>" +
      '<p class="hint" style="margin-top:10px">네이버 AI는 답변마다 언급하는 브랜드 수가 달라, 단순 언급 횟수가 아니라 <b>각 AI 안에서의 점유율</b>로 비교했습니다.</p>' +
      "</section>";
  }

  // ------------------------------------------------------------ consensus board
  function surfaceLinesHtml(e, d) {
    return '<div class="detail-grid"><div>' + d.surfaces.map(function (s) {
      const men = e.mentions[s.model_id] || 0;
      const rate = e.rate[s.model_id] || 0;
      return '<div class="surface-line" style="--c:' + esc(s.color) + '">' +
        '<span class="sl"><i aria-hidden="true"></i>' + esc(s.short || s.label) + "</span>" +
        '<span class="track"><i style="width:' + Math.max(men ? 3 : 0, rate) + '%"></i></span>' +
        "<em><b>" + men + "회</b> " + pct(rate) + "</em></div>";
    }).join("") + "</div></div>";
  }

  function boardRowHtml(e, d, maxRate, idx) {
    const bars = d.surfaces.map(function (s) {
      const men = e.mentions[s.model_id] || 0;
      const rate = e.rate[s.model_id] || 0;
      const h = men ? Math.max(8, Math.round(rate / maxRate * 100)) : 0;
      return '<span class="b' + (men ? "" : " zero") + '" style="--c:' + esc(s.color) + '" title="' + esc(s.label + ": " + men + "회 / " + pct(rate)) + '"><i style="--h:' + h + '%"></i></span>';
    }).join("");
    const trend = e.trend || [];
    let trendHtml;
    if (trend.filter(function (x) { return x != null; }).length >= 2) {
      trendHtml = PBG.sparkline(trend, { w: 120, h: 30, color: "#17453d" }) +
        '<span class="hint">' + (d.history.trendWeeks || []).map(dateDot).join(" → ") + "</span>";
    } else {
      trendHtml = '<span class="hint">최근 ' + (d.history.trendWeeks || []).length + "주 동안 상위 10위 안 기록 없음</span>";
    }
    const btags = PBG.tag(e.badge, e.badgeLabel + " " + e.top3By + "/" + d.surfaces.length) + PBG.leanTag(e);
    const detailId = "bd-" + e.id;
    return '<div class="brow' + (idx === 0 ? " top1" : "") + '">' +
      '<button class="brow-btn" type="button" aria-expanded="false" aria-controls="' + esc(detailId) + '">' +
        '<span class="rank">' + (e.rank == null ? "–" : e.rank) + "</span>" +
        '<span class="who"><span class="bname">' + esc(e.name) + '</span><span class="btags">' + btags + "</span></span>" +
        '<span class="bars6" aria-hidden="true">' + bars + "</span>" +
        '<span class="trend">' + PBG.deltaChip(e.delta, e.isNew) + "</span>" +
      "</button>" +
      '<div class="brow-detail" id="' + esc(detailId) + '" hidden>' +
        surfaceLinesHtml(e, d) +
        '<div class="detail-foot">' +
          '<div class="trend-box"><span>주간 순위 흐름</span>' + trendHtml + "</div>" +
          (e.genrankUrl ? '<a href="' + esc(e.genrankUrl) + '" target="_blank" rel="noopener">GenRank.com에서 ' + esc(e.name) + " 보기 ↗</a>" : "") +
        "</div>" +
        '<p class="hint" style="margin:8px 0 0">6곳 중 상위 3위에 <b>' + e.top3By + "곳</b>, 1순위(공동 포함) <b>" + e.votedTopBy + "곳</b>, 한 번이라도 언급 <b>" + e.mentionedBy + "곳</b>. 막대는 AI 한 곳당 답 " + Math.round(e.totalTrials / d.surfaces.length) + "개 중 그 AI가 언급한 비율입니다.</p>" +
      "</div>" +
    "</div>";
  }

  function boardPanelHtml(d) {
    const ents = d.entities;
    let maxRate = 1;
    ents.forEach(function (e) { d.surfaces.forEach(function (s) { if ((e.rate[s.model_id] || 0) > maxRate) maxRate = e.rate[s.model_id]; }); });
    const rows = ents.map(function (e, i) { return boardRowHtml(e, d, maxRate, i); }).join("");
    return '<section class="panel" aria-labelledby="board-h">' +
      '<h2 id="board-h"><span class="num">3</span>합의 판독표 — 상위 ' + ents.length + "개 브랜드</h2>" +
      '<p class="desc">GenRank 주간 순위 순서입니다. 행을 누르면 AI 6곳의 언급 횟수와 최근 순위 흐름이 열립니다.</p>' +
      '<div class="board">' +
        '<div class="board-head"><span>순위</span><span>브랜드 · 합의</span><span>6개 AI 언급률</span><span>지난주 대비</span></div>' +
        rows +
      "</div>" +
      '<button class="more-btn" type="button" id="moreRows" hidden>나머지 ' + Math.max(0, ents.length - 8) + "개 브랜드 더 보기</button>" +
      "</section>";
  }

  // ------------------------------------------------------------ movers
  function moversHtml(d) {
    const m = d.movers, t1 = d.top1, hist = d.history;
    let lead;
    if (m.top1Change) {
      const isUp = m.top1Change.delta > 0;
      lead = '<div class="move-lead">1위 교체 — <b>' + esc(m.top1Change.name) + "</b> 지난주 " + m.top1Change.from + "위 → 이번 주 " + m.top1Change.to + "위 " +
        PBG.deltaChip(m.top1Change.delta, false) + "</div>";
    } else if (m.steadyLeader && m.steadyLeader.streak >= 2) {
      lead = '<div class="move-lead">1위 <b>' + esc(m.steadyLeader.name) + "</b> — " + m.steadyLeader.streak + "주 연속 1위 (" + esc(dateDot(m.steadyLeader.weeks[0])) + "~" + esc(dateDot(m.steadyLeader.weeks[m.steadyLeader.weeks.length - 1])) + ")</div>";
    } else if (t1) {
      lead = '<div class="move-lead">1위 <b>' + esc(t1.name) + "</b> — 지난주와 같은 1위입니다.</div>";
    } else {
      lead = "";
    }
    function list(title, items, empty, fmt) {
      if (!items.length) return '<p class="mover-sub">' + title + '</p><p class="hint">' + empty + "</p>";
      return '<p class="mover-sub">' + title + '</p><ul class="mover-list">' + items.map(fmt).join("") + "</ul>";
    }
    const risers = list("▲ 오른 브랜드", m.risers, "두드러진 상승은 없습니다.", function (r) {
      return "<li>" + esc(r.name) + " <small>" + r.prev + "위→" + r.rank + "위 (+" + r.delta + ")</small></li>";
    });
    const fallers = m.fallers && m.fallers.length ? list("▼ 내린 브랜드", m.fallers, "", function (r) {
      return "<li>" + esc(r.name) + " <small>" + r.prev + "위→" + r.rank + "위 (" + r.delta + ")</small></li>";
    }) : "";
    const news = m.newEntries && m.newEntries.length ? list("✦ 이번 주 새로 10위 안", m.newEntries, "", function (r) {
      return "<li>" + esc(r.name) + " <small>" + r.rank + "위</small></li>";
    }) : '<p class="mover-sub">✦ 이번 주 새로 10위 안</p><p class="hint">새로 10위 안에 든 브랜드는 없습니다.</p>';
    const weeks = (hist.trendWeeks || []).map(dateDot).join(" → ");
    return '<section class="panel" aria-labelledby="move-h">' +
      '<h2 id="move-h"><span class="num">4</span>이번 주 순위 변동</h2>' +
      '<p class="desc">지난 측정 주(' + esc(PBG.weekLong(d.verdict.previousWeek)) + ") 대비 GenRank 주간 순위입니다. 순위 흐름은 방법론이 같은 최근 " + (hist.trendWeeks || []).length + "개 주(" + weeks + ")만 이어서 보여 드립니다.</p>" +
      lead + risers + fallers + news +
      "</section>";
  }

  // ------------------------------------------------------------ questions & citations
  function questionsHtml(d) {
    if (!d.questions.length) return "";
    return '<section class="panel" aria-labelledby="q-h">' +
      '<h2 id="q-h"><span class="num">5</span>AI에게 이런 질문을 물었어요</h2>' +
      '<p class="desc">GenRank.com이 6개 AI에 매주 똑같이 던지는 질문 중 이 카테고리의 질문입니다.</p>' +
      '<ul class="q-list">' + d.questions.map(function (q) {
        const meta = [];
        if (q.intentLabel) meta.push(q.intentLabel);
        if (q.weeksMeasured) meta.push(q.weeksMeasured + "주 측정");
        if (q.firstWeek) meta.push(dateDot(q.firstWeek) + "부터");
        return "<li><span>" + esc(q.text) + (meta.length ? '<span class="meta">' + esc(meta.join(" · ")) + "</span>" : "") + "</span></li>";
      }).join("") + "</ul></section>";
  }

  function citationsHtml(d) {
    const c = d.citations;
    if (!c.domains.length) return "";
    const cited = (c.answers || []).map(function (a) {
      return '<li><span class="dom">' + esc(a.label) + '</span><span class="hint">답 ' + a.answers + '개 중 ' + a.citedAnswers + "개가 출처를 인용</span></li>";
    }).join("");
    return '<section class="panel" aria-labelledby="cit-h">' +
      '<h2 id="cit-h"><span class="num">6</span>AI가 답을 찾을 때 인용한 곳</h2>' +
      '<p class="desc">' + (c.weekStart ? "최근 측정 주(" + esc(PBG.weekLong(c.weekStart)) + " 기준)에 " : "") + "이 카테고리의 AI 답변이 근거로 인용한 출처 상위 " + c.domains.length + "곳입니다.</p>" +
      '<ul class="cit-list">' + c.domains.map(function (x) {
        return "<li><span class=\"dom\">" + esc(x.domain) + "</span>" + PBG.tag("plain", x.typeLabel) +
          '<span class="hint">응답 ' + x.responses + "개 · 질문 " + x.questions + "개 · AI " + x.models + "곳</span>" +
          (x.exampleTitle ? '<span class="ex">예: ' + esc(x.exampleTitle) + "</span>" : "") + "</li>";
      }).join("") + "</ul>" +
      (cited ? '<p class="mover-sub">AI별로 출처를 인용한 답변</p><ul class="cit-list">' + cited + "</ul>" : "") +
      "</section>";
  }

  function sourceHtml(d) {
    const c = d.category, m = d.meta, v = d.verdict;
    return '<section class="panel" aria-label="출처와 한계">' +
      "<p style=\"margin:0 0 6px\"><strong>출처: GenRank.com</strong> · 측정 주 " + esc(PBG.weekLong(v.weekStart)) + " 시작 · 데이터 생성 " + esc(PBG.genTime(m.generatedAt)) + " · GenRank API v2 (방법론 v" + esc(m.methodologyVersion) + ")</p>" +
      '<p class="hint" style="margin:0 0 6px">원본: <a href="' + esc(c.url) + '" target="_blank" rel="noopener">GenRank.com의 ‘' + esc(c.name) + "’ 주간 순위 보기 ↗</a></p>" +
      '<p class="hint" style="margin:0">AI 추천 순위는 판매량·품질 순위가 아닙니다. 이 화면은 GenRank.com이 공개한 API v2 응답을 가공한 것이며, GenRank.com의 공식 화면이 아닙니다.</p>' +
      "</section>";
  }

  // ------------------------------------------------------------ render
  function wireBoard() {
    const rows = Array.prototype.slice.call(document.querySelectorAll(".brow"));
    rows.forEach(function (row, i) {
      if (i >= 8) row.hidden = true;
    });
    const more = $("#moreRows");
    if (more) {
      if (rows.length <= 8) more.hidden = true;
      else {
        more.hidden = false;
        more.addEventListener("click", function () {
          rows.forEach(function (r) { r.hidden = false; });
          more.hidden = true;
        });
      }
    }
    document.querySelectorAll(".brow-btn").forEach(function (btn) {
      btn.addEventListener("click", function () {
        const open = btn.getAttribute("aria-expanded") === "true";
        btn.setAttribute("aria-expanded", open ? "false" : "true");
        const detail = document.getElementById(btn.getAttribute("aria-controls"));
        if (detail) detail.hidden = open;
      });
    });
  }

  function render(d) {
    document.title = d.category.name + " — " + PBG.verdictOf(d.verdict.verdict).label + " | PickByGenRank";
    const desc = document.querySelector('meta[name="description"]');
    if (desc) desc.setAttribute("content", d.category.name + ": 6개 AI 중 " + d.verdict.distinctLeaders + "갈래 추천, 합의 지수 " + d.verdict.consensus + "/100. " + (d.top1 ? "1위 " + d.top1.name + ". " : "") + "데이터 출처: GenRank.com");
    PBG.fillChrome(d.meta);
    $("#detailRoot").innerHTML = headerHtml(d) + verdictHtml(d) + aiPanelHtml(d) + gapPanelHtml(d) + boardPanelHtml(d) + moversHtml(d) + questionsHtml(d) + citationsHtml(d) + sourceHtml(d);
    wireBoard();
  }

  function showProblem(title, body, action) {
    document.title = "판독 결과를 찾을 수 없음 — PickByGenRank";
    $("#detailRoot").innerHTML = PBG.notice(title, body, action || '<div><a class="btn ghost" href="index.html">전체 판독 보기</a></div>');
  }

  function load() {
    const key = PBG.param("key");
    if (!key) {
      showProblem("카테고리가 정해지지 않았어요", "홈에서 고르고 싶은 카테고리를 눌러 주세요.");
      return;
    }
    PBG.fetchJSON("data/categories/" + encodeURIComponent(key) + ".json").then(render).catch(function (err) {
      if (err && err.kind === "notfound") {
        showProblem("아직 판독하지 않은 카테고리예요", "PickByGenRank는 부모·소비자가 자주 고르는 카테고리 " + "60곳을 매주 판독합니다. 검색으로 찾아보세요.", '<div><a class="btn" href="index.html">전체 판독 보기</a></div>');
      } else {
        showProblem("판독 결과를 불러오지 못했어요", "인터넷 연결을 확인한 뒤 다시 시도해 주세요.", '<div><button class="btn" type="button" id="retry">다시 시도</button></div>');
        const r = $("#retry");
        if (r) r.addEventListener("click", function () { $("#detailRoot").innerHTML = '<div class="skeleton" style="height:230px;border-radius:18px"></div>'; load(); });
      }
    });
  }

  const back = $("#backlink");
  if (back && document.referrer && document.referrer.indexOf(location.origin) === 0) {
    back.addEventListener("click", function (e) {
      if (history.length > 1) { e.preventDefault(); history.back(); }
    });
  }
  load();
})();
