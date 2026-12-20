/* PickByGenRank shared helpers: formatting, chrome, sparkline, small DOM utils. */
(function () {
  "use strict";
  const PBG = (window.PBG = window.PBG || {});

  PBG.esc = function (s) {
    return String(s == null ? "" : s)
      .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;").replace(/'/g, "&#39;");
  };

  const VERDICT = {
    unanimous: { cls: "v-unanimous", label: "사실상 만장일치", short: "만장일치급", desc: "6개 AI가 사실상 같은 선택" },
    leaning: { cls: "v-leaning", label: "대체로 합의", short: "대체로 합의", desc: "큰 후보는 같고 순서가 갈림" },
    split: { cls: "v-split", label: "의견 분열", short: "의견 분열", desc: "AI마다 미는 브랜드가 다름" },
  };
  PBG.VERDICT = VERDICT;
  PBG.verdictOf = function (v) { return VERDICT[v] || { cls: "v-leaning", label: v, short: v, desc: "" }; };

  PBG.pill = function (verdict, text) {
    const v = PBG.verdictOf(verdict);
    return '<span class="pill ' + v.cls + '">' + PBG.esc(text || v.label) + "</span>";
  };

  PBG.weekShort = function (iso) {
    if (!iso) return "";
    const [y, m, d] = iso.split("-");
    return `${y}.${m}.${d}`;
  };
  PBG.weekLong = function (iso) {
    if (!iso) return "";
    const dt = new Date(iso + "T00:00:00+09:00");
    const days = ["일", "월", "화", "수", "목", "금", "토"];
    const wd = isNaN(dt) ? "" : "(" + days[dt.getDay()] + ")";
    const [y, m, d] = iso.split("-");
    return `${y}년 ${Number(m)}월 ${Number(d)}일${wd}`;
  };
  PBG.genTime = function (iso) {
    if (!iso) return "";
    // 2026-12-21T08:10:16+09:00 -> 2026.12.21 08:10 KST
    return iso.slice(0, 16).replace("T", " ").replace(/-/g, ".");
  };

  /* rank change chip: positive delta = moved up */
  PBG.deltaChip = function (delta, isNew) {
    if (isNew) return '<span class="delta new">신규</span>';
    if (delta == null) return "";
    if (delta > 0) return '<span class="delta up" title="지난주보다 ' + delta + "계단 상승\">▲" + delta + "</span>";
    if (delta < 0) return '<span class="delta down" title="지난주보다 ' + (-delta) + "계단 하락\">▼" + (-delta) + "</span>";
    return '<span class="delta same">–</span>';
  };
  PBG.deltaText = function (delta, isNew) {
    if (isNew) return "신규";
    if (delta == null) return "";
    if (delta > 0) return "▲" + delta;
    if (delta < 0) return "▼" + (-delta);
    return "–";
  };

  PBG.fetchJSON = async function (url) {
    let res;
    try {
      res = await fetch(url, { cache: "no-cache" });
    } catch (e) {
      const err = new Error("network");
      err.kind = "network";
      throw err;
    }
    if (!res.ok) {
      const err = new Error("http_" + res.status);
      err.kind = res.status === 404 ? "notfound" : "server";
      throw err;
    }
    try {
      return await res.json();
    } catch (e) {
      const err = new Error("json");
      err.kind = "server";
      throw err;
    }
  };

  PBG.notice = function (title, body, actionHtml) {
    return '<div class="notice"><strong>' + PBG.esc(title) + "</strong><span>" + PBG.esc(body || "") + "</span>" +
      (actionHtml || "") + "</div>";
  };

  PBG.param = function (name) {
    return new URLSearchParams(location.search).get(name);
  };

  /* Fill week / source badges that exist on every page. */
  PBG.fillChrome = function (meta) {
    document.querySelectorAll("[data-week]").forEach(function (el) {
      el.textContent = "측정 주 " + PBG.weekLong(meta.weekStart) + " 시작";
    });
    document.querySelectorAll("[data-prev-week]").forEach(function (el) {
      el.textContent = PBG.weekLong(meta.previousWeek);
    });
    document.querySelectorAll("[data-generated]").forEach(function (el) {
      el.textContent = PBG.genTime(meta.generatedAt);
    });
    document.querySelectorAll("[data-covered]").forEach(function (el) {
      el.textContent = meta.categoriesCovered;
    });
    document.querySelectorAll("[data-total]").forEach(function (el) {
      el.textContent = meta.categoriesTotal;
    });
    document.querySelectorAll("[data-methodology]").forEach(function (el) {
      el.textContent = meta.methodologyVersion;
    });
  };

  /* Trend sparkline. values: [rank|null, ...] oldest -> newest. Lower rank = higher line. */
  PBG.sparkline = function (values, opts) {
    const o = Object.assign({ w: 104, h: 28, color: "#17453d" }, opts || {});
    const pts = (values || []).map(function (v, i) { return { v: v, i: i }; });
    const valid = pts.filter(function (p) { return p.v != null; });
    if (valid.length < 2) return "";
    const ranks = valid.map(function (p) { return p.v; });
    const min = Math.min.apply(null, ranks), max = Math.max.apply(null, ranks);
    const padX = 5, padY = 5;
    const x = function (i) { return padX + (o.w - padX * 2) * (i / Math.max(1, pts.length - 1)); };
    const y = function (r) { return padY + (o.h - padY * 2) * ((r - min) / Math.max(1, max - min)); };
    let line = "", dots = "";
    valid.forEach(function (p, k) {
      line += (k ? " L" : "M") + x(p.i).toFixed(1) + " " + y(p.v).toFixed(1);
      dots += '<circle cx="' + x(p.i).toFixed(1) + '" cy="' + y(p.v).toFixed(1) + '" r="' + (k === valid.length - 1 ? 3 : 2) + '" fill="' + o.color + '"/>';
    });
    return '<svg width="' + o.w + '" height="' + o.h + '" viewBox="0 0 ' + o.w + " " + o.h + '" role="img" aria-label="순위 추이: ' +
      PBG.esc(values.map(function (v) { return v == null ? "-" : v + "위"; }).join(" → ")) + '">' +
      '<path d="' + line + '" fill="none" stroke="' + o.color + '" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>' + dots + "</svg>";
  };

  /* Korean particle after a name: josa("레고", "은", "는") -> "는" */
  PBG.josa = function (word, withBatchim, withoutBatchim) {
    const w = String(word || "").trim();
    const ch = w.slice(-1);
    const code = ch.charCodeAt(0);
    if (code >= 0xac00 && code <= 0xd7a3) return (code - 0xac00) % 28 > 0 ? withBatchim : withoutBatchim;
    return withoutBatchim;
  };

  PBG.tag = function (cls, text) {
    return '<span class="tag ' + cls + '">' + PBG.esc(text) + "</span>";
  };

  PBG.leanTag = function (e) {
    const cls = e.lean === "global" ? "lean-g" : e.lean === "korean" ? "lean-k" : "lean-e";
    const sign = e.gap > 0 ? "+" : e.gap < 0 ? "−" : "";
    const txt = e.lean === "even" ? "글로벌·한국 비슷" : e.leanLabel + " " + sign + Math.abs(e.gap).toFixed(1) + "%p";
    return PBG.tag(cls, txt);
  };
})();
