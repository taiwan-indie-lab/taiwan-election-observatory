// 輕量 SVG 圖表：甜甜圈、啞鈴圖、散布圖、分組長條。皆附 hover 提示與文字標籤（不只靠顏色）。
window.Charts = (() => {
  const esc = s => String(s ?? "").replace(/[&<>"]/g, ch => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[ch]));
  const f1 = v => Number(v).toFixed(1);

  function tipFor(host) {
    host.style.position = "relative";
    let t = host.querySelector(".ctip");
    if (!t) { t = document.createElement("div"); t.className = "ctip"; t.hidden = true; host.appendChild(t); }
    return {
      show(e, html) {
        const r = host.getBoundingClientRect();
        t.innerHTML = html; t.hidden = false;
        const x = Math.min(e.clientX - r.left + 12, r.width - 200);
        t.style.left = x + "px"; t.style.top = (e.clientY - r.top + 12) + "px";
      },
      hide() { t.hidden = true; },
    };
  }
  function bindTips(host, sel, html) {
    const tip = tipFor(host);
    host.querySelectorAll(sel).forEach((el, i) => {
      el.addEventListener("mousemove", e => tip.show(e, html(i, el)));
      el.addEventListener("mouseleave", () => tip.hide());
    });
  }

  // 甜甜圈：slices = [{label, value, color}]；center = 中央大字
  function donut(host, { slices, center, sub, size = 168 }) {
    const tot = slices.reduce((a, s) => a + s.value, 0), R = size / 2, r = R * 0.62, gap = 0.012;
    let a0 = -Math.PI / 2;
    const arcs = slices.filter(s => s.value > 0).map(s => {
      const a1 = a0 + (s.value / tot) * Math.PI * 2;
      const g = Math.min(gap, (a1 - a0) / 3), s0 = a0 + g, s1 = a1 - g, big = s1 - s0 > Math.PI ? 1 : 0;
      const p = (ang, rad) => `${(R + rad * Math.cos(ang)).toFixed(2)},${(R + rad * Math.sin(ang)).toFixed(2)}`;
      const d = `M${p(s0, R)}A${R},${R} 0 ${big} 1 ${p(s1, R)}L${p(s1, r)}A${r},${r} 0 ${big} 0 ${p(s0, r)}Z`;
      a0 = a1;
      return { ...s, d, pct: s.value / tot * 100 };
    });
    host.innerHTML = `<div class="donut"><svg viewBox="0 0 ${size} ${size}" width="${size}" height="${size}" role="img" aria-label="${esc(sub)}">
      ${arcs.map(a => `<path d="${a.d}" fill="${a.color}" class="seg"/>`).join("")}
      <text x="${R}" y="${R - 2}" class="dc">${esc(center)}</text><text x="${R}" y="${R + 16}" class="ds">${esc(sub)}</text></svg>
      <ul class="dlegend">${arcs.map(a => `<li><i style="background:${a.color}"></i>${esc(a.label)}<b>${a.value.toLocaleString()}</b><span>${f1(a.pct)}%</span></li>`).join("")}</ul></div>`;
    bindTips(host, ".seg", i => `<b>${esc(arcs[i].label)}</b><br>${arcs[i].value.toLocaleString()}（${f1(arcs[i].pct)}%）`);
  }

  // 啞鈴圖：rows = [{label, a, b, aLabel, bLabel}]，數值 0–100，50 為勝負線
  function dumbbell(host, { rows, aName, bName, aColor, bColor, lo = 20, hi = 80, note }) {
    const W = 640, rowH = 22, top = 26, left = 70, right = 56, H = top + rows.length * rowH + 22;
    const x = v => left + (Math.max(lo, Math.min(hi, v)) - lo) / (hi - lo) * (W - left - right);
    const ticks = []; for (let t = lo; t <= hi; t += 10) ticks.push(t);
    host.innerHTML = `<div class="chart-legend"><span><i class="dot" style="background:${aColor}"></i>${esc(aName)}</span><span><i class="dot" style="background:${bColor}"></i>${esc(bName)}</span></div>
    <svg viewBox="0 0 ${W} ${H}" class="chart" role="img" aria-label="${esc(aName)} 與 ${esc(bName)} 比較">
      ${ticks.map(t => `<line x1="${x(t)}" x2="${x(t)}" y1="${top - 8}" y2="${H - 18}" class="${t === 50 ? "mid" : "grid"}"/><text x="${x(t)}" y="${H - 4}" class="tick">${t}%</text>`).join("")}
      ${rows.map((r, i) => {
        const y = top + i * rowH + rowH / 2;
        const seg = r.b == null ? "" : `<line x1="${x(r.a)}" x2="${x(r.b)}" y1="${y}" y2="${y}" class="conn"/>`;
        return `<g class="row"><rect x="0" y="${y - rowH / 2}" width="${W}" height="${rowH}" class="hit"/>
          <text x="${left - 8}" y="${y + 4}" class="rl">${esc(r.label)}</text>${seg}
          <circle cx="${x(r.a)}" cy="${y}" r="5" fill="${aColor}" class="pt"/>
          ${r.b == null ? `<text x="${x(r.a) + 10}" y="${y + 4}" class="na">${esc(r.naText || "無綠營對決")}</text>` : `<circle cx="${x(r.b)}" cy="${y}" r="5" fill="${bColor}" class="pt"/>
          <text x="${W - 4}" y="${y + 4}" class="dv">${r.b - r.a >= 0 ? "+" : ""}${f1(r.b - r.a)}</text>`}</g>`;
      }).join("")}
    </svg>${note ? `<p class="hint">${note}</p>` : ""}`;
    bindTips(host, ".row", i => { const r = rows[i]; return `<b>${esc(r.label)}</b><br>${esc(aName)}：${f1(r.a)}%${r.b == null ? "" : `<br>${esc(bName)}：${f1(r.b)}%<br>變化：${r.b - r.a >= 0 ? "+" : ""}${f1(r.b - r.a)} 點`}${r.extra ? `<br><span class="muted">${esc(r.extra)}</span>` : ""}`; });
  }

  // 散布圖：pts = [{label, x, y, color, r}]
  function scatter(host, { pts, xName, yName, xMin = 0, xMax = 100, yMax, xMid, labelIf = () => true, note }) {
    const W = 640, H = 340, L = 54, R = 16, T = 22, B = 40;
    yMax = yMax || Math.max(...pts.map(p => p.y)) * 1.2;
    const X = v => L + (v - xMin) / (xMax - xMin) * (W - L - R), Y = v => T + (1 - v / yMax) * (H - T - B);
    const xt = []; for (let t = xMin; t <= xMax; t += (xMax - xMin) / 5) xt.push(t);
    const yt = [0, yMax / 4, yMax / 2, yMax * 3 / 4];
    host.innerHTML = `<svg viewBox="0 0 ${W} ${H}" class="chart" role="img" aria-label="${esc(xName)} 對 ${esc(yName)}">
      ${yt.map(t => `<line x1="${L}" x2="${W - R}" y1="${Y(t)}" y2="${Y(t)}" class="grid"/><text x="${L - 6}" y="${Y(t) + 4}" class="tick end">${Math.round(t)}</text>`).join("")}
      ${xt.map(t => `<text x="${X(t)}" y="${H - B + 16}" class="tick">${Math.round(t)}%</text>`).join("")}
      ${xMid != null ? `<line x1="${X(xMid)}" x2="${X(xMid)}" y1="${T}" y2="${H - B}" class="mid"/>` : ""}
      <text x="${(L + W - R) / 2}" y="${H - 6}" class="axt">${esc(xName)}</text>
      <text x="14" y="${(T + H - B) / 2}" class="axt" transform="rotate(-90 14 ${(T + H - B) / 2})">${esc(yName)}</text>
      ${pts.map(p => `<circle cx="${X(p.x)}" cy="${Y(p.y)}" r="${p.r || 6}" fill="${p.color}" class="pt bub"/>`).join("")}
      ${pts.filter(labelIf).map(p => { const right = X(p.x) > W * 0.78, off = (p.r || 6) + 3; return `<text x="${X(p.x) + (right ? -off : off)}" y="${Y(p.y) + 4}" class="pl" ${right ? 'text-anchor="end"' : ""}>${esc(p.label)}</text>`; }).join("")}
    </svg>${note ? `<p class="hint">${note}</p>` : ""}`;
    bindTips(host, ".bub", i => `<b>${esc(pts[i].label)}</b><br>${esc(xName)}：${f1(pts[i].x)}%<br>${esc(yName)}：${f1(pts[i].y)}${pts[i].extra ? `<br><span class="muted">${esc(pts[i].extra)}</span>` : ""}`);
  }

  // 分組長條（直式）：groups = [{label, values:[...]}]，series = [{name,color}]
  function bars(host, { groups, series, max, unit = "%", note }) {
    const W = 640, H = 240, L = 40, R = 10, T = 16, B = 34;
    max = max || Math.max(...groups.flatMap(g => g.values)) * 1.15;
    const gw = (W - L - R) / groups.length, bw = Math.min(34, (gw - 18) / series.length);
    const Y = v => T + (1 - v / max) * (H - T - B);
    const marks = [];
    host.innerHTML = `<div class="chart-legend">${series.map(s => `<span><i class="dot" style="background:${s.color}"></i>${esc(s.name)}</span>`).join("")}</div>
    <svg viewBox="0 0 ${W} ${H}" class="chart" role="img" aria-label="分組長條圖">
      ${[0, .25, .5, .75].map(k => `<line x1="${L}" x2="${W - R}" y1="${Y(max * k)}" y2="${Y(max * k)}" class="grid"/><text x="${L - 6}" y="${Y(max * k) + 4}" class="tick end">${Math.round(max * k)}</text>`).join("")}
      ${groups.map((g, gi) => {
        const x0 = L + gi * gw + (gw - bw * series.length - 2 * (series.length - 1)) / 2;
        return g.values.map((v, si) => { marks.push({ g, s: series[si], v }); const x = x0 + si * (bw + 2), y = Y(v);
          return `<path d="M${x},${H - B}V${y + 4}Q${x},${y} ${x + 4},${y}H${x + bw - 4}Q${x + bw},${y} ${x + bw},${y + 4}V${H - B}Z" fill="${series[si].color}" class="bar"/>
            <text x="${x + bw / 2}" y="${y - 4}" class="bv">${f1(v)}</text>`; }).join("")
          + `<text x="${L + gi * gw + gw / 2}" y="${H - B + 18}" class="tick">${esc(g.label)}</text>`;
      }).join("")}
    </svg>${note ? `<p class="hint">${note}</p>` : ""}`;
    bindTips(host, ".bar", i => `<b>${esc(marks[i].g.label)}</b><br>${esc(marks[i].s.name)}：${f1(marks[i].v)}${unit}`);
  }

  // 折線趨勢：xs = 標籤；series = [{name, color, values:[...]}]（null 表示無資料）；最後一點直接標數值
  function lines(host, { xs, series, max, min = 0, unit = "%", note, height = 260, labelEvery = 1, width = 640 }) {
    const W = width, H = height, L = 40, R = 92, T = 14, B = 30;
    const all = series.flatMap(s => s.values).filter(v => v != null);
    max = max || Math.ceil(Math.max(...all) * 1.1 / 10) * 10;
    const X = i => L + i / (xs.length - 1) * (W - L - R), Y = v => T + (1 - (v - min) / (max - min)) * (H - T - B);
    const step = (max - min) / 4, yt = [0, 1, 2, 3, 4].map(k => min + k * step);
    const ends = series.map(s => { const i = s.values.map(v => v != null).lastIndexOf(true); return { s, i, y: Y(s.values[i]) }; }).sort((a, b) => a.y - b.y);
    for (let k = 1; k < ends.length; k++) if (ends[k].y - ends[k - 1].y < 13) ends[k].y = ends[k - 1].y + 13;
    host.innerHTML = `<div class="chart-legend">${series.map(s => `<span><i class="dot" style="background:${s.color}"></i>${esc(s.name)}</span>`).join("")}</div>
    <svg viewBox="0 0 ${W} ${H}" class="chart" role="img" aria-label="趨勢折線圖">
      ${yt.map(t => `<line x1="${L}" x2="${W - R}" y1="${Y(t)}" y2="${Y(t)}" class="grid"/><text x="${L - 6}" y="${Y(t) + 4}" class="tick end">${Math.round(t)}</text>`).join("")}
      ${xs.map((x, i) => (i % labelEvery && i !== xs.length - 1) ? "" : `<text x="${X(i)}" y="${H - B + 16}" class="tick">${esc(x)}</text>`).join("")}
      ${series.map(s => { let d = "", pen = false; s.values.forEach((v, i) => { if (v == null) { pen = false; return; } d += `${pen ? "L" : "M"}${X(i).toFixed(1)},${Y(v).toFixed(1)}`; pen = true; });
        return `<path d="${d}" fill="none" stroke="${s.color}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>`
          + s.values.map((v, i) => v == null ? "" : `<circle cx="${X(i)}" cy="${Y(v)}" r="3" fill="${s.color}" stroke="var(--panel)" stroke-width="1.5"/>`).join(""); }).join("")}
      ${ends.map(e => `<text x="${W - R + 8}" y="${e.y + 4}" class="pl">${esc(e.s.name)} ${f1(e.s.values[e.i])}</text>`).join("")}
      ${xs.map((x, i) => `<rect x="${X(i) - (W - L - R) / (xs.length - 1) / 2}" y="${T}" width="${(W - L - R) / (xs.length - 1)}" height="${H - T - B}" class="hit col"/>`).join("")}
    </svg>${note ? `<p class="hint">${note}</p>` : ""}`;
    bindTips(host, ".col", i => `<b>${esc(xs[i])}</b>` + series.map(s => s.values[i] == null ? "" : `<br><i class="dot" style="background:${s.color}"></i> ${esc(s.name)}：${f1(s.values[i])}${unit}`).join(""));
  }

  // 熱度矩陣：rows = [{label, cells:[{v, text, tip}]}]，cols = 欄名；color(v) 決定底色
  function matrix(host, { rows, cols, color, textColor, note }) {
    host.innerHTML = `<div class="table-scroll"><table class="mtx"><thead><tr><th></th>${cols.map(c => `<th>${esc(c)}</th>`).join("")}</tr></thead><tbody>
      ${rows.map((r, ri) => `<tr><th>${esc(r.label)}</th>${r.cells.map((c, ci) => c.v == null
        ? `<td class="na" data-r="${ri}" data-c="${ci}">${esc(c.text || "—")}</td>`
        : `<td data-r="${ri}" data-c="${ci}" style="background:${color(c.v)};color:${textColor(color(c.v))}">${esc(c.text)}</td>`).join("")}</tr>`).join("")}
    </tbody></table></div>${note ? `<p class="hint">${note}</p>` : ""}`;
    const tip = tipFor(host);
    host.querySelectorAll("td").forEach(td => {
      const r = rows[+td.dataset.r], c = r.cells[+td.dataset.c];
      td.addEventListener("mousemove", e => tip.show(e, `<b>${esc(r.label)}・${esc(cols[+td.dataset.c])}</b><br>${c.tip || esc(c.text || "無資料")}`));
      td.addEventListener("mouseleave", () => tip.hide());
    });
  }

  // 國會半圓：groups = [{label, n, color}]，依序由左到右填色
  function hemicycle(host, { groups, total, majority, note }) {
    const W = 520, H = 280, cx = W / 2, cy = H - 20, rows = 7, r0 = 110, r1 = 240;
    const pts = [];
    const radii = Array.from({ length: rows }, (_, i) => r0 + (r1 - r0) * i / (rows - 1));
    const circ = radii.reduce((a, r) => a + r, 0);
    let left = total;
    radii.forEach((r, i) => {
      const n = i === rows - 1 ? left : Math.round(total * r / circ); left -= n;
      for (let j = 0; j < n; j++) { const a = Math.PI - (n === 1 ? Math.PI / 2 : Math.PI * j / (n - 1)); pts.push({ a, x: cx + r * Math.cos(a), y: cy - r * Math.sin(a) }); }
    });
    pts.sort((p, q) => q.a - p.a);
    let k = 0; const cols = [];
    groups.forEach(g => { for (let i = 0; i < g.n; i++) cols.push(g); });
    host.innerHTML = `<svg viewBox="0 0 ${W} ${H}" class="chart" role="img" aria-label="國會席次半圓圖">
      ${pts.map((p, i) => `<circle cx="${p.x.toFixed(1)}" cy="${p.y.toFixed(1)}" r="7" fill="${cols[i]?.color || "var(--line)"}" class="seat" data-g="${cols[i] ? groups.indexOf(cols[i]) : -1}"/>`).join("")}
      <line x1="${cx}" x2="${cx}" y1="${cy - r1 - 14}" y2="${cy - r0 + 20}" class="mid"/>
      <text x="${cx}" y="${cy - 30}" class="dc" style="font-size:26px;text-anchor:middle;fill:var(--ink);font-weight:700">${majority}</text>
      <text x="${cx}" y="${cy - 10}" class="ds" style="font-size:11px;text-anchor:middle;fill:var(--muted)">過半門檻（共 ${total} 席）</text>
    </svg><div class="chart-legend" style="justify-content:center">${groups.map(g => `<span><i class="dot" style="background:${g.color}"></i>${esc(g.label)} <b style="color:var(--ink)">${g.n}</b></span>`).join("")}</div>${note ? `<p class="hint">${note}</p>` : ""}`;
    const tip = tipFor(host);
    host.querySelectorAll(".seat").forEach(el => { const g = groups[+el.dataset.g]; if (!g) return;
      el.addEventListener("mousemove", e => tip.show(e, `<b>${esc(g.label)}</b><br>${g.n} 席${g.tip ? `<br><span class="muted">${esc(g.tip)}</span>` : ""}`)); el.addEventListener("mouseleave", () => tip.hide()); });
  }

  // 直方圖：hist = {值: 百分比}，標出門檻線
  function histogram(host, { hist, color, threshold, xName, note }) {
    const keys = Object.keys(hist).map(Number).sort((a, b) => a - b);
    const lo = keys[0], hi = keys[keys.length - 1], max = Math.max(...Object.values(hist));
    const W = 640, H = 220, L = 36, R = 10, T = 14, B = 36, bw = (W - L - R) / (hi - lo + 1);
    const X = v => L + (v - lo) * bw, Y = v => T + (1 - v / (max * 1.1)) * (H - T - B);
    const xt = keys.filter(k => k % 5 === 0);
    host.innerHTML = `<svg viewBox="0 0 ${W} ${H}" class="chart" role="img" aria-label="${esc(xName)} 分布">
      ${keys.map(k => `<rect x="${(X(k) + 0.5).toFixed(1)}" y="${Y(hist[k]).toFixed(1)}" width="${Math.max(1, bw - 1).toFixed(1)}" height="${(H - B - Y(hist[k])).toFixed(1)}" fill="${k >= threshold ? color : "var(--line)"}" class="bar" data-k="${k}"/>`).join("")}
      <line x1="${X(threshold)}" x2="${X(threshold)}" y1="${T}" y2="${H - B}" class="mid"/><text x="${X(threshold) + 4}" y="${T + 10}" class="tick" style="text-anchor:start">過半 ${threshold}</text>
      ${xt.map(k => `<text x="${X(k) + bw / 2}" y="${H - B + 16}" class="tick">${k}</text>`).join("")}
      <text x="${(L + W - R) / 2}" y="${H - 4}" class="axt">${esc(xName)}</text></svg>${note ? `<p class="hint">${note}</p>` : ""}`;
    bindTips(host, ".bar", (i, el) => `<b>${el.dataset.k} 席</b><br>機率 ${f1(hist[el.dataset.k])}%`);
  }

  // 橫向排行長條：rows = [{label, v, color, sub, tip}]，v 越小越好時傳 better="low"
  function rankBars(host, { rows, unit = "", ref, refLabel, note }) {
    const W = 640, rowH = 22, L = 150, R = 70, T = 8, H = T + rows.length * rowH + 22;
    const max = Math.max(...rows.map(r => r.v)) * 1.08;
    const X = v => L + v / max * (W - L - R);
    const ticks = []; for (let t = 0; t <= max; t += max > 10 ? 5 : 2) ticks.push(t);
    host.innerHTML = `<svg viewBox="0 0 ${W} ${H}" class="chart" role="img" aria-label="排行長條圖">
      ${ticks.map(t => `<line x1="${X(t)}" x2="${X(t)}" y1="${T}" y2="${H - 20}" class="grid"/><text x="${X(t)}" y="${H - 6}" class="tick">${t}${unit}</text>`).join("")}
      ${ref != null ? `<line x1="${X(ref)}" x2="${X(ref)}" y1="${T}" y2="${H - 20}" class="mid"/><text x="${X(ref) + 4}" y="${T + 10}" class="tick" style="text-anchor:start">${esc(refLabel || "")}</text>` : ""}
      ${rows.map((r, i) => { const y = T + i * rowH, bw = Math.max(2, X(r.v) - L);
        return `<g class="row"><rect x="0" y="${y}" width="${W}" height="${rowH}" class="hit"/>
          <text x="${L - 8}" y="${y + rowH / 2 + 4}" class="rl">${esc(r.label)}</text>
          <path d="M${L},${y + 4}H${L + bw - 4}Q${L + bw},${y + 4} ${L + bw},${y + 8}V${y + rowH - 8}Q${L + bw},${y + rowH - 4} ${L + bw - 4},${y + rowH - 4}H${L}Z" fill="${r.color}"/>
          <text x="${L + bw + 6}" y="${y + rowH / 2 + 4}" class="dv" style="text-anchor:start">${f1(r.v)}${unit}${r.sub ? ` <tspan class="na">${esc(r.sub)}</tspan>` : ""}</text></g>`; }).join("")}
    </svg>${note ? `<p class="hint">${note}</p>` : ""}`;
    bindTips(host, ".row", i => rows[i].tip || `<b>${esc(rows[i].label)}</b><br>${f1(rows[i].v)}${unit}`);
  }

  // 偏差 × 準確度地圖：x = 偏差（負＝高估藍、正＝高估綠），y = 平均誤差（越下越準），點大小 = 筆數
  function biasMap(host, { pts, colorL, colorR, note }) {
    const W = 640, H = 360, L = 46, R = 16, T = 16, B = 44;
    const xm = Math.max(14, ...pts.map(p => Math.abs(p.x))) * 1.05, ym = Math.max(...pts.map(p => p.y)) * 1.12;
    const X = v => L + (v + xm) / (2 * xm) * (W - L - R), Y = v => T + v / ym * (H - T - B);
    const xt = []; for (let t = -Math.floor(xm / 5) * 5; t <= xm; t += 5) xt.push(t);
    const yt = []; for (let t = 0; t <= ym; t += ym > 10 ? 4 : 2) yt.push(t);
    host.innerHTML = `<svg viewBox="0 0 ${W} ${H}" class="chart" role="img" aria-label="民調機構偏差與準確度">
      <rect x="${L}" y="${T}" width="${X(0) - L}" height="${H - T - B}" fill="${colorL}" opacity=".07"/>
      <rect x="${X(0)}" y="${T}" width="${W - R - X(0)}" height="${H - T - B}" fill="${colorR}" opacity=".07"/>
      ${yt.map(t => `<line x1="${L}" x2="${W - R}" y1="${Y(t)}" y2="${Y(t)}" class="grid"/><text x="${L - 6}" y="${Y(t) + 4}" class="tick end">${t}</text>`).join("")}
      ${xt.map(t => `<text x="${X(t)}" y="${H - B + 16}" class="tick">${t > 0 ? "+" : ""}${t}</text>`).join("")}
      <line x1="${X(0)}" x2="${X(0)}" y1="${T}" y2="${H - B}" class="mid"/>
      <text x="${L + 6}" y="${T + 14}" class="axt" style="text-anchor:start">← 高估國民黨</text>
      <text x="${W - R - 6}" y="${T + 14}" class="axt" style="text-anchor:end">高估民進黨 →</text>
      <text x="${(L + W - R) / 2}" y="${H - 8}" class="axt">系統性偏差（綠營二黨得票，百分點）</text>
      <text x="13" y="${(T + H - B) / 2}" class="axt" transform="rotate(-90 13 ${(T + H - B) / 2})">平均誤差（越下方越準）</text>
      ${pts.map(p => `<circle cx="${X(p.x).toFixed(1)}" cy="${Y(p.y).toFixed(1)}" r="${(4 + Math.sqrt(p.n) * 2.6).toFixed(1)}" fill="${p.color}" class="pt bub"/>`).join("")}
      ${pts.filter(p => p.label && (p.n >= 2 || p.y > 9 || p.y < 1.5)).map(p => { const off = 6 + Math.sqrt(p.n) * 2.6, right = X(p.x) > W * 0.72; return `<text x="${(X(p.x) + (right ? -off : off)).toFixed(1)}" y="${(Y(p.y) + 4).toFixed(1)}" class="pl" ${right ? 'text-anchor="end"' : ""}>${esc(p.label)}</text>`; }).join("")}
    </svg>${note ? `<p class="hint">${note}</p>` : ""}`;
    bindTips(host, ".bub", i => pts[i].tip || esc(pts[i].label));
  }

  return { donut, dumbbell, scatter, bars, lines, matrix, hemicycle, histogram, rankBars, biasMap };
})();
