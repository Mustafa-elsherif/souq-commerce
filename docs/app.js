"use strict";
(function () {
  const $ = (id) => document.getElementById(id);
  const NS = "http://www.w3.org/2000/svg";
  const num = new Intl.NumberFormat("en-GB");
  const gbp = (v) => "£" + (Math.abs(v) >= 1e6 ? (v / 1e6).toFixed(2) + "m" : Math.abs(v) >= 1e4 ? Math.round(v / 1e3) + "k" : num.format(Math.round(v)));
  const pct = (v) => Math.round(100 * v) + "%";
  let data, picked = null;

  function el(tag, text, cls) {
    const e = document.createElement(tag);
    if (text !== undefined) e.textContent = text;
    if (cls) e.className = cls;
    return e;
  }
  function svg(tag, attrs, parent) {
    const e = document.createElementNS(NS, tag);
    for (const k in attrs) e.setAttribute(k, attrs[k]);
    if (parent) parent.append(e);
    return e;
  }
  function frame(box) {
    const w = box.clientWidth || 600, h = box.clientHeight || 230;
    box.replaceChildren();
    box.setAttribute("viewBox", `0 0 ${w} ${h}`);
    return [w, h];
  }

  function tiles() {
    const r = data.returning;
    $("t-customers").textContent = num.format(data.customers_total);
    $("t-back").textContent = pct(r.actual_share);
    $("t-back-note").textContent = `forecast ${pct(r.mean_forecast)}; ranked with AUC ${r.auc.toFixed(2)}`;
    $("t-sales").textContent = gbp(data.actual_total);
    const m = data.models[data.chosen];
    $("t-sales-note").textContent = `forecast ${gbp(m.forecast)}: no season in the model, and this was Christmas`;
    $("t-capture").textContent = pct(m.capture);
  }

  function weeks() {
    const box = $("weeks"), [w, h] = frame(box), m = { l: 52, r: 10, t: 10, b: 26 };
    const rows = data.weeks, top = Math.max(...rows.map((r) => r.raw)) * 1.05;
    const X = (i) => m.l + i * (w - m.l - m.r) / (rows.length - 1);
    const Y = (v) => h - m.b - v / top * (h - m.t - m.b);
    const start = rows.findIndex((r) => r.week >= data.test_start);
    svg("rect", { class: "window", x: X(Math.max(start - 1, 0)), y: m.t, width: X(rows.length - 1) - X(Math.max(start - 1, 0)), height: h - m.t - m.b }, box);
    for (const v of [0, 200000, 400000]) {
      if (v > top) continue;
      svg("line", { class: "grid", x1: m.l, x2: w - m.r, y1: Y(v), y2: Y(v) }, box);
      svg("text", { x: m.l - 6, y: Y(v) + 4, "text-anchor": "end" }, box).textContent = gbp(v);
    }
    rows.forEach((r, i) => {
      if (r.week.endsWith("-01") || i === 0) return;
      const prev = rows[i - 1].week.slice(0, 7);
      if (r.week.slice(0, 7) !== prev && ["01", "07"].includes(r.week.slice(5, 7)))
        svg("text", { x: X(i), y: h - 6, "text-anchor": "middle" }, box).textContent = r.week.slice(0, 7);
    });
    svg("polyline", { class: "raw", points: rows.map((r, i) => `${X(i)},${Y(r.raw)}`).join(" ") }, box);
    svg("polyline", { class: "l1", points: rows.map((r, i) => `${X(i)},${Y(r.clean)}`).join(" ") }, box);
  }

  function quality() {
    const c = data.cleaning, l = c.lines, v = c.value;
    const items = [
      ["Counted twice", num.format(l.overlap) + " lines", `${gbp(v.overlap)}: the workbook's two yearly sheets both hold 1 to 9 December 2010`],
      ["Exact copies", num.format(l.duplicate) + " lines", `${gbp(v.duplicate)}: same invoice, product, quantity, time and price`],
      ["Returns", num.format(l.return) + " lines", `${gbp(-v.return)} given back`],
      ["Postage, fees, adjustments", num.format(l.service) + " lines", "not sales of goods; includes bad-debt write-offs"],
      ["No customer number", num.format(c.sales_without_a_customer) + " sales", "kept in totals, left out of customer forecasts"],
    ];
    $("quality").replaceChildren(...items.map(([a, b, small]) => { const li = el("li"); li.append(el("span", a), el("b", b), el("small", small)); return li; }));
  }

  function people() {
    const q = $("find").value.trim();
    const top = Math.max(...data.customers.map((c) => c.expected));
    const shown = data.customers.filter((c) => !q || String(c.id).includes(q));
    $("people-list").replaceChildren(...shown.map((c) => {
      const li = el("li"), b = el("button"), meter = el("span", undefined, "meter"), bar = el("b");
      b.type = "button";
      b.setAttribute("aria-pressed", String(picked === c));
      bar.style.width = (100 * c.expected / top).toFixed(1) + "%";
      meter.append(bar);
      const label = el("span");
      label.append(el("span", "#" + c.id), el("br"), el("small", (c.outside_uk ? "abroad · " : "") + c.orders + " orders"));
      b.append(label, meter, el("span", gbp(c.expected)));
      b.addEventListener("click", () => { picked = c; show(); });
      li.append(b);
      return li;
    }));
    if (!shown.length) $("people-list").append(el("li", "Not among the 120 customers expected to spend most.", "note"));
  }

  function detail() {
    const c = picked;
    $("d-title").textContent = "Customer #" + c.id;
    const ago = c.recency === 1 ? "1 day" : c.recency + " days";
    $("d-note").textContent = `last bought ${ago} before; ${num.format(c.orders)} orders worth ${gbp(c.sales)} so far`;
    const facts = [["Still a customer", pct(c.alive)], ["Buys in 90 days", pct(c.back)], ["Expected spend", gbp(c.expected)], ["Actually spent", gbp(c.spent)]];
    $("d-facts").replaceChildren(...facts.map(([a, b]) => { const d = el("div"); d.append(el("span", a), el("b", b)); return d; }));
    const box = $("history"), [w, h] = frame(box), m = { l: 44, r: 6, t: 8, b: 22 };
    const top = Math.max(1, ...c.history), bw = (w - m.l - m.r) / c.history.length;
    const Y = (v) => h - m.b - v / top * (h - m.t - m.b);
    svg("text", { x: m.l - 6, y: Y(top) + 8, "text-anchor": "end" }, box).textContent = gbp(top);
    c.history.forEach((v, i) => {
      const r = svg("rect", { class: "bar", x: m.l + i * bw + 1.5, width: Math.max(bw - 3, 1), y: Y(v), height: h - m.b - Y(v), rx: 3 }, box);
      svg("title", {}, r).textContent = `${data.months[i]}: ${gbp(v)}`;
      if (i % 6 === 0) svg("text", { x: m.l + i * bw, y: h - 5 }, box).textContent = data.months[i];
    });
    $("picks").replaceChildren(...c.picks.map((p) => {
      const li = el("li", undefined, p.bought ? "hit" : "");
      const text = el("span", p.name);
      text.append(el("small", "because they bought " + p.because));
      li.append(text);
      if (p.bought) li.append(el("em", "bought"));
      return li;
    }));
  }

  function scatter() {
    const box = $("scatter"), [w, h] = frame(box), m = { l: 52, r: 10, t: 10, b: 26 };
    const lo = Math.log10(10), hi = Math.log10(Math.max(...data.scatter.map((s) => s[1])) * 1.2);
    const X = (p) => m.l + p * (w - m.l - m.r);
    const Y = (v) => h - m.b - (Math.log10(Math.max(v, 10)) - lo) / (hi - lo) * (h - m.t - m.b);
    for (const v of [10, 100, 1000, 10000]) {
      if (Math.log10(v) > hi) continue;
      svg("line", { class: "grid", x1: m.l, x2: w - m.r, y1: Y(v), y2: Y(v) }, box);
      svg("text", { x: m.l - 6, y: Y(v) + 4, "text-anchor": "end" }, box).textContent = gbp(v);
    }
    [[0, "start"], [0.5, "middle"], [1, "end"]].forEach(([p, a]) => { svg("text", { x: X(p), y: h - 6, "text-anchor": a }, box).textContent = pct(p) + (w < 560 ? "" : " chance of buying"); });
    for (const [p, v, yes] of data.scatter) svg("circle", { class: "pt" + (yes ? " yes" : ""), cx: X(p), cy: Y(v), r: 3 }, box);
  }

  function models() {
    $("model-rows").replaceChildren(...Object.entries(data.models).map(([name, m]) => {
      const tr = el("tr", undefined, name === data.chosen ? "chosen" : "");
      const th = el("th", name + (name === data.chosen ? " (chosen)" : ""));
      th.scope = "row";
      tr.append(th, el("td", m.auc.toFixed(3)), el("td", m.ratio.toFixed(2)), el("td", pct(m.capture)));
      return tr;
    }));
    $("rec-rows").replaceChildren(...Object.entries(data.recommendations).map(([name, r]) => {
      const tr = el("tr"), th = el("th", name);
      th.scope = "row";
      tr.append(th, el("td", pct(r.hit_rate_at_10)), el("td", (100 * r.precision_at_10).toFixed(1) + "%"));
      return tr;
    }));
    $("models-note").textContent = "The customer model was chosen on the 90 days from 11 June 2011, before this window was looked at. A four-parameter model from 2005 ranks customers as well as 300 trees; no model knew Christmas was coming, so all forecast too little except the one given the season, which was added after a first look at these results and is exploratory.";
  }

  function remember() {
    const hash = picked ? "#" + picked.id : "";
    if (location.hash !== hash) history.replaceState(null, "", hash || location.pathname);
  }
  function fromAddress() {
    const id = Number(location.hash.slice(1));
    picked = data.customers.find((c) => c.id === id) || picked || data.customers[0];
  }

  function show() { people(); detail(); remember(); }

  async function start() {
    const r = await fetch("data.json");
    if (!r.ok) throw new Error("data.json");
    data = await r.json();
    fromAddress();
    tiles(); quality(); models();
    $("find").addEventListener("input", people);
    window.addEventListener("hashchange", () => { fromAddress(); show(); });
    weeks(); scatter(); show();
    new ResizeObserver(() => { weeks(); scatter(); detail(); }).observe($("sales"));
  }

  start().catch((e) => { $("d-title").textContent = "The data could not be loaded (" + e.message + ")."; });
})();
