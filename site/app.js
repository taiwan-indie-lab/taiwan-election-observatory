(() => {
const D = window.DATA;
const C = D.counties.counties, F = D.forecast, P = D.polls, AI = D.ai_views;
// 第二意見 AI 的名稱依實際蒐集模型（ai_views.gemini.model，來自蒐集檔 _meta.model）顯示，不寫死
const AI2 = (() => { const m = String(AI?.gemini?.model || ""); return /gemini/i.test(m) ? "Gemini" : /claude|sonnet|opus|haiku/i.test(m) ? "Claude（第二意見）" : "第二意見 AI"; })();
const byId = Object.fromEntries(C.map(c => [c.id, c]));
const $ = s => document.querySelector(s);
const DARK = document.documentElement.dataset.theme === "dark";
{ const b = document.getElementById("theme-btn");
  if (b) { b.textContent = DARK ? "☀ 淺色模式" : "☾ 深色模式"; b.title = "切換網頁主題（會記住你的選擇）";
    b.onclick = () => { localStorage.setItem("theme", DARK ? "light" : "dark"); location.reload(); }; } }
// 政黨色：經 dataviz 驗證器檢查（淺色／深色各自通過色盲與一般視覺分辨門檻）
const PC = DARK ? { DPP: "#6a9a1a", KMT: "#4a74e6", TPP: "#16a5a5", IND: "#8a8a8f" } : { DPP: "#2e8b2e", KMT: "#2547a8", TPP: "#1ba3c6", IND: "#8a8a8f" };
const NEUTRAL = DARK ? "#3a3a3e" : "#e9e7e1";
const PN = { DPP: "民進黨", KMT: "國民黨", TPP: "民眾黨", IND: "無黨籍" };
const PILL1 = { DPP: "民", KMT: "國", TPP: "眾", IND: "無" };  // 政黨小標籤（民進黨／民眾黨避免同字）
const fmt = (v, d = 1) => (v == null ? "—" : Number(v).toFixed(d));
const esc = s => String(s ?? "").replace(/[&<>"]/g, ch => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[ch]));

// ---------- color helpers ----------
const hex = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16));
const mix = (a, b, t) => { const A = hex(a), B = hex(b); return "#" + A.map((x, i) => Math.round(x + (B[i] - x) * t).toString(16).padStart(2, "0")).join(""); };
// t: 0 = 全藍, .5 = 中性, 1 = 全綠
const diverge = t => t < .5 ? mix(PC.KMT, NEUTRAL, t / .5) : mix(NEUTRAL, PC.DPP, (t - .5) / .5);
const seq = t => DARK ? mix("#2a2622", "#e08a5c", t) : mix("#efe6dc", "#8a3b16", t);
const isLight = h => { const [r, g, b] = hex(h); return (r * 299 + g * 587 + b * 114) / 1000 > 165; };

// ---------- state ----------
let sel = [...F.matchups].sort((a, b) => b.likelihood - a.likelihood)[0].id;  // 預設：發生機率最高的情境
let layer = "p2028";
let selCounty = null;
const mu = () => F.matchups.find(m => m.id === sel);

// ---------- hero ----------
$("#asof").textContent = F.as_of;
$("#built").textContent = D.built.replace("T", " ");
const ov = F.overall_dpp_win_prob;
const lean = ov >= 70 ? "賴清德明顯占優" : ov >= 55 ? "賴清德略占優勢" : ov > 45 ? "五五波" : ov > 35 ? "略偏在野" : "在野明顯占優";
$("#hero-line").textContent = lean;
const U = F.matchups.filter(m => m.type === "藍白合"), T3 = F.matchups.filter(m => m.type === "三腳督");
const top2 = [...U].sort((a, b) => b.likelihood - a.likelihood).slice(0, 2).map(m => m.dpp_win_prob).sort((a, b) => a - b);
const rng = a => a.length ? `${fmt(Math.min(...a), 0)}–${fmt(Math.max(...a), 0)}%` : "—";
$("#hero-sub").textContent = `綜合 ${F.matchups.length} 種對決情境（依候選人登錄檔自動產生、依發生機率加權），模型估計賴清德連任機率約 ${fmt(ov, 0)}%。若藍白合由最可能的人選出戰，勝率約 ${rng(top2)}；若破局形成三腳督，則升至 ${rng(T3.slice(0, 2).map(m => m.dpp_win_prob))}。`;
const agg = D.counties.mayor_aggregate_2026;
const seats = C.reduce((a, c) => (a[c.mayor2026.party] = (a[c.mayor2026.party] || 0) + 1, a), {});
$("#kpis").innerHTML = [
  [`${fmt(ov, 0)}%`, "賴清德綜合連任機率"],
  [`${fmt(F.signals.core_dpp_two_party)}%`, "綠營二黨得票（核心估計）"],
  [`${seats.DPP || 0} : ${seats.KMT || 0} : ${seats.IND || 0}`, "2026 縣市長 綠：藍：無"],
  [`${fmt(agg.DPP, 2)} / ${fmt(agg.KMT, 2)}`, "縣市長全國得票 綠 / 藍 (%)"],
].map(([v, l]) => `<div class="kpi"><div class="v">${v}</div><div class="l">${l}</div></div>`).join("");

{ const n = $("#mu-n"); if (n) n.textContent = F.matchups.length; const v = $("#model-ver"); if (v) v.textContent = `2028 預測 ${F.model_version || ""}`; }
// ---------- matchups ----------
function rangeBar(m) {
  const lo = 40, hi = 60, pos = v => Math.max(0, Math.min(100, (v - lo) / (hi - lo) * 100));
  return `<div class="range" title="綠營二黨得票 80% 區間 ${fmt(m.dpp_two_party_p10)}–${fmt(m.dpp_two_party_p90)}%"><div class="axis"></div><div class="mid"></div>
    <div class="band" style="left:${pos(m.dpp_two_party_p10)}%;width:${pos(m.dpp_two_party_p90) - pos(m.dpp_two_party_p10)}%"></div>
    <div class="dot" style="left:${pos(m.dpp_two_party_median)}%"></div></div>`;
}
function renderMatchups() {
  $("#matchups").innerHTML = F.matchups.map(m => {
    const lk = m.likelihood;
    return `<button class="mu ${m.id === sel ? "on" : ""}" data-id="${m.id}">
      <div class="t">${m.type}　·　情境機率 ${lk < 0.01 ? "<1" : Math.round(lk * 100)}%</div>
      <div class="n">${esc(m.label)}</div>
      <div class="p"><span>賴清德 <b style="color:var(--dpp)">${fmt(m.dpp_win_prob, 0)}%</b></span><span>${esc(m.opp)} <b style="color:var(--kmt)">${fmt(100 - m.dpp_win_prob, 0)}%</b></span></div>
      <div class="prob"><i style="width:${m.dpp_win_prob}%"></i></div>
      ${rangeBar(m)}
      <div class="note">${esc(m.note)}</div></button>`;
  }).join("");
  document.querySelectorAll(".mu").forEach(b => b.onclick = () => { sel = b.dataset.id; layer = "p2028"; renderMatchups(); renderTabs(); renderMap(); renderDetail(); renderRegions(); renderStructure(); renderBubble(); });
}

// ---------- what-if（常態近似） ----------
const P24 = P.elections_baseline["2024_president"];
const SW = D.scenarios.signal_weights;
const Phi = x => { const t = 1 / (1 + .2316419 * Math.abs(x)), d = .3989423 * Math.exp(-x * x / 2), p = d * t * (.3193815 + t * (-.3565638 + t * (1.781478 + t * (-1.821256 + t * 1.330274)))); return x > 0 ? 1 - p : p; };
// 預設值與模型一致：滿意度用模型採用的近期多家平均、候選人效應用發生機率最高的藍白合情境
const TOPU = [...F.matchups].filter(m => m.type === "藍白合").sort((a, b) => b.likelihood - a.likelihood)[0];
const S = { trans: D.scenarios.tpp_transfer.to_opp * 100, appr: Math.round((F.signals.approval_avg ?? P.approval[0].value) * 2) / 2, cand: TOPU?.opp_effect ?? 0.3, local: SW.local };
function whatif() {
  const toOpp = S.trans / 100, toD = Math.max(0, 1 - toOpp - D.scenarios.tpp_transfer.abstain);
  const tp = (d, k, t) => (d + t * toD) / (d + t * toD + k + t * toOpp) * 100;
  const fund = tp(P24.DPP, P24.KMT, P24.TPP) + (F.signals.cohort_drift || 0);  // 與模型相同：加上世代替換修正
  const appr = 50 + D.scenarios.approval_slope * (S.appr - 50);
  const FW = F.signals.weights, sumF = FW.fund + FW.poll + FW.appr + FW.local + (FW.acad || 0);
  const pollW = FW.poll / sumF * (SW.fund + SW.poll + SW.appr + SW.local + (SW.acad || 0));
  const w = { fund: SW.fund, poll: pollW, appr: SW.appr, local: S.local, acad: SW.acad || 0 };
  const W = w.fund + w.poll + w.appr + w.local + w.acad;
  const core = (w.fund * fund + w.poll * F.signals.poll + w.appr * appr + w.local * F.signals.local + w.acad * (F.signals.acad || 50)) / W - S.cand;
  const p = Phi((core - 50) / D.scenarios.national_sd) * 100;
  $("#o-trans").textContent = `${S.trans}%`; $("#o-appr").textContent = `${S.appr}%`;
  $("#o-cand").textContent = `${S.cand > 0 ? "+" : ""}${S.cand.toFixed(1)}`; $("#o-local").textContent = S.local.toFixed(2);
  clearTimeout(whatif.t); whatif.t = setTimeout(() => { const r = seatSim(core, false), el = $("#whatif-seats"); if (r && el) el.innerHTML = `同一情境下的 2028 立委：民進黨中位 <b>${r.med}</b> 席（80% 區間 ${r.p10}–${r.p90}），單獨過半（${F.legislative.majority} 席）機率 <b style="color:${r.maj >= 50 ? "var(--dpp)" : "var(--kmt)"}">${r.maj.toFixed(0)}%</b>、藍白合計過半 ${r.omaj.toFixed(0)}%`; }, 120);
  $("#whatif-out").innerHTML = `藍白合情境下，賴清德勝率 <b style="color:${p >= 50 ? "var(--dpp)" : "var(--kmt)"}">${p.toFixed(0)}%</b>　（綠營二黨得票 ${core.toFixed(1)}%；基本盤訊號 ${fund.toFixed(1)}%、滿意度訊號 ${appr.toFixed(1)}%）`;
}
[["trans", "#s-trans"], ["appr", "#s-appr"], ["cand", "#s-cand"], ["local", "#s-local"]].forEach(([k, id]) => {
  const el = $(id); el.value = S[k]; el.oninput = () => { S[k] = parseFloat(el.value); whatif(); };
});

// ---------- map ----------
const pvis = Object.values(F.county_pvi);
const DG = D.demographics;
const popMax = Math.max(...C.map(c => c.population_10k));
const LAYERS = {
  p2028: { group: "預測與基本盤", name: () => `2028 勝率（${mu().opp}）`, val: c => mu().county_dpp_prob[c.id], color: v => diverge(v / 100), lab: v => `綠 ${fmt(v, 0)}%`, legend: ["藍營勝", "綠營勝"], grad: [0, 1] },
  m2026: { group: "預測與基本盤", name: () => "2026 縣市長", val: c => c.mayor2026.share, color: (v, c) => mix("#ffffff", PC[c.mayor2026.party], .55 + (v - 37) / 60), lab: (v, c) => `${c.mayor2026.winner}` },
  p2024: { group: "預測與基本盤", name: () => "2024 總統", val: c => c.pres2024, color: v => { const k = Object.entries(v).sort((a, b) => b[1] - a[1]); return mix("#ffffff", PC[k[0][0]], Math.min(1, .45 + (k[0][1] - k[1][1]) / 30)); }, lab: v => { const k = Object.entries(v).sort((a, b) => b[1] - a[1])[0]; return `${PN[k[0]].slice(0, 1)} ${fmt(k[1], 0)}%`; } },
  pvi: { group: "預測與基本盤", name: () => "政治傾向 PVI", val: c => F.county_pvi[c.id], color: v => diverge(.5 + Math.max(-.5, Math.min(.5, v / 24))), lab: v => `${v > 0 ? "綠+" : "藍+"}${fmt(Math.abs(v), 0)}`, legend: ["偏藍", "偏綠"], grad: [0, 1] },
  pop: { group: "選民結構", name: () => "人口", val: c => c.population_10k, color: v => seq(Math.sqrt(v / popMax)), lab: v => `${fmt(v, 0)} 萬`, legend: ["人少", "人多"], seq: true },
  age65: { group: "選民結構", name: () => "高齡（65+）", val: c => DG?.county[c.id]?.age65, color: v => seq(Math.max(0, (v - 14) / 11)), lab: v => `${fmt(v, 1)}%`, legend: ["較年輕", "較高齡"], seq: true },
  hakka: { group: "選民結構", name: () => "客家", val: c => DG?.county[c.id]?.hakka, color: v => seq(Math.sqrt(v / 75)), lab: v => `${fmt(v, 0)}%`, legend: ["少", "多"], seq: true },
  indig: { group: "選民結構", name: () => "原住民", val: c => DG?.county[c.id]?.indigenous, color: v => seq(Math.sqrt(v / 40)), lab: v => `${fmt(v, 1)}%`, legend: ["少", "多"], seq: true },
  cvote: { name: () => "議員得票（綠 vs 藍）", group: "議員",
    val: c => { const v = c.council_vote2026?.share || {}; const d = v.DPP || 0, k = v.KMT || 0; return d + k >= 25 && d && k ? d / (d + k) * 100 : null; },
    color: v => diverge(Math.max(0, Math.min(1, (v - 20) / 60))), lab: v => v == null ? "藍綠<25%" : `綠${fmt(v, 0)}%`, legend: ["國民黨得票較多", "民進黨得票較多"], grad: [0, 1],
    tip: c => { const v = c.council_vote2026?.share || {}; return `議員政黨得票：民進黨 ${v.DPP ?? 0}%、國民黨 ${v.KMT ?? 0}%、民眾黨 ${v.TPP ?? 0}%、無黨籍 ${v.IND ?? 0}%`; } },
  cseat: { name: () => "議會最大黨", group: "議員",
    val: c => { const s = c.council2026 || {}; const e = ["KMT", "DPP", "TPP", "IND"].map(k => [k, s[k] || 0]).sort((a, b) => b[1] - a[1])[0]; return { party: e[0], n: e[1], share: e[1] / s.total, s }; },
    color: v => mix(NEUTRAL, PC[v.party], Math.min(1, 0.35 + v.share * 1.3)), lab: v => `${PILL1[v.party]}${v.n}/${v.s.total}`,
    tip: c => { const s = c.council2026 || {}; return `議員席次（共 ${s.total}）：國民黨 ${s.KMT ?? "未列"}、民進黨 ${s.DPP ?? "未列"}、民眾黨 ${s.TPP ?? "未列"}、無黨籍 ${s.IND ?? "未列"}`; } },
  cchg: { name: () => "議員席次變化 2022→26", group: "議員",
    val: c => { const a = c.council2022, b = c.council2026; if (!a || !b) return null; return ((b.DPP || 0) - (b.KMT || 0)) - ((a.DPP || 0) - (a.KMT || 0)); },
    color: v => diverge(.5 + Math.max(-.5, Math.min(.5, v / 12))), lab: v => v == null ? "—" : v === 0 ? "持平" : `${v > 0 ? "綠" : "藍"}+${Math.abs(v)}`, legend: ["國民黨淨增", "民進黨淨增"], grad: [0, 1],
    tip: c => { const a = c.council2022 || {}, b = c.council2026 || {}; return `民進黨 ${a.DPP ?? 0}→${b.DPP ?? 0}、國民黨 ${a.KMT ?? 0}→${b.KMT ?? 0}、民眾黨 ${a.TPP ?? 0}→${b.TPP ?? "未列"}<br>（綠席−藍席）的變化`; } },
  cind: { name: () => "議員無黨籍得票", group: "議員",
    val: c => c.council_vote2026?.share?.IND ?? null, color: v => seq(Math.min(1, v / 70)), lab: v => `${fmt(v, 0)}%`, legend: ["政黨化高", "地方派系／無黨籍強"], seq: true,
    tip: c => `無黨籍及未經政黨推薦得票 ${c.council_vote2026?.share?.IND ?? 0}%：越高代表地方派系越強、政黨標籤越弱` },
  vkmt: { name: () => "國民黨村里組織密度", group: "村里長",
    val: c => { const v = c.village2026; return v ? (v.KMT || 0) / v.total * 100 : null; },
    color: v => mix(NEUTRAL, PC.KMT, Math.min(1, Math.sqrt(v / 45))), lab: v => `${fmt(v, v < 10 ? 1 : 0)}%`, legend: ["少", "國民黨掛牌村里長比例高"], gradFn: t => mix(NEUTRAL, PC.KMT, t),
    tip: c => { const v = c.village2026 || {}; return `村里長共 ${v.total} 位：國民黨 ${v.KMT ?? "未列"}、民進黨 ${v.DPP ?? "未列"}、無黨籍 ${v.IND ?? "未列"}<br>國民黨掛牌比例＝國民黨村里長 ÷ 全部村里`; } },
  vbg: { name: () => "掛牌村里長 綠 vs 藍", group: "村里長",
    val: c => { const v = c.village2026 || {}; const d = v.DPP || 0, k = v.KMT || 0; return d + k >= 6 ? d / (d + k) * 100 : null; },
    color: v => diverge(Math.max(0, Math.min(1, v / 100))), lab: (v, c) => { const x = c.village2026 || {}; return v == null ? `藍${x.KMT || 0}・綠${x.DPP || 0}` : `綠${fmt(v, 0)}%`; },
    legend: ["國民黨掛牌較多", "民進黨掛牌較多"], grad: [0, 1],
    tip: c => { const v = c.village2026 || {}; return `掛牌村里長：國民黨 ${v.KMT ?? 0}、民進黨 ${v.DPP ?? 0}${(v.KMT || 0) + (v.DPP || 0) < 6 ? "<br>掛牌人數太少，不計比例" : ""}`; } },
  vind: { name: () => "村里長無黨籍比例", group: "村里長",
    val: c => { const v = c.village2026; return v ? (v.IND || 0) / v.total * 100 : null; },
    color: v => seq(Math.max(0, Math.min(1, (v - 50) / 50))), lab: v => `${fmt(v, 0)}%`, legend: ["政黨掛牌多", "幾乎全是無黨籍"], seq: true,
    tip: c => { const v = c.village2026 || {}; return `無黨籍村里長 ${v.IND ?? 0} / ${v.total}` ; } },
  twn: { name: () => "鄉鎮市長最大黨", group: "村里長",
    val: c => { const t = c.township2026; if (!t) return null; const e = ["KMT", "DPP", "IND"].map(k => [k, t[k] || 0]).sort((a, b) => b[1] - a[1])[0]; return { party: e[0], n: e[1], share: e[1] / t.total, t }; },
    color: v => mix(NEUTRAL, PC[v.party], Math.min(1, 0.35 + v.share * 1.1)), lab: v => v == null ? "無鄉鎮" : `${PILL1[v.party]}${v.n}/${v.t.total}`,
    tip: c => { const t = c.township2026; return t ? `鄉鎮市長共 ${t.total} 席：國民黨 ${t.KMT}、民進黨 ${t.DPP}、無黨籍 ${t.IND}` : "此縣市沒有鄉鎮市長選舉（直轄市與省轄市的區長為官派）"; } },
  resid: { group: "預測與基本盤", name: () => "超額表現", val: c => F.demography?.county[c.id]?.residual, color: v => diverge(.5 + Math.max(-.5, Math.min(.5, v / 12))), lab: v => `${v > 0 ? "綠+" : "藍+"}${fmt(Math.abs(v), 1)}`, legend: ["藍營超出結構", "綠營超出結構"], grad: [0, 1] },
};
window.showLayer = k => { layer = k; renderTabs(); renderMap(); document.querySelector("#map").scrollIntoView({ behavior: "smooth" }); };
function renderTabs() {
  const GROUPS = ["預測與基本盤", "選民結構", "議員", "村里長"];
  $("#layer-tabs").innerHTML = `<div class="tab-row"><span class="tab-sep">縣市</span>${ctySelect(selCounty, "map-sel")}<span class="hint" style="margin:0">也可以直接點地圖</span></div>` + GROUPS.map(g => `<div class="tab-row"><span class="tab-sep">${g}</span>${Object.entries(LAYERS).filter(([, L]) => L.group === g).map(([k, L]) => `<button class="${k === layer ? "on" : ""}" data-k="${k}">${esc(L.name())}</button>`).join("")}</div>`).join("");
  document.querySelectorAll("#layer-tabs button").forEach(b => b.onclick = () => { layer = b.dataset.k; renderTabs(); renderMap(); });
  $("#map-sel").onchange = e => pickCounty(e.target.value);
}
function renderMap() {
  const L = LAYERS[layer];
  { const ms = document.getElementById("map-sel"); if (ms && selCounty) ms.value = selCounty; }
  const G = window.TW_GEO;
  const SHORT = { HSC: "竹市", HSZ: "竹縣", CYI: "嘉市", CYQ: "嘉縣" };
  const SMALL = new Set(["TPE", "HSC", "CYI", "KEE"]);
  const LABEL_OFF = { TPE: [-2, -2], NTPC: [-16, 44], KEE: [8, -4], HSC: [-10, 0], CYI: [-12, 0], CHA: [-4, 0], YUN: [-6, 0], TNN: [-6, 4], KHH: [-14, -10], PEN: [8, 0] };
  const cells = C.map(c => {
    const v = L.val(c), bg = v == null ? NEUTRAL : L.color(v, c), b = G.bbox[c.id];
    const [ox, oy] = LABEL_OFF[c.id] || [0, 0];
    const cx = (b[0] + b[2]) / 2 + ox, cy = (b[1] + b[3]) / 2 + oy, txt = isLight(bg) ? "#1d1d1f" : "#fff";
    return { c, v, bg, cx, cy, txt };
  });
  $("#tilemap").innerHTML = `<svg class="twmap" viewBox="${G.viewBox.join(" ")}" role="img" aria-label="台灣縣市地圖：${esc(L.name())}">
    ${G.insets.map(i => `<rect class="inset" x="${i.box[0]}" y="${i.box[1]}" width="${i.box[2]}" height="${i.box[3]}" rx="6"/><text class="inset-t" x="${i.box[0] + 6}" y="${i.box[1] + 12}">${byId[i.id].name}</text>`).join("")}
    ${cells.map(x => `<path class="cty ${x.c.id === selCounty ? "sel" : ""}" data-id="${x.c.id}" d="${G.paths[x.c.id]}" fill="${x.bg}" tabindex="0"><title>${x.c.name}：${esc(L.lab(x.v, x.c))}</title></path>`).join("")}
    ${cells.filter(x => !["KIN", "LIE"].includes(x.c.id)).map(x => `<text class="lab ${SMALL.has(x.c.id) ? "sm" : ""}" x="${x.cx.toFixed(1)}" y="${x.cy.toFixed(1)}" fill="${x.txt}">${SHORT[x.c.id] || x.c.name.slice(0, 2)}${SMALL.has(x.c.id) && x.c.id !== "TPE" ? "" : `<tspan x="${x.cx.toFixed(1)}" dy="${x.c.id === "TPE" ? 10 : 12}" ${x.c.id === "TPE" ? 'style="font-size:9px"' : ""}>${esc(L.lab(x.v, x.c))}</tspan>`}</text>`).join("")}
  </svg><div class="maptip" id="maptip" hidden></div><p class="hint" style="margin:4px 0 0">地圖：${esc(G.attribution)}；金門、連江以小框放大顯示（金門小框不含烏坵）。</p>`;
  const tip = $("#maptip");
  document.querySelectorAll("#tilemap .twmap .cty[data-id]").forEach(el => {
    const c = byId[el.dataset.id], v = L.val(c);
    el.onclick = () => { selCounty = c.id; legSel = null; cSel = null; cPick = null; dSel = null; renderMap(); renderDetail(); renderDistrict(); renderDistrictTable(); renderCouncilMap(); };
    el.onkeydown = e => { if (e.key === "Enter") el.onclick(); };
    el.onmousemove = e => {
      const r = $("#tilemap").getBoundingClientRect();
      tip.hidden = false; tip.style.left = (e.clientX - r.left + 14) + "px"; tip.style.top = (e.clientY - r.top + 10) + "px";
      tip.innerHTML = `<b>${c.name}</b><br>${esc(L.name())}：${esc(L.lab(v, c))}${L.tip ? `<br>${L.tip(c)}` : ""}<br><span class="muted">2026 縣市長：${esc(c.mayor2026.winner)}（${PN[c.mayor2026.party]}）</span>`;
    };
    el.onmouseleave = () => { tip.hidden = true; };
  });
  if (L.legend) {
    const g = L.gradFn ? `linear-gradient(90deg,${L.gradFn(0)},${L.gradFn(1)})` : L.seq ? `linear-gradient(90deg,${seq(0)},${seq(1)})` : `linear-gradient(90deg,${diverge(0)},${diverge(.5)},${diverge(1)})`;
    $("#legend").innerHTML = `<span>${L.legend[0]}</span><span class="grad" style="background:${g}"></span><span>${L.legend[1]}</span>`;
  } else {
    $("#legend").innerHTML = Object.entries(PN).map(([k, n]) => `<span><span class="pill" style="background:${PC[k]}">&nbsp;</span>${n}</span>`).join("") + "<span>（顏色深淺 = 得票領先幅度）</span>";
  }
}
function stack(obj) {
  return `<div class="stack">${Object.entries(obj).map(([k, v]) => `<span style="width:${v}%;background:${PC[k]}">${PILL1[k]} ${fmt(v, 1)}</span>`).join("")}</div>`;
}
function renderDetail() {
  if (!selCounty) return;
  const c = byId[selCounty], m = c.mayor2026, totalPop = C.reduce((a, x) => a + x.population_10k, 0);
  const prob = mu().county_dpp_prob[c.id], pvi = F.county_pvi[c.id];
  $("#detail").innerHTML = `<h3>${c.name}</h3><div class="hint">${c.region} · ${c.urban}</div>
    <dl class="dl">
      <dt>人口</dt><dd>${fmt(c.population_10k, 1)} 萬（占全國 ${fmt(c.population_10k / totalPop * 100, 1)}%）</dd>
      <dt>政治傾向</dt><dd>${pvi > 0 ? "偏綠" : "偏藍"} ${fmt(Math.abs(pvi), 1)} 個百分點（相對全國）</dd>
      <dt>2026 縣市長</dt><dd><span class="pill" style="background:${PC[m.party]}">${PN[m.party]}</span>${esc(m.winner)} ${fmt(m.share, 2)}% vs ${esc(m.opp)}（${PN[m.opp_party]}）${fmt(m.opp_share, 2)}%
        ${m.flip ? `<span class="flip">　翻轉</span>` : ""}${m.pending ? `<div class="pend">⚠ 差距在驗票門檻內，結果可能變動</div>` : ""}</dd>
      <dt>投票率</dt><dd>${fmt(m.turnout, 2)}%</dd>
      <dt>議會席次</dt><dd>${["KMT", "DPP", "TPP", "IND"].filter(k => c.council2026?.[k]).map(k => `${PILL1[k]} ${c.council2026[k]}`).join("、")}（共 ${c.council2026?.total ?? "—"} 席）<br><span class="hint" style="margin:0">2022：${["KMT", "DPP", "TPP", "IND"].filter(k => c.council2022?.[k]).map(k => `${PILL1[k]} ${c.council2022[k]}`).join("、")}</span></dd>
      <dt>村里長</dt><dd>${c.village2026 ? `共 ${c.village2026.total}：國 ${c.village2026.KMT ?? "未列"}、民 ${c.village2026.DPP ?? "未列"}、無 ${c.village2026.IND ?? "未列"}` : "—"}${c.township2026 ? `<br><span class="hint" style="margin:0">鄉鎮市長 ${c.township2026.total}：國 ${c.township2026.KMT}、民 ${c.township2026.DPP}、無 ${c.township2026.IND}</span>` : ""}</dd>
      <dt>議員得票</dt><dd>${c.council_vote2026 ? stack(Object.fromEntries(["DPP", "KMT", "TPP", "IND"].map(k => [k, c.council_vote2026.share[k] || 0]))) : "—"}</dd>
      <dt>2028 預測</dt><dd>${esc(mu().label)}：賴清德在此縣市勝出機率 <b>${fmt(prob, 0)}%</b></dd>
    </dl>
    <div class="hint" style="margin:0 0 4px">2024 總統得票（中選會）</div>${stack(c.pres2024)}
    ${m.note ? `<p class="hint" style="margin-top:12px">${esc(m.note)}</p>` : ""}`;
}
function renderRegions() {
  const regions = {};
  const tot = C.reduce((a, c) => a + c.population_10k, 0);
  C.forEach(c => {
    const r = regions[c.region] ??= { pop: 0, D: 0, K: 0, O: 0, p: 0 };
    r.pop += c.population_10k; r.p += mu().county_dpp_prob[c.id] * c.population_10k;
    const pt = c.mayor2026.party; pt === "DPP" ? r.D++ : pt === "KMT" ? r.K++ : r.O++;
  });
  $("#region-table").innerHTML = `<h3>區域人口與版圖</h3><div class="table-scroll"><table><tr><th>區域</th><th>人口（萬）</th><th>占全國</th><th>2026 縣市長 綠/藍/其他</th><th>2028 綠勝縣市機率（人口加權）</th></tr>
    ${Object.entries(regions).map(([k, r]) => `<tr><td>${k}</td><td>${fmt(r.pop, 0)}</td><td>${fmt(r.pop / tot * 100, 1)}%</td><td>${r.D} / ${r.K} / ${r.O}</td><td>${fmt(r.p / r.pop, 0)}%</td></tr>`).join("")}</table></div>
    <p class="hint">北部（雙北桃竹基）人口占約 ${fmt(C.filter(c => ["TPE", "NTPC", "TYN", "HSC", "HSZ", "KEE"].includes(c.id)).reduce((a, c) => a + c.population_10k, 0) / tot * 100, 0)}%，是在野的人口優勢區；綠營靠雲嘉南高屏的深厚優勢抵銷。2028 的勝負關鍵帶：台中、彰化、新北、桃園、基隆、澎湖。</p>`;
}

// ---------- local results ----------
function hbar(obj, order) {
  const tot = Object.values(obj).reduce((a, b) => a + b, 0);
  return `<div class="hbar">${order.filter(k => obj[k]).map(k => `<span style="width:${obj[k] / tot * 100}%;background:${PC[k] || "#8a8a8f"}">${obj[k]}</span>`).join("")}</div>`;
}
$("#seat-bar").innerHTML = `<div class="hint">2022：國民黨 14、民進黨 5、民眾黨 1、無黨籍 2 → 2026：國民黨 ${seats.KMT}、民進黨 ${seats.DPP}、無黨籍 ${seats.IND}</div>`;
$("#flip-list").innerHTML = `<h3 style="margin-top:14px">翻轉縣市（${C.filter(c => c.mayor2026.flip).length}）</h3><div class="flips">${C.filter(c => c.mayor2026.flip).map(c => `<span><span class="pill" style="background:${PC[c.mayor2026.party]}">${PILL1[c.mayor2026.party]}</span>${c.name}</span>`).join("")}</div>`;
const cc = D.counties.councils2026;
const maxc = Math.max(...Object.values(cc.by_party));
$("#council-bar").innerHTML = Object.entries(cc.by_party).map(([k, v]) => {
  const ch = cc.change_vs_2022[k];
  return `<div class="cbar"><span>${PN[k] || "無黨及其他"}</span><div class="track"><i style="width:${v / maxc * 100}%;background:${PC[k] || "#8a8a8f"}"></i></div><span>${v}${ch != null ? ` <small style="color:var(--muted)">${ch > 0 ? "+" : ""}${ch}</small>` : ""}</span></div>`;
}).join("") + `<div class="hint">直轄市議員：綠 ${cc.municipal_381.DPP}、藍 ${cc.municipal_381.KMT}、白 ${cc.municipal_381.TPP}；縣市議員：藍 ${cc.county_538.KMT}、綠 ${cc.county_538.DPP}、白 ${cc.county_538.TPP}</div>`;
$("#grassroots").textContent = D.counties.grassroots_note;
$("#mayor-table").innerHTML = `<tr><th>縣市</th><th>當選人</th><th>得票率</th><th>主要對手</th><th>得票率</th><th>差距</th><th>投票率</th><th></th></tr>` +
  [...C].sort((a, b) => (a.mayor2026.share - a.mayor2026.opp_share) - (b.mayor2026.share - b.mayor2026.opp_share)).map(c => {
    const m = c.mayor2026;
    return `<tr><td>${c.name}</td><td><span class="pill" style="background:${PC[m.party]}">${PILL1[m.party]}</span>${esc(m.winner)}</td><td>${fmt(m.share, 2)}%</td>
      <td><span class="pill" style="background:${PC[m.opp_party]}">${PILL1[m.opp_party]}</span>${esc(m.opp)}</td><td>${fmt(m.opp_share, 2)}%</td><td>${fmt(m.share - m.opp_share, 2)}</td><td>${fmt(m.turnout, 1)}%</td>
      <td>${m.flip ? '<span class="flip">翻轉</span>' : ""} ${m.pending ? '<span class="pend">待驗票</span>' : ""}</td></tr>`;
  }).join("");

// ---------- 選民結構 ----------
function renderVoters() {
  const DM = F.demography; if (!DM || !DG) return;
  const co = DM.cohort, pid = DG.party_id_trend.points.at(-1);
  $("#voter-kpis").innerHTML = [
    [`${fmt(DG.national.age65.value, 2)}%`, `65 歲以上人口（${DG.national.age65.as_of}，超高齡社會）`],
    [`約 ${Math.round(DG.cohort_2028.new_voters_20plus / 1e4)} 萬`, "2028 新增選民（20 歲制）"],
    [`${co.drift_tpp_share_age20 > 0 ? "+" : ""}${fmt(co.drift_tpp_share_age20, 1)}`, "世代替換對白營得票（百分點）"],
    [`${fmt(pid.neutral, 1)}%`, `中立無政黨傾向（政大 ${pid.date}）`],
  ].map(([v, l]) => `<div class="kpi"><div class="v">${v}</div><div class="l">${l}</div></div>`).join("");
  const AV = DM.age_vote_calibrated;
  $("#age-chart").innerHTML = Object.entries(AV).map(([b, v]) => `<div class="agerow"><span>${b}</span>${stack(v)}<span title="藍白合下綠營二黨得票">綠 ${fmt(DM.age_two_party_unified[b], 1)}%</span></div>`).join("")
    + `<p class="hint">右欄＝藍白合時綠營的二黨得票。年輕世代大量投給白營，但若白營選民依假設流向整合，各年齡層綠營二黨得票都在 45–49%，<b>70 歲以上最低（約 45%）</b>。<br>${esc(DG.age_vote_2024._note)}</p>`;
  const fmtS = a => `綠 ${fmt(a[0], 1)}／藍 ${fmt(a[1], 1)}／白 ${fmt(a[2], 1)}`;
  $("#cohort").innerHTML = `<table><tr><th>情境</th><th>三黨得票（%）</th></tr>
    <tr><td>2024 實際</td><td>${fmtS(co.base_2024)}</td></tr>
    <tr><td>2028（20 歲投票）</td><td>${fmtS(co["2028_age20"])}</td></tr>
    <tr><td>2028（若 18 歲投票）</td><td>${fmtS(co["2028_age18"])}</td></tr></table>
    <p style="margin-top:12px">約 80 萬名高齡選民凋零、約 83 萬名年輕選民進場（若 18 歲投票再加約 39 萬）。結果：<b>藍營流失約 ${fmt(co.base_2024[1] - co["2028_age20"][1], 1)} 點、白營增加約 ${fmt(co.drift_tpp_share_age20, 1)} 點</b>；藍白合下綠營的二黨得票幾乎不變（${co.drift_two_party_age20 >= 0 ? "+" : ""}${fmt(co.drift_two_party_age20, 2)}）。</p>
    <p class="hint">含意：人口變化本身不改變藍綠大勢，但會<b>提高民眾黨在藍白合談判中的籌碼</b>；若合作破局，白營的基本盤也更大。新選民傾向與死亡年齡分布為假設值，見 data/demographics.json。</p>`;
  const rc = DM.regression.coef;
  const CN = { age65: ["高齡比例", "每多 1 個百分點"], hakka: ["客家比例", "每多 1 個百分點"], indigenous: ["原住民比例", "每多 1 個百分點"], south: ["南部（雲嘉南高屏）", "相對其他地區"], kinma: ["金門、連江", "相對其他地區"] };
  const rows = C.map(c => ({ c, d: DG.county[c.id], r: DM.county[c.id] })).filter(x => x.d && x.r).sort((a, b) => b.r.residual - a.r.residual);
  const sg = v => `<span style="color:${v >= 0 ? "var(--dpp)" : "var(--kmt)"}">${v >= 0 ? "綠+" : "藍+"}${fmt(Math.abs(v), 1)}</span>`;
  $("#regress").innerHTML = `<p>以 22 縣市的綜合政治傾向為依變數、選舉人數加權，人口結構與地域可解釋 <b>${Math.round(DM.regression.r2_weighted * 100)}%</b> 的差異（R²）。係數（正值偏綠、負值偏藍，單位：傾向百分點）：</p>
    <div class="coef">${Object.entries(CN).map(([k, [n, u]]) => `<div>${n}<b style="color:${rc[k] >= 0 ? "var(--dpp)" : "var(--kmt)"}">${rc[k] > 0 ? "+" : ""}${fmt(rc[k], k === "south" || k === "kinma" ? 1 : 2)}</b><span class="hint" style="margin:0">${u}</span></div>`).join("")}</div>
    <div class="table-scroll"><table><tr><th>縣市</th><th>65+</th><th>客家</th><th>原住民</th><th>結構預期傾向</th><th>實際綜合傾向</th><th>超額表現</th></tr>
    ${rows.map(x => `<tr><td>${x.c.name}</td><td>${fmt(x.d.age65, 1)}%</td><td>${fmt(x.d.hakka, 0)}%</td><td>${fmt(x.d.indigenous, 1)}%</td><td>${sg(x.r.fitted)}</td><td>${sg(F.county_pvi[x.c.id])}</td><td><b>${sg(x.r.residual)}</b></td></tr>`).join("")}</table></div>
    <p class="hint">「超額表現」＝實際傾向減去人口結構預期，代表人口結構以外的因素（地方經營、派系、候選人）。例如宜蘭比結構預期更偏綠、嘉義市與花蓮更偏藍。只有 22 個樣本、6 個變數，可能過度配適，請把係數視為描述而非因果。資料皆為官方數字：高齡與原住民比例為內政部戶政司 2025 年 12 月底，客家比例為客委會 110 年調查。</p>`;
}

// ---------- v1.1 結構模擬：戰場與縣市結構指數 ----------
const CD = F.county_detail || {};
const COMPN = { pvi24: "2024總統PVI", mayor26: "2026縣市長得票差", council26: "2026議員政黨得票", grassroots26: "2026基層掛牌席次" };
const CBW = D.scenarios.county_blend || {};
const blendText = () => { const w = CBW.weights || {}, sh = { mayor26: CBW.mayor_shrink, council26: CBW.council_shrink, grassroots26: CBW.grass_shrink };
  return Object.keys(w).filter(k => COMPN[k]).map(k => `${COMPN[k]} ×${Math.round(w[k] * 100)}%${sh[k] != null ? `（收縮 ${sh[k]}）` : ""}`).join(" + "); };
function renderStructure() {
  const rows = C.map(c => ({ c, d: CD[c.id] })).filter(x => x.d).sort((a, b) => b.d.battleground - a.d.battleground);
  const signed = v => v == null ? "—" : `<span style="color:${v >= 0 ? "var(--dpp)" : "var(--kmt)"}">${v >= 0 ? "綠+" : "藍+"}${fmt(Math.abs(v), 1)}</span>`;
  $("#structure").innerHTML = `<h3>縣市結構模擬（${esc(mu().label)}）</h3>
    <p class="hint">縣市傾向 = ${blendText()}；相對全國的差距，缺項的縣市以其餘項目重新加權；選舉人數依 2026 投票率調整。戰場指數 = 勝負接近程度 × 選舉人數。</p>
    <div class="table-scroll"><table><tr><th>戰場排名</th><th>縣市</th><th>選舉人（萬，投票率調整）</th><th>2026 勝負差</th><th>${COMPN.pvi24}</th><th>${COMPN.mayor26}</th><th>${COMPN.council26}</th><th>${COMPN.grassroots26}</th><th>綜合傾向</th><th>綠勝機率</th><th>戰場指數</th></tr>
    ${rows.map((x, i) => `<tr><td>${i + 1}</td><td>${x.c.name}</td><td>${fmt(x.d.electorate_10k, 1)}</td><td>${fmt(x.d.margin2026, 1)}（${PILL1[x.c.mayor2026.party]}）</td>
      <td>${signed(x.d.components.pvi24)}</td><td>${signed(x.d.components.mayor26)}</td><td>${signed(x.d.components.council26)}</td><td>${signed(x.d.components.grassroots26)}</td><td><b>${signed(x.d.lean)}</b></td>
      <td>${fmt(mu().county_dpp_prob[x.c.id], 0)}%</td><td>${fmt(x.d.battleground, 0)}</td></tr>`).join("")}</table></div>
    <p class="hint">「—」表示該縣市沒有綠 vs 在野的直接對決（例如花蓮、金門、連江為藍 vs 無黨），改由其他指標推估；議員得票藍綠合計不到 25%、基層掛牌少於 8 席的縣市也不計該項。</p>`;
}

// ---------- 民調機構評分與預測者計分板 ----------
const PT = D.pollster_track, RG = D.forecast_registry;
if (PT && PT.ratings) {
  const GC = DARK ? { A: "#f0b27a", B: "#d98a4e", C: "#a8643a", D: "#6e4630" } : { A: "#5e2a0c", B: "#a04d1e", C: "#d08a52", D: "#e9c3a0" };  // 評等用單一色系，避免與政黨色混淆
  const maxB = Math.max(...PT.ratings.map(r => Math.abs(r.bias_dpp)));
  const last = RG?.snapshots?.at(-1);
  $("#track").innerHTML = `<h3>預測者計分板：民調機構 × AI</h3>
  <p>以 <b>2026 九合一選前最後六週</b>的縣市長民調對照實際開票，替每家機構評分：涵蓋 <b>${PT.coverage?.length || "—"} 縣市</b>、${PT.n_polls || PT.polls.length} 筆、${PT.ratings.length} 家，全體平均誤差 <b>${fmt(PT.overall_mae, 1)}</b> 個百分點。2028 年各家發布的民調，模型會<b>依評分加權並修正系統性偏差</b>。</p>
  <div class="two pt-charts">
    <div><h4>準確度排行（平均誤差，越短越準）</h4><div id="pt-rank"></div></div>
    <div><h4>偏差 × 準確度：誰偏藍、誰偏綠？</h4><div id="pt-map"></div></div>
  </div>
  <details class="pt-table"><summary>完整評分表（含 AI 預測登記）</summary>
  <div class="table-scroll"><table><tr><th>評等</th><th>機構</th><th>筆數</th><th>縣市</th><th>平均誤差</th><th>系統性偏差（綠營二黨得票）</th><th>猜中勝負</th><th>2028 加權</th></tr>
  ${PT.ratings.map(r => `<tr><td><span class="pill" style="background:${GC[r.grade]}">${r.grade}</span></td><td>${esc(r.pollster)}</td><td>${r.n}</td><td style="white-space:normal;font-size:12px">${r.counties.map(c => c.replace("市", "")).join("、")}</td>
    <td>${fmt(r.mae, 1)}</td><td><span class="biasbar"><i style="${r.bias_dpp >= 0 ? "left:50%" : `right:50%`};width:${Math.abs(r.bias_dpp) / maxB * 50}%;background:${r.bias_dpp >= 0 ? PC.DPP : PC.KMT}"></i></span> ${r.bias_dpp >= 0 ? "高估綠" : "高估藍"} ${fmt(Math.abs(r.bias_dpp), 1)}</td>
    <td>${r.winner_hit}</td><td>×${fmt(r.weight, 2)}</td></tr>`).join("")}
  ${last ? Object.entries(last.forecasters).map(([k, f]) => `<tr class="ai-row"><td><span class="pill" style="background:#8a8a8f">待評</span></td><td><b>${esc(k)}</b>${f.model ? ` <small>${esc(f.model)}</small>` : ""}</td><td colspan="2">2028 預測已登記</td><td colspan="4">賴清德勝率 ${fmt(f.p_dpp, 1)}%${f.dpp_two_party ? `；綠營二黨得票 ${fmt(f.dpp_two_party, 1)}%` : ""}${f.dpp_seats ? `；民進黨立委 ${f.dpp_seats} 席（過半機率 ${fmt(f.p_dpp_majority, 0)}%）` : ""}</td></tr>`).join("") : ""}
  </table></div></details>
  <p class="hint"><b>評分方法：</b>誤差＝民調中「實際當選人 ÷（當選人＋第二名）」減實際同一比例（不含未表態），所以花蓮、金門、新竹市這類主要對手不是民進黨的縣市也能評分；系統性偏差只用民進黨在前兩名的縣市計算；樣本少的機構以貝氏收縮向全體平均靠攏（避免一筆民調定生死）；評等 A＜3、B＜4.5、C＜6、D≥6 點。<b>AI 也要被評分：</b>Claude 是在開票後才開始分析，對 2026 沒有選前預測，因此不自評 2026；Claude 模型、Claude 判讀與第二意見 AI（${esc(AI2)}）的 2028 預測自 ${RG?.snapshots?.[0]?.date || "—"} 起每週留存（共 ${RG?.snapshots?.length || 0} 筆，存於 GitHub 有時間戳記），開票後與民調機構同一套標準計分（勝負的 Brier 分數、得票誤差、席次誤差）。
  涵蓋縣市：${(PT.coverage || []).join("、")}。苗栗、雲林、嘉義縣、嘉義市、屏東、連江在選前六週沒有公開民調，因此未納入。限制：10 月的民調含真實選情變動，不全是機構誤差；只有 1 筆民調的機構評等不穩定。世新大學目前尚未發布 2028 調查，發布後會自動納入並依其評分加權。</p>`;
  const gcol = g => GC[g];
  window.Charts.rankBars($("#pt-rank"), {
    rows: PT.ratings.map(r => ({ label: r.pollster, v: r.mae, color: gcol(r.grade), sub: `${r.grade}・${r.n}筆`,
      tip: `<b>${esc(r.pollster)}</b>（評等 ${r.grade}）<br>平均誤差 ${fmt(r.mae, 2)} 點（收縮後 ${fmt(r.adj_mae, 2)}）<br>${r.n} 筆：${r.counties.join("、")}<br>猜中勝負 ${r.winner_hit}；2028 加權 ×${fmt(r.weight, 2)}` })),
    unit: "", ref: PT.overall_mae, refLabel: `全體平均 ${fmt(PT.overall_mae, 1)}`,
    note: "顏色＝評等（越深越準：A 最深、D 最淺）。評等依「收縮後誤差」決定，只有 1 筆民調的機構會向全體平均靠攏，所以排行與評等不完全一致。" });
  window.Charts.biasMap($("#pt-map"), {
    pts: PT.ratings.filter(r => r.bias_n > 0).map(r => ({ label: r.pollster, x: r.bias_dpp, y: r.mae, n: r.n, color: gcol(r.grade),
      tip: `<b>${esc(r.pollster)}</b>（${r.grade}）<br>偏差：${r.bias_dpp >= 0 ? "高估民進黨" : "高估國民黨"} ${fmt(Math.abs(r.bias_dpp), 1)} 點（${r.bias_n} 筆）<br>平均誤差 ${fmt(r.mae, 1)} 點` })),
    colorL: PC.KMT, colorR: PC.DPP,
    note: "越靠下、越靠中間線越好（又準又不偏）。圓點越大代表民調筆數越多。右上方是「高估民進黨又不準」，左上方是「高估國民黨又不準」。偏差只用民進黨在前兩名的縣市計算。" });
}

// ---------- polls ----------
const names =["蔣萬安", "盧秀燕", "韓國瑜", "鄭麗文"];
const NC = { 蔣萬安: "#2547a8", 盧秀燕: "#5b7fd6", 韓國瑜: "#8ea6e3", 鄭麗文: "#b9c3dd" };
$("#kmt-chart").innerHTML = P.kmt_primary.map(p => `<div style="margin-bottom:14px"><div class="hint" style="margin:0 0 4px">${esc(p.pollster)}（${p.field_end}${p.n ? `，n=${p.n}` : ""}）</div>
  ${names.filter(n => p.results[n] != null).map(n => `<div class="cbar"><span>${n}</span><div class="track"><i style="width:${p.results[n] * 2}%;background:${NC[n]}"></i></div><span>${fmt(p.results[n], 1)}%</span></div>`).join("")}</div>`).join("")
  + `<p class="hint">題型、母體不同（ETtoday 僅泛藍選民），不可直接相比。</p>`;
const HE = F.signals.approval_house?.effects || {}, MTN = { governance: "施政", personal: "個人聲望" };
$("#appr-list").innerHTML = `<div class="table-scroll"><table><tr><th>機構</th><th>時間</th><th>數值</th><th>機構修正</th><th>指標</th></tr>
  ${P.approval.map(a => { const h = HE[a.pollster]; return `<tr><td>${esc(a.pollster)}</td><td>${a.field_end}</td><td>${fmt(a.value)}%</td><td>${h?.reference ? "基準" : h ? `${h.offset >= 0 ? "+" : ""}${fmt(h.offset)} → ${fmt(a.value + h.offset)}%` : "—"}</td><td>${esc(a.metric)}${a.metric_type ? `<br><small class="muted">題型：${MTN[a.metric_type] || esc(a.metric_type)}</small>` : ""}</td></tr>`; }).join("")}
  ${P.head_to_head.map(h => `<tr><td>${esc(h.pollster)}</td><td>${h.field_end}</td><td colspan="2">${Object.entries(h.results).map(([k, v]) => `${k} ${v}`).join("、")}</td><td>${h.type}對決</td></tr>`).join("")}</table></div>
  ${P.head_to_head.some(h => h.field_end >= "2026-11-28") ? "" : `<p class="hint">⚠ 九合一選後尚無新的 2028 對決民調（最新一筆調查結束於 ${esc(P.head_to_head.map(h => h.field_end).sort().pop() || "—")}，模型中對決民調實際權重僅 ${Math.round((F.signals.weights.poll || 0) * 100)}%）；首批選後民調出爐後模型會明顯更新。</p>`}`;

{ const ad = F.signals.approval_detail || [];
  $("#appr-list").insertAdjacentHTML("beforeend", `<p class="hint">執政評價訊號＝近 ${F.signals.approval_window_days || 90} 天各機構最新一筆，先換到基準機構（${esc(F.signals.approval_house?.reference || "—")}）的口徑再加權平均：<b>${fmt(F.signals.approval_avg)}%</b>（未修正 ${fmt(F.signals.approval_avg_unadjusted)}%）。機構修正＝與基準機構同月份配對的平均差距，配對越少收縮越多。${ad.map(a => `${esc(a.pollster)} ${fmt(a.value)}→${fmt(a.adjusted)}%（權重 ${fmt(a.weight, 2)}）`).join("；")}。</p>`); }

// ---------- signals ----------
const SN = { fund: "結構基本盤", poll: "對決民調", appr: "執政評價", local: "2026 地方選舉", acad: "學術：政大政黨認同" };
const sigRow = (name, v, w, core) => {
  const pos = Math.max(0, Math.min(100, (v - 40) / 20 * 100));
  return `<div class="sig ${core ? "core" : ""}"><span>${name}${w != null ? `<br><small style="color:var(--muted)">權重 ${Math.round(w * 100)}%</small>` : ""}</span>
    <div class="track"><div class="c"></div><div class="m" style="left:${pos}%"></div></div><span class="val">${fmt(v, 1)}% ${v >= 50 ? "綠優" : "藍優"}</span></div>`;
};
$("#signals").innerHTML = Object.keys(SN).map(k => sigRow(SN[k], F.signals[k], F.signals.weights[k])).join("") + sigRow("加權核心估計", F.signals.core_dpp_two_party, null, true)
  + `<p class="hint">刻度：40%（左，藍大優）— 50% — 60%（右，綠大優）。基本盤偏藍、其他訊號偏綠，彼此拉扯使核心估計落在勝負線附近，這正是 2028 難以預測的原因。學術訊號雜訊大（歷屆回測誤差標準差約 5 點），所以權重最低；它的推導見「學術分析」。</p>`;
const CAT = { official: "官方", poll: "民調", media: "國內媒體", thinktank: "智庫／學術", academic: "學術", foreign: "國外媒體" };
$("#source-cards").innerHTML = D.sources.items.filter(s => ["thinktank", "academic", "foreign", "poll"].includes(s.category)).map(s => `<div class="card"><div class="k">${CAT[s.category]}</div><a href="${esc(s.url)}" target="_blank" rel="noopener">${esc(s.name)}</a><p>${esc(s.stance)}</p></div>`).join("");
$("#sources").innerHTML = D.sources.items.map(s => `<li>[${CAT[s.category]}] <a href="${esc(s.url)}" target="_blank" rel="noopener">${esc(s.name)}</a></li>`).join("");

// ---------- AI ----------
function aiCard(v, who) {
  const pend = v.status === "pending";
  return `<h3><span>${who}${v.model ? ` <small style="color:var(--muted);font-weight:500">${esc(v.model)}</small>` : ""}</span>${v.probability_dpp != null ? `<span class="pr">${fmt(v.probability_dpp, 0)}%</span>` : ""}</h3>
    <p class="hl">${esc(v.headline)}</p>
    ${(v.points || []).map((p, i) => `<details ${i < 2 ? "open" : ""}><summary>${esc(p.title)}</summary><p>${esc(p.body)}</p></details>`).join("")}
    ${(v.watchlist || v.key_uncertainties) ? `<div class="hint" style="margin:12px 0 0">${v.watchlist ? "觀察清單" : "主要不確定性"}</div><div class="watch">${(v.watchlist || v.key_uncertainties).map(w => `<span>${esc(w)}</span>`).join("")}</div>` : ""}
    ${v.updated ? `<p class="hint" style="margin-top:10px">更新：${esc(v.updated)}</p>` : ""}`;
}
$("#ai-claude").innerHTML = aiCard(AI.claude, "Claude");
$("#ai-gemini").innerHTML = aiCard(AI.gemini, AI2);
{ const n = $("#ai2-name"); if (n) n.textContent = AI2; }
if (AI.gemini.status === "pending") $("#ai-gemini").classList.add("pending");
$("#ai-consensus").innerHTML = AI.consensus
  ? `<h3>雙 AI 共識與分歧</h3><p>${esc(AI.consensus.summary)}</p>${(AI.consensus.disagreements || []).map(d => `<p class="hint">分歧：${esc(d)}</p>`).join("")}`
  : `<h3>雙 AI 交叉驗證流程</h3><p class="hint" style="margin:0">Gemini（Google 搜尋接地）負責每日蒐集新民調與新聞 → Claude 逐筆查證、剔除不合格資料並重跑模型 → 兩者各自獨立給出勝率與理由 → 差距超過 10 個百分點時標示為「分歧」，交由人工判讀。尚未啟用 Gemini 金鑰。</p>`;

// ---------- schedule ----------
const sch = D.schedule;
$("#schedule").innerHTML = `<h3>資料更新頻率（選舉日：${esc(sch.election_day)}）</h3><div class="table-scroll"><table><tr><th>階段</th><th>民調／新聞</th><th>模型重算</th><th>深度報告</th><th>結構資料</th></tr>
  ${sch.phases.map(p => `<tr><td>${esc(p.phase)}</td><td style="white-space:normal">${esc(p.polls)}</td><td style="white-space:normal">${esc(p.model)}</td><td style="white-space:normal">${esc(p.deep_report)}</td><td style="white-space:normal">${esc(p.structural)}</td></tr>`).join("")}</table></div>
  <p class="hint">事件觸發即時更新：${sch.triggers.map(esc).join("；")}</p>`;




// ---------- 立委 ----------
function renderLegis() {
  const LG = F.legislative; if (!LG) return;
  const S = LG.seats, P = LG.prob, MJ = LG.majority;
  $("#legis-kpis").innerHTML = [
    [`${fmt(P.dpp_majority, 0)}%`, "民進黨單獨過半機率"], [`${fmt(P.opp_majority, 0)}%`, "藍白合計過半機率"],
    [`${S.DPP.median}：${S.KMT.median}：${S.TPP.median}`, "中位席次 綠：藍：白"], [`${fmt(P.tpp_kingmaker, 0)}%`, "民眾黨成為關鍵少數機率"],
  ].map(([v, l]) => `<div class="kpi"><div class="v">${v}</div><div class="l">${l}</div></div>`).join("");
  if (P.kmt_caucus_majority != null && !$("#legis-kmt-note")) $("#legis-kpis").insertAdjacentHTML("afterend", `<p class="hint" id="legis-kmt-note">「藍」席次為國民黨黨團（含藍營無黨籍，如苗栗第 1 選區、山地原住民各 1 席）：黨團過半機率 ${fmt(P.kmt_caucus_majority, 0)}%，國民黨籍本身過半 ${fmt(P.kmt_alone_majority, 0)}%。</p>`);
  const med = { DPP: Math.round(S.DPP.median), KMT: Math.round(S.KMT.median), TPP: Math.round(S.TPP.median) };
  const rest = 113 - med.DPP - med.KMT - med.TPP;
  CH.hemicycle($("#hemi"), { total: 113, majority: MJ,
    groups: [{ label: "民進黨", n: med.DPP, color: PC.DPP, tip: `80% 區間 ${S.DPP.p10}–${S.DPP.p90} 席` }, ...(rest > 0 ? [{ label: "未定", n: rest, color: NEUTRAL }] : []),
      { label: "民眾黨", n: med.TPP, color: PC.TPP, tip: `80% 區間 ${S.TPP.p10}–${S.TPP.p90} 席` }, { label: "國民黨（含藍營黨團）", n: med.KMT, color: PC.KMT, tip: `80% 區間 ${S.KMT.p10}–${S.KMT.p90} 席` }],
    note: `2024 現況：國民黨 52（＋藍營無黨籍 2）、民進黨 51、民眾黨 8。中位數相加可能不等於 113。` });
  const cm = LG.combo;
  CH.donut($("#combo"), { size: 160, center: `${fmt(cm["綠總統＋綠過半"] + cm["藍總統＋在野過半"], 0)}%`, sub: "府會一致",
    slices: [{ label: "綠總統＋綠過半（完全執政）", value: cm["綠總統＋綠過半"], color: PC.DPP }, { label: "綠總統＋在野過半（延續朝小野大）", value: cm["綠總統＋在野過半"], color: mix(PC.DPP, NEUTRAL, .55) },
      { label: "藍總統＋綠過半", value: cm["藍總統＋綠過半"], color: mix(PC.KMT, NEUTRAL, .55) }, { label: "藍總統＋在野過半（政黨輪替）", value: cm["藍總統＋在野過半"], color: PC.KMT }] });
  $("#combo").insertAdjacentHTML("beforeend", `<p class="hint">總統與國會由同一股全國民意帶動，結果高度連動：多數情境是「府會一致」。2024 年出現的朝小野大（綠總統＋在野國會）在 2028 約 ${fmt(cm["綠總統＋在野過半"], 0)}%。</p>`);
  CH.histogram($("#legis-hist"), { hist: S.DPP.hist, color: PC.DPP, threshold: MJ, xName: "民進黨席次",
    note: `中位數 ${S.DPP.median} 席，80% 區間 ${S.DPP.p10}–${S.DPP.p90} 席。分布很寬，反映總統選情（尤其藍白合與否）與選區誤差的不確定性。` });
  renderLegisShares(LG);
  const ds = [...LG.districts].sort((a, b) => b.dpp_win_prob - a.dpp_win_prob);
  const tag = p => p >= 85 ? "穩綠" : p >= 60 ? "傾綠" : p > 40 ? "<b>激戰</b>" : p > 15 ? "傾藍" : "穩藍";
  const counts = { 穩綠: 0, 傾綠: 0, 激戰: 0, 傾藍: 0, 穩藍: 0 };
  ds.forEach(d => { counts[tag(d.dpp_win_prob).replace(/<\/?b>/g, "")]++; });
  $("#legis-districts").innerHTML = `<div class="chart-legend">${Object.entries(counts).map(([k, v]) => `<span><b style="color:var(--ink)">${k} ${v}</b></span>`).join("")}</div>
    <div class="table-scroll" style="max-height:440px;overflow-y:auto"><table><tr><th>選區</th><th>2024 當選</th><th>2024 綠營二黨得票（整合口徑）</th><th>2026 縣市長 綠／藍（本選區）</th><th>2028 預測綠營二黨得票</th><th>2028 綠營勝率</th><th>分類</th></tr>
    ${ds.map(d => `<tr><td>${byId[d.county].name}${D.counties.counties.find(c => c.id === d.county) && LGN[d.county] > 1 ? `第${d.no}選區` : ""}</td>
      <td><span class="pill" style="background:${PC[d.party2024] || PC.IND}">${(PILL1[d.party2024] || "無")}</span>${esc(d.winner2024)}</td>
      <td>${fmt(d.d2p, 1)}%</td><td>${(() => { const m = D.legis_2026mayor?.districts?.[d.key]; return m ? `${fmt(m.DPP, 1)}／${fmt(m.KMT, 1)}${m.coverage < 99.9 ? `<span class="rng">（涵蓋 ${fmt(m.coverage, 0)}% 村里）</span>` : ""}` : "—"; })()}</td><td>${d.proj2028 != null ? fmt(d.proj2028, 1) + "%" : "—"}</td><td><div class="cbar2" style="width:120px;display:inline-block;vertical-align:middle"><i style="width:${d.dpp_win_prob}%;background:${diverge(d.dpp_win_prob / 100)}"></i></div> ${fmt(d.dpp_win_prob, 0)}%</td><td>${tag(d.dpp_win_prob)}</td></tr>`).join("")}</table></div>
    <p class="hint">「整合口徑」＝把第三人選票依陣營分配（同陣營 70%、跨陣營 15%）、民眾黨票依藍白合流向分配後的綠營比例；以 2024 實際結果校準，重現區域綠 37 席（實際 36）。2028 選區可能因重劃調整；基隆至雲林第 1 選區的 2024 數字待中選會覆核。</p>`;
}
function renderLegisShares(LG) {
  const host = $("#legis-shares"), P = LG.parts; if (!host || !P) return;
  const r = x => `${fmt(x.median, x.median % 1 ? 1 : 0)}<span class="rng">（${fmt(x.p10, x.p10 % 1 ? 1 : 0)}–${fmt(x.p90, x.p90 % 1 ? 1 : 0)}）</span>`;
  const seat = { DPP: LG.seats.DPP.median, KMT: LG.seats.KMT.median, TPP: LG.seats.TPP.median };
  const rows = [
    ["DPP", "民進黨", P.pv_DPP, P.dist_DPP, P.list_DPP, P.ind_DPP, LG.seats.DPP],
    ["KMT", "國民黨（含藍營黨團）", P.pv_KMT, P.dist_OPP, P.list_KMT, P.ind_KMT, LG.seats.KMT],
    ["TPP", "民眾黨", P.pv_TPP, null, P.list_TPP, null, LG.seats.TPP],
    ["IND", "其他小黨", P.pv_OTH, null, null, null, null]];
  const vs = { DPP: P.pv_DPP.median, KMT: P.pv_KMT.median, TPP: P.pv_TPP.median, IND: P.pv_OTH.median };
  const seg = (obj, tot, unit) => `<div class="sbar">${Object.entries(obj).filter(([, v]) => v > 0).map(([k, v]) => `<i style="flex:${v};background:${PC[k] || PC.IND}" title="${PN[k] || "其他"} ${fmt(v, unit === "%" ? 1 : 0)}${unit}"></i>`).join("")}</div>`;
  const sv = Object.values(seat).reduce((a, b) => a + b, 0);
  host.innerHTML = `<h3>2028 立委預測：各黨政黨票與席次比例</h3>
    <div class="share-cmp">
      <div><div class="sbl">政黨票（不分區）預測</div>${seg(vs, 100, "%")}
        <div class="chart-legend">${Object.entries(vs).map(([k, v]) => `<span><i class="dot" style="background:${PC[k] || PC.IND}"></i>${k === "IND" ? "其他" : PN[k]} <b style="color:var(--ink)">${fmt(v, 1)}%</b></span>`).join("")}</div></div>
      <div><div class="sbl">席次比例預測（113 席，中位數）</div>${seg(seat, sv, " 席")}
        <div class="chart-legend">${Object.entries(seat).map(([k, v]) => `<span><i class="dot" style="background:${PC[k]}"></i>${PN[k]} <b style="color:var(--ink)">${v} 席・${fmt(v / 113 * 100, 0)}%</b></span>`).join("")}</div></div>
    </div>
    <div class="table-scroll"><table class="share-table"><tr><th>政黨</th><th>政黨票 %（80% 區間）</th><th>區域 73 席</th><th>不分區 34 席</th><th>原住民 6 席</th><th>總席次</th><th>席次比例</th></tr>
    ${rows.map(([k, n, pv, d, l, i, t]) => `<tr><td><span class="pill" style="background:${PC[k] || PC.IND}">${k === "IND" ? "其" : PILL1[k]}</span>${n}</td><td>${r(pv)}</td><td>${d ? r(d) : "—"}</td><td>${l ? r(l) : "0"}</td><td>${i ? r(i) : "—"}</td>
      <td>${t ? `<b>${fmt(t.median, 0)}</b><span class="rng">（${t.p10}–${t.p90}）</span>` : "0"}</td><td>${t ? fmt(t.median / 113 * 100, 0) + "%" : "0%"}</td></tr>`).join("")}</table></div>
    <p class="hint">括號內是 80% 區間（20,000 次模擬中第 10–90 百分位）。各欄中位數相加不一定等於總席次。政黨票：以 2024 不分區為基準，依全國擺盪調整；民眾黨約 ${fmt(P.pv_TPP.median, 0)}%（2024 為 22.1%；政大政黨認同由 2023 年高峰 14.3% 降到 2026 年 8.8%，考量年輕選民補進，取中心值 ${fmt(F.legislative.assumptions.tpp_list_mean, 0)}%），三腳督時略升。不分區 34 席依 5% 門檻與最大餘數法分配；其他小黨合計約 ${fmt(P.pv_OTH.median, 1)}%，單一政黨難以跨過 5% 門檻。區域選區以「綠營 vs 在野整合」計算，在野席次列在國民黨（2024 民眾黨區域 0 席）。原住民 6 席以 2024 為基準（藍 3＋藍營無黨 1、綠 2）。</p>`;
}
const LGN = {}; (F.legislative?.districts || []).forEach(d => { LGN[d.county] = (LGN[d.county] || 0) + 1; });

// ---------- 政策與政見 ----------
let polIssue = null, polCty = "TPE";
const srcLinks = ss => (ss || []).length ? `<div class="srcs">出處：${ss.map(x => `<a href="${esc(x.url)}" target="_blank" rel="noopener">${esc(x.publisher || "")}${x.date ? " " + esc(x.date) : ""}</a>`).join("、")}</div>` : "";
const aiBox = t => t ? `<div class="aibox"><b>AI 分析</b><p>${esc(t)}</p></div>` : "";
function renderPolicy() {
  const PO = D.policies; if (!PO) { $("#policy-issues").innerHTML = '<p class="hint">政策資料整理中，近期上線。</p>'; return; }
  // 1) 各黨議題立場
  const IS = PO.issues || []; if (!polIssue && IS.length) polIssue = IS[0].key;
  const it = IS.find(x => x.key === polIssue);
  if (!IS.length) $("#policy-issues").innerHTML = '<h3>2028 各黨政策立場</h3><p class="hint">兩岸、國防、能源、經濟、財政、年金、司法、外交 8 個議題的各黨立場正在查證出處，近期上線。</p>';
  else $("#policy-issues").innerHTML = `<h3>2028 各黨政策立場：${IS.length} 個議題</h3>
    <div class="d-tabs">${IS.map(x => `<button data-k="${x.key}" class="${x.key === polIssue ? "on" : ""}">${esc(x.name)}</button>`).join("")}</div>
    ${it ? `<div class="pol-grid">${["DPP", "KMT", "TPP"].map(k => { const v = (it.parties || {})[k] || {}; return `<div class="pol-card" style="border-top:4px solid ${PC[k]}"><h4>${pillP(k)}${PN[k]}</h4><p>${esc(v.position || "未找到可靠來源")}</p>${srcLinks(v.sources)}</div>`; }).join("")}</div>
      ${(it.candidate_notes || []).length ? `<h5>可能參選人補充</h5><ul class="pol-notes">${it.candidate_notes.map(n => `<li><b>${esc(n.name)}</b>：${esc(n.note)}${srcLinks(n.sources)}</li>`).join("")}</ul>` : ""}
      ${(it.latest || []).length ? `<h5>最新進展（截至 ${esc(PO.updated || "")}）</h5><ul class="pol-notes">${it.latest.map(n => `<li>${esc(n.text)}${srcLinks(n.sources)}</li>`).join("")}</ul>` : ""}
      ${aiBox(it.analysis)}` : ""}
    <p class="hint">資料更新：${esc(PO.updated || "")}。立場以各黨與人物公開說法、實際表決與預算為準；每天自動檢查是否有新發言或提名後的正式政見。</p>`;
  $("#policy-issues").querySelectorAll(".d-tabs button").forEach(b => b.onclick = () => { polIssue = b.dataset.k; renderPolicy(); });
  // 2) 各縣市縣市長候選人政見
  const M = PO.mayors2026 || {}, cands = M[polCty] || [];
  $("#policy-county").innerHTML = `<h3>2026 縣市長候選人政見與結果</h3>
    <div class="pol-sel"><select id="pol-sel" aria-label="選擇縣市">${C.map(c => `<option value="${c.id}" ${c.id === polCty ? "selected" : ""}>${esc(c.name)}</option>`).join("")}</select><span class="hint" style="margin:0">政見取自主要媒體報導與依中選會選舉公報彙整的懶人包，多數有兩個以上獨立出處交叉核對，未能完全證實的會寫在「查證備註」（點出處可查原文）；得票為中選會開票結果。</span></div>
    ${cands.length ? `<div class="pol-grid">${cands.map(x => `<div class="pol-card" style="border-top:4px solid ${PC[x.party] || PC.IND}"><h4>${pillP(PC[x.party] ? x.party : "IND")}${esc(x.name)} ${x.elected ? '<span class="won">當選</span>' : ""}</h4>
      <div class="pol-share">${PN[x.party] || esc(x.party_name || x.party || "無黨籍")}・得票 <b>${fmt(x.share, 2)}%</b></div>
      ${(x.points || []).length ? `<ul>${x.points.map(t => `<li>${esc(t)}</li>`).join("")}</ul>${x.note ? `<details class="vnote"><summary>查證備註</summary>${esc(x.note)}</details>` : ""}` : `<p class="hint">${esc(x.note || "未找到可靠來源")}</p>`}${srcLinks(x.sources)}</div>`).join("")}</div>` : '<p class="hint">此縣市資料整理中。</p>'}
    ${aiBox((PO.mayor_analysis || {})[polCty])}`;
  $("#pol-sel").onchange = e => { polCty = e.target.value; renderPolicy(); };
  // 3) 2028 立委候選人
  const L = PO.legis2028; if (!L) { $("#policy-legis").innerHTML = ""; return; }
  const cs = [...(L.candidates || [])].sort((a, b) => C.findIndex(c => c.name === a.county.replace("臺", "台")) - C.findIndex(c => c.name === b.county.replace("臺", "台")) || (a.no || 0) - (b.no || 0));
  const ST = { nominee: "正式提名", declared: "表態參選", reported: "媒體報導" };
  $("#policy-legis").innerHTML = `<h3>2028 立委：已提名／表態的區域候選人（${cs.length} 人）</h3>
    <div class="chart-legend">${["DPP", "KMT", "TPP"].map(k => `<span>${pillP(k)}${PN[k]} <b style="color:var(--ink)">${cs.filter(x => x.party === k).length}</b></span>`).join("")}<span>其他 <b style="color:var(--ink)">${cs.filter(x => !["DPP", "KMT", "TPP"].includes(x.party)).length}</b></span></div>
    ${cs.length ? `<div class="table-scroll" style="max-height:460px;overflow-y:auto"><table><tr><th>選區</th><th>候選人</th><th>狀態</th><th>政見重點</th><th>出處</th></tr>
      ${cs.map(x => `<tr><td>${esc(x.county)}${x.no ? `第${x.no}選區` : ""}</td><td>${pillP(PC[x.party] ? x.party : "IND")}${esc(x.name)}${x.incumbent ? '<span class="rng">（現任）</span>' : ""}</td><td>${ST[x.status] || esc(x.status || "")}</td>
        <td>${(x.points || []).map(esc).join("；") || "—"}</td><td>${srcLinks(x.sources).replace('<div class="srcs">出處：', '<div class="srcs">')}</td></tr>`).join("")}</table></div>` : '<p class="hint">目前尚無正式提名或公開表態的人選。</p>'}
    <p class="hint">${esc(L.redistricting?.status || "")}${L.party_timelines ? " 提名時程：" + Object.entries(L.party_timelines).map(([k, v]) => `${PN[k] || k} ${v}`).map(esc).join("；") : ""}　名單每天自動更新（截至 ${esc(L.as_of || "")}）。</p>`;
}

// ---------- 勝率走勢＋今天為什麼變 ----------
function renderTrend() {
  const H = (D.forecast_history?.entries || []).filter(e => e.p_dpp != null);
  const host = $("#trend-chart"); if (!host) return;
  if (H.length >= 2) {
    const vchg = H.filter((e, i) => i && e.model_version !== H[i - 1].model_version).map(e => `${e.date.slice(5)} 起 ${esc(e.model_version)}`);
    const TV = H.flatMap(e => [e.p_dpp, e.claude_judgment, e.second_ai?.p, e.p_dpp_majority]).filter(v => v != null);  // 超出 40–80 時自動放寬，線才不會畫到圖外
    const narrow = host.clientWidth < 500;
    CH.lines(host, { xs: H.map(e => e.date.slice(5)), min: Math.min(40, Math.floor((Math.min(...TV) - 1) / 10) * 10), max: Math.max(80, Math.ceil((Math.max(...TV) + 1) / 10) * 10), width: narrow ? 400 : 640, labelEvery: Math.ceil(H.length / (narrow ? 4 : 8)), series: [
      { name: "模型", color: PC.DPP, values: H.map(e => e.p_dpp) },
      { name: "Claude 判讀", color: "#c98a12", values: H.map(e => e.claude_judgment ?? null) },
      { name: AI2, color: "#8a5cc2", values: H.map(e => e.second_ai?.p ?? null) },
      { name: "國會過半", color: "#8a8a8f", values: H.map(e => e.p_dpp_majority ?? null) } ],
      note: `賴清德連任機率與民進黨國會過半機率，每天一筆（資料：data/forecast_history.json）。${vchg.length ? `模型版本更新：${vchg.join("、")}；更新當天的跳動來自方法改變，不是民意變化。` : ""}` });
  } else host.innerHTML = '<p class="hint">走勢資料累積中。</p>';
  const ch = F.change, w = $("#why-change"); if (!w) return;
  if (!ch) { w.innerHTML = ""; return; }
  const parts = (ch.parts || []).filter(p => Math.abs(p.delta_p) >= 0.1).sort((a, b) => Math.abs(b.delta_p) - Math.abs(a.delta_p));
  const sgn = v => `${v > 0 ? "+" : ""}${fmt(v, 1)}`;
  w.innerHTML = Math.abs(ch.delta) < 0.05 && !parts.length
    ? `<p class="hint">和 ${esc(ch.vs)} 相比持平（${fmt(ch.now, 1)}%）。</p>`
    : `${ch.version_changed ? `<p class="hint">⚠ 模型版本由 ${esc(ch.version_changed[0])} 改為 ${esc(ch.version_changed[1])}：今天的變化主要來自計算方法調整，不是民意變化。</p>` : ""}<p><b>今天為什麼變：</b>和 ${esc(ch.vs)} 相比 ${sgn(ch.delta)} 點（${fmt(ch.prev, 1)}% → ${fmt(ch.now, 1)}%）。${parts.map(p => `${SN[p.key] || p.key} ${sgn(p.delta_p)}（${fmt(p.signal_prev, 1) === fmt(p.signal_now, 1) ? "數值不變、權重隨時間變動" : `訊號 ${fmt(p.signal_prev, 1)}→${fmt(p.signal_now, 1)}`}）`).join("；")}${Math.abs(ch.other) >= 0.1 ? `${parts.length ? "；" : ""}其他（候選人與情境機率、交互作用）${sgn(ch.other)}` : ""}。</p><p class="hint">${esc(ch._note)}</p>`;
}

// ---------- 各機構滿意度趨勢（時間軸，同機構同題型連線；空心點＝換到基準機構口徑後） ----------
function renderApprChart() {
  const host = $("#appr-chart"); if (!host) return;
  const rows = P.approval.slice().sort((a, b) => a.field_end.localeCompare(b.field_end));
  if (!rows.length) return;
  const t = s => Date.parse(s.slice(0, 10)), t0 = t(rows[0].field_end) - 864e6, t1 = t(rows.at(-1).field_end) + 864e6;
  const narrow = host.clientWidth < 500, W = narrow ? 400 : 640, Hh = narrow ? 300 : 260, L = 30, R = narrow ? 118 : 150, T = 14, B = 30, lo = 30, hi = Math.max(60, Math.ceil(Math.max(...rows.map(a => a.value)) / 5) * 5);
  const X = s => L + (t(s) - t0) / (t1 - t0) * (W - L - R), Y = v => T + (1 - (v - lo) / (hi - lo)) * (Hh - T - B);
  const pal = ["#2547a8", "#c0392b", "#2e8b2e", "#8a5cc2", "#c98a12", "#16a5a5"];
  const groups = {}; rows.forEach(a => (groups[`${a.pollster}｜${MTN[a.metric_type] || "施政"}`] ||= []).push(a));
  const keys = Object.keys(groups), col = k => pal[keys.indexOf(k) % pal.length];
  const months = []; { const d = new Date(t0); d.setUTCDate(1); d.setUTCMonth(d.getUTCMonth() + 1); for (; d.getTime() <= t1; d.setUTCMonth(d.getUTCMonth() + 1)) months.push(d.toISOString().slice(0, 10)); }
  const ends = keys.map(k => ({ k, y: Y(groups[k].at(-1).value) })).sort((a, b) => a.y - b.y);
  for (let i = 1; i < ends.length; i++) if (ends[i].y - ends[i - 1].y < 13) ends[i].y = ends[i - 1].y + 13;
  const endY = Object.fromEntries(ends.map(e => [e.k, e.y]));
  host.innerHTML = `<svg viewBox="0 0 ${W} ${Hh}" class="chart" role="img" aria-label="各機構滿意度趨勢">
    ${[30, 40, 50, 60].map(v => `<line x1="${L}" x2="${W - R}" y1="${Y(v)}" y2="${Y(v)}" class="${v === 50 ? "mid" : "grid"}"/><text x="${L - 6}" y="${Y(v) + 4}" class="tick end">${v}</text>`).join("")}
    ${months.filter((s, i) => !narrow || i % 2 === 0).map(s => `<text x="${X(s)}" y="${Hh - B + 16}" class="tick">${+s.slice(5, 7)}月</text>`).join("")}
    ${keys.map(k => { const g = groups[k], h = HE[g[0].pollster], off = h && !h.reference ? h.offset : 0;
      return `<path d="${g.map((a, i) => `${i ? "L" : "M"}${X(a.field_end).toFixed(1)},${Y(a.value).toFixed(1)}`).join("")}" fill="none" stroke="${col(k)}" stroke-width="2"/>`
        + g.map(a => `<circle cx="${X(a.field_end).toFixed(1)}" cy="${Y(a.value).toFixed(1)}" r="3.5" fill="${col(k)}"><title>${esc(a.pollster)} ${a.field_end}：${fmt(a.value)}%</title></circle>`
          + (off ? `<circle cx="${X(a.field_end).toFixed(1)}" cy="${Y(a.value + off).toFixed(1)}" r="3.5" fill="none" stroke="${col(k)}" stroke-dasharray="2 1.5"><title>換到基準口徑：${fmt(a.value + off)}%</title></circle>` : "")).join("")
        + `<text x="${W - R + 8}" y="${endY[k] + 4}" class="pl" fill="${col(k)}">${esc(g[0].pollster.replace(/電子報.*|\s*民調中心|調查.*|（[^）]*）/g, "") + (g[0].metric_type === "personal" ? " 聲望" : ""))} ${fmt(g.at(-1).value, 1)}</text>`; }).join("")}
  </svg><p class="hint">實心點是各機構公布的數字，同機構、同題型連成一條線；空心點是扣除機構落差、換到基準機構（${esc(F.signals.approval_house?.reference || "—")}）口徑後的值，模型用的是空心點。看同一條線的升降，比比較不同機構的高低可靠。</p>`;
}

// ---------- 定期民調逾期提醒 ----------
function renderPollDue() {
  const host = $("#poll-due"), S = D.poll_calendar?.status; if (!host || !S) return;
  host.innerHTML = `<h3>定期民調追蹤</h3><div class="table-scroll"><table><tr><th>系列</th><th>最近收錄</th><th>狀態（預計下次）</th></tr>
    ${S.items.map(r => `<tr><td style="white-space:normal;min-width:9em">${esc(r.name)}<br><small class="muted">${esc(r.habit)}</small></td><td>${esc(r.last || "—")}</td><td style="white-space:normal;min-width:9em">${r.overdue ? `<b style="color:#c0392b">${r.last_published_known ? "機構久未發布" : esc(r.note || "逾期未收錄")}</b>${r.last_published_known ? `<br><small class="muted">${esc(r.note)}</small>` : ""}` : "正常"}<br><small class="muted">預計 ${esc(r.due || "—")}</small></td></tr>`).join("")}</table></div>
    <p class="hint">依各系列過去的發布週期推算；逾期代表可能漏收或該機構延後發布，每日任務會優先查證（截至 ${esc(S.as_of)}）。</p>`;
}

// ---------- 2027 立委補選 ----------
function renderByelection() {
  const host = $("#byelection"), B = D.policies?.byelection2027; if (!host || !B) return;
  const LD = Object.fromEntries((F.legislative?.districts || []).map(d => [d.key, d]));
  const cid = n => (C.find(c => c.name === String(n).replace("臺", "台")) || {}).id;
  const ST = { nominee: "正式提名", declared: "表態參選", reported: "媒體報導" };
  const seats = B.seats || [];
  const BY = F.byelection2027, BF = Object.fromEntries((BY?.seats || []).map(r => [r.key, r]));
  host.innerHTML = `<h3>2027 立委補選：${seats.length} 席出缺</h3>
    <p class="hint">${esc(B.timing?.text || "")}${srcLinks(B.timing?.sources).replace("<div", "<span").replace("</div>", "</span>")}</p>
    <div class="pol-grid">${seats.map(s => { const k = `${cid(s.county)}-${s.no}`, d = LD[k], m = D.legis_2026mayor?.districts?.[k];
      return `<div class="pol-card" style="border-top:4px solid ${PC[s.outgoing_party] || PC.IND}"><h4>${esc(s.county)}${LGN[cid(s.county)] > 1 ? `第${s.no}選區` : ""}</h4>
        <div class="pol-share">原任：${pillP(PC[s.outgoing_party] ? s.outgoing_party : "IND")}${esc(s.outgoing)}（${esc(s.reason || "")}）</div>
        <table class="bytab"><tr><td>2024 立委（綠營二黨）</td><td>${d ? fmt(d.d2p, 1) + "%" : "—"}</td></tr>
          <tr><td>2026 縣市長 綠／藍</td><td>${m ? `${fmt(m.DPP, 1)}／${fmt(m.KMT, 1)}` : "—"}</td></tr>
          <tr><td>2028 模型：綠營勝率</td><td>${d ? fmt(d.dpp_win_prob, 0) + "%" : "—"}</td></tr>
          <tr><td><b>3/13 補選估計：綠營勝率</b></td><td><b>${BF[k]?.dpp_win_prob != null ? fmt(BF[k].dpp_win_prob, 0) + "%" : "—"}</b>${BF[k]?.dpp_two_party != null ? `<br><small class="muted">二黨 ${fmt(BF[k].dpp_two_party, 1)}%</small>` : ""}</td></tr></table>
        ${(s.candidates || []).length ? `<ul>${s.candidates.map(c => `<li>${pillP(PC[c.party] ? c.party : "IND")}<b>${esc(c.name)}</b>　<span class="rng">${ST[c.status] || esc(c.status || "")}</span>${c.background ? `<br><span class="rng">${esc(c.background)}</span>` : ""}${(c.points || []).length ? `<br>${c.points.map(esc).join("；")}` : ""}${srcLinks(c.sources)}</li>`).join("")}</ul>` : '<p class="hint">尚無提名或表態人選。</p>'}
        ${srcLinks(s.sources)}</div>`; }).join("")}</div>
    ${(B.strategy || []).length ? `<h5>各黨布局</h5><ul class="pol-notes">${B.strategy.map(x => `<li>${esc(x.text)}${srcLinks(x.sources)}</li>`).join("")}</ul>` : ""}
    ${BY ? `<p class="hint"><b>補選估計怎麼算：</b>綠營二黨得票＝2024 立委（扣除現任優勢 ${fmt(BY.assumptions.incumbency, 0)} 點，補選是開放席次）× ${fmt(BY.assumptions.w_legis2024 * 100, 0)}% ＋ 2026 縣市長在該選區的得票 × ${fmt(BY.assumptions.w_mayor2026 * 100, 0)}%；補選投票率低、變數大，誤差標準差取 ${fmt(BY.assumptions.sd, 0)} 點。尚未納入候選人個人因素；每天的估計會存進預測登記簿，開票後回測。${(BY.seats || []).filter(r => r.note).map(r => `${esc(r.county)}：${esc(r.note)}。`).join("")}</p>` : ""}
    <div class="aibox"><b>AI 分析</b><p>補選通常投票率低、組織動員比重高，不能直接套用大選模型；表中「2026 縣市長」是 2026 年 11 月 28 日的最新真實投票，最能反映選區當下氣氛，「2028 模型勝率」則是以全國民意推估的大選情境，兩者方向一致的選區較能預判，不一致的選區值得觀察。這 ${seats.length} 席的結果也會改變現有國會席次與 2028 前的朝野力量。</p></div>
    <p class="hint">名單與時程每天自動更新（截至 ${esc(B.as_of || "")}）。</p>`;
}

// ---------- 候選人動態 ----------
const STATUS = { potential: ["可能人選", "#8a8a8f"], declared: ["表態參選", "#b4572b"], primary: ["初選中", "#c98a12"], nominee: ["正式提名", "#2e7d5b"], withdrawn: ["退出／不選", "#b0b0b5"], placeholder: ["備用（未啟用）", "#b0b0b5"] };
function renderCandidates() {
  const CJ = D.candidates; if (!CJ) return;
  const share = {}; F.matchups.forEach(m => { share[m.opp] = (share[m.opp] || 0) + m.likelihood; });
  $("#cand-board").innerHTML = Object.entries(CJ.parties).map(([k, p]) => `<div class="cand-col"><h4><span class="pill" style="background:${PC[k]}">${PILL1[k] || p.name.slice(0, 1)}</span>${p.name}</h4>
    ${p.candidates.map(c => { const inUse = c.status === "placeholder" && F.matchups.some(m => m.tpp_candidate === c.name); const [sl, sc] = inUse ? ["備用（使用中）", "#b4572b"] : STATUS[c.status] || [c.status, "#888"]; const pr = k === "KMT" ? share[c.name] : null;
      return `<div class="cand ${c.status === "withdrawn" ? "out" : ""}"><div class="cn">${esc(c.name)}<span class="st" style="border-color:${sc};color:${sc}">${sl}</span></div>
        ${pr != null ? `<div class="cbar2"><i style="width:${pr * 100}%;background:${PC[k]}"></i></div><div class="hint" style="margin:2px 0 4px">成為在野主要對手的機率 ${fmt(pr * 100, 0)}%</div>` : ""}
        <div class="hint" style="margin:0">${esc(c.note)}</div>${c.status === "placeholder" && F.tpp_placeholder_check?.name === c.name ? `<div class="hint" style="margin:4px 0 0">敏感度：若三腳督改由此代表，綜合勝率 ${fmt(F.tpp_placeholder_check.overall, 1)}%（目前 ${fmt(F.overall_dpp_win_prob, 1)}%）。</div>` : ""}</div>`; }).join("")}
    ${p.nomination_method ? `<p class="hint">提名方式：${esc(p.nomination_method)}</p>` : ""}</div>`).join("")
    + `<div class="cand-col"><h4>🤝 ${esc(CJ.coalition.label)}</h4><div class="cand"><div class="cn">狀態<span class="st">${esc(CJ.coalition.status)}</span></div>
      <div class="cbar2"><i style="width:${CJ.coalition.unified_prob * 100}%;background:${PC.KMT}"></i></div><div class="hint" style="margin:2px 0 4px">整合成功機率 ${fmt(CJ.coalition.unified_prob * 100, 0)}%</div>
      <div class="hint" style="margin:0">${esc(CJ.coalition.note)}</div></div></div>`;
  $("#cand-timeline").innerHTML = `<ol class="tl">${CJ.milestones.map(m => `<li class="${m.status}"><b>${esc(m.date)}</b>${esc(m.label)}</li>`).join("")}</ol>
    <p class="hint">選舉日：${esc(CJ.election_day)}。登錄檔最後更新 ${esc(CJ.updated)}；每日自動任務依政黨正式公告或兩家以上可靠媒體更新狀態，<b>某黨正式提名後，對決情境與勝率會自動重算</b>。</p>
    <details><summary class="hint" style="cursor:pointer">異動紀錄（${CJ.history.length}）</summary><ul class="hint">${CJ.history.slice().reverse().map(h => `<li>${esc(h.date)}：${esc(h.change)}${h.source && h.source.startsWith("http") ? ` <a href="${esc(h.source)}" target="_blank" rel="noopener">來源</a>` : ""}</li>`).join("")}</ul></details>`;
}

// ---------- 全層級版圖與議員分析 ----------
function renderLevels() {
  const ratio = (d, k, min = 0) => (d == null || k == null || d + k < min || d + k === 0) ? null : d / (d + k) * 100;
  const OPP = new Set(["KMT", "TPP", "IND"]);
  const cols = ["總統 2024", "縣市長 2026", "議員得票 2026", "議員席次 2026", "鄉鎮市長", "鄉鎮市民代表", "村里長"];
  const rows = [...C].sort((a, b) => F.county_pvi[b.id] - F.county_pvi[a.id]).map(c => {
    const p = c.pres2024, m = c.mayor2026, cv = c.council_vote2026?.share || {}, cs = c.council2026 || {};
    let mv = null;
    if (m.party === "DPP" && OPP.has(m.opp_party)) mv = m.share / (m.share + m.opp_share) * 100;
    else if (m.opp_party === "DPP" && OPP.has(m.party)) mv = m.opp_share / (m.share + m.opp_share) * 100;
    const seatCell = (g, label, min) => { const v = ratio(g?.DPP ?? (g ? 0 : null), g?.KMT ?? (g ? 0 : null), min);
      return { v, text: g ? (v == null ? `綠${g.DPP || 0}・藍${g.KMT || 0}` : `${fmt(v, 0)}%`) : "無此層級", tip: g ? `${label}共 ${g.total} 席：民進黨 ${g.DPP ?? "未列"}、國民黨 ${g.KMT ?? "未列"}、無黨籍 ${g.IND ?? "未列"}${v == null ? "<br>政黨掛牌席次太少，不計比例" : `<br>綠÷（綠＋藍）＝${fmt(v, 1)}%`}` : "此縣市沒有這個層級的選舉" }; };
    const cvv = ratio(cv.DPP || 0, cv.KMT || 0, 25);
    return { label: c.name, cells: [
      { v: ratio(p.DPP, p.KMT), text: `${fmt(ratio(p.DPP, p.KMT), 0)}%`, tip: `賴 ${p.DPP}%、侯 ${p.KMT}%、柯 ${p.TPP}%<br>綠÷（綠＋藍）＝${fmt(ratio(p.DPP, p.KMT), 1)}%` },
      { v: mv, text: mv == null ? "無綠營對決" : `${fmt(mv, 0)}%`, tip: `${esc(m.winner)}（${PN[m.party]}）${m.share}% vs ${esc(m.opp)}（${PN[m.opp_party]}）${m.opp_share}%` },
      { v: cvv, text: cvv == null ? `綠${fmt(cv.DPP || 0, 0)}・藍${fmt(cv.KMT || 0, 0)}` : `${fmt(cvv, 0)}%`, tip: `民進黨 ${cv.DPP ?? 0}%、國民黨 ${cv.KMT ?? 0}%、民眾黨 ${cv.TPP ?? 0}%、無黨籍 ${cv.IND ?? 0}%${cvv == null ? "<br>藍綠合計不到 25%（無黨籍為主），不計比例" : ""}` },
      seatCell(cs, "議員", 5), seatCell(c.township2026, "鄉鎮市長", 3), seatCell(c.township_rep2026, "代表", 6), seatCell(c.village2026, "村里長", 6),
    ] };
  });
  CH.matrix($("#levels"), { rows, cols, color: v => diverge(Math.max(0, Math.min(1, (v - 20) / 60))), textColor: bg => isLight(bg) ? "#1d1d1f" : "#fff",
    note: "每格＝民進黨 ÷（民進黨＋國民黨），只看藍綠兩黨；越綠越偏民進黨、越藍越偏國民黨。縣市依綜合政治傾向由綠到藍排序。<b>看得出來的規律：從總統往下到村里長，顏色整體一路變藍</b>——民進黨在全國性選舉強，國民黨的優勢在地方組織。鄉鎮市民代表、村里長的分縣市資料只含前三大黨。滑鼠移到格子上看原始數字。" });

  const cvn = D.counties.councils2026.vote_share_national, v22 = D.counties.councils2022.vote_share;
  CH.bars($("#council-trend"), {
    groups: [["DPP", "民進黨"], ["KMT", "國民黨"], ["TPP", "民眾黨"], ["IND", "無黨籍"]].map(([k, n]) => ({ label: n, values: [v22[k], cvn[k]] })),
    series: [{ name: "2022", color: DARK ? "#6a6a70" : "#b9b8b2" }, { name: "2026", color: DARK ? "#d6d6da" : "#3a3a3e" }],
    note: `民進黨 ${v22.DPP}% → ${cvn.DPP}%（+${fmt(cvn.DPP - v22.DPP, 1)}），國民黨 ${v22.KMT}% → ${cvn.KMT}%（${fmt(cvn.KMT - v22.KMT, 1)}）：民進黨議員總得票首度超越國民黨。席次則是國民黨 344 席仍多於民進黨 308 席。資料：中選會（2026）、維基百科（2022）。`,
  });

  const effRows = C.map(c => {
    const cv = c.council_vote2026?.share || {}, cs = c.council2026 || {};
    const dv = cv.DPP || 0, kv = cv.KMT || 0;
    if (!dv || !kv || dv + kv < 25 || (cs.DPP || 0) + (cs.KMT || 0) < 5) return null;
    return { label: c.name, a: dv / (dv + kv) * 100, b: (cs.DPP || 0) / ((cs.DPP || 0) + (cs.KMT || 0)) * 100,
      extra: `得票 綠${cv.DPP}%・藍${cv.KMT}%；席次 綠${cs.DPP || 0}・藍${cs.KMT || 0}` };
  }).filter(Boolean).sort((x, y) => (y.b - y.a) - (x.b - x.a));
  CH.dumbbell($("#council-eff"), { rows: effRows, aName: "議員得票：綠÷（綠＋藍）", bName: "議員席次：綠÷（綠＋藍）", aColor: mix(PC.DPP, "#ffffff", .45), bColor: PC.DPP, lo: 20, hi: 80,
    note: "右欄為「席次比 − 得票比」：正值代表民進黨把票轉成席次的效率較好（配票、提名精準），負值代表國民黨較有效率。例如彰化民進黨得票不差但席次落後，常見原因是提名過多或票源集中。" });
}

// ---------- 圖表 ----------
const CH = window.Charts;
function renderBubble() {
  const det = F.county_detail || {};
  CH.scatter($("#bubble"), {
    pts: C.map(c => ({ label: c.name, x: mu().county_dpp_prob[c.id], y: det[c.id]?.electorate_10k || 0,
      color: diverge(mu().county_dpp_prob[c.id] / 100), r: 5 + Math.sqrt(det[c.id]?.battleground || 0) / 1.6,
      extra: `戰場指數 ${fmt(det[c.id]?.battleground, 0)}` })),
    xName: `賴清德在該縣市勝出機率（${mu().label}）`, yName: "選舉人數（萬，依投票率調整）", xMid: 50,
    labelIf: p => p.y > 40 || (p.x > 15 && p.x < 85),
    note: "越靠近中間虛線（50%）、位置越高（選民越多）、圓點越大，就越是兩黨必爭之地。點選上方對決情境會即時重算。",
  });
}
function renderCharts() {
  const tot = C.length;
  CH.donut($("#hero-donut"), { slices: [{ label: "賴清德連任", value: +fmt(F.overall_dpp_win_prob, 1), color: PC.DPP }, { label: "在野勝選", value: +fmt(100 - F.overall_dpp_win_prob, 1), color: PC.KMT }],
    center: `${fmt(F.overall_dpp_win_prob, 0)}%`, sub: "賴清德連任機率", size: 150 });
  const G2 = D.counties.grassroots2026, cc2 = D.counties.councils2026.by_party;
  const sl = o => [["DPP", "民進黨"], ["KMT", "國民黨"], ["TPP", "民眾黨"], ["IND", "無黨籍及其他"]].map(([k, n]) => ({ label: n, value: o[k] || 0, color: PC[k] }));
  const blocks = [
    ["縣市長（22 席）", sl({ DPP: seats.DPP, KMT: seats.KMT, IND: seats.IND }), `${seats.KMT}:${seats.DPP}`, "藍：綠"],
    ["縣市議員（919 席）", sl({ DPP: cc2.DPP, KMT: cc2.KMT, TPP: cc2.TPP, IND: cc2["IND/其他"] }), "919", "席"],
    ["鄉鎮市長（204 席）", sl({ DPP: G2.township_mayor.DPP, KMT: G2.township_mayor.KMT, IND: G2.township_mayor.IND }), "204", "席"],
    ["村里長（7,781 席）", sl({ DPP: G2.village_chief.DPP, KMT: G2.village_chief.KMT, TPP: G2.village_chief.TPP, IND: G2.village_chief.IND + G2.village_chief.other }), "87%", "無黨籍"],
  ];
  $("#donuts").innerHTML = blocks.map((b, i) => `<div><h4>${b[0]}</h4><div id="dn${i}"></div></div>`).join("");
  blocks.forEach((b, i) => CH.donut($("#dn" + i), { slices: b[1], center: b[2], sub: b[3], size: 140 }));

  // 2024 → 2026 啞鈴圖：綠 vs 在野主要對手的二黨得票
  const OPP = new Set(["KMT", "TPP", "IND"]);
  const rows = C.map(c => {
    const p = c.pres2024, m = c.mayor2026;
    const a = p.DPP / (p.DPP + p.KMT) * 100;
    let b = null;
    if (m.party === "DPP" && OPP.has(m.opp_party)) b = m.share / (m.share + m.opp_share) * 100;
    else if (m.opp_party === "DPP" && OPP.has(m.party)) b = m.opp_share / (m.share + m.opp_share) * 100;
    return { label: c.name, a, b, extra: `2026：${m.winner}（${PN[m.party]}）${m.flip ? "・翻轉" : ""}` };
  }).sort((x, y) => (y.b ?? -1) - (x.b ?? -1));
  CH.dumbbell($("#swing"), { rows, aName: "2024 總統：賴 ÷（賴＋侯）", bName: "2026 縣市長：綠 ÷（綠＋主要對手）", aColor: mix(PC.DPP, "#ffffff", .45), bColor: PC.DPP, lo: 10, hi: 90,
    note: "右欄為變化（百分點）。兩者都排除白營／第三人，只看綠營對主要對手的比例；縣市長選舉含候選人個人因素，不能直接等同政黨實力。花蓮、金門、連江 2026 沒有綠營候選人進入前二名。" });

  const pts = D.demographics?.party_id_trend?.points || [];
  if (pts.length) CH.bars($("#pid"), {
    groups: [["DPP", "民進黨"], ["KMT", "國民黨"], ["TPP", "民眾黨"], ["neutral", "中立無反應"]].map(([k, n]) => ({ label: n, values: pts.map(p => p[k]) })),
    series: pts.map((p, i) => ({ name: p.date + (p.verified === false ? "（待覆核）" : ""), color: i === pts.length - 1 ? (DARK ? "#d6d6da" : "#3a3a3e") : (DARK ? "#6a6a70" : "#b9b8b2") })),
    note: "民眾黨認同跌破一成、民進黨與國民黨小幅回升；三分之一以上選民無政黨傾向，是 2028 的真正戰場。",
  });
}

// ---------- 學術分析 ----------
function renderAcademic() {
  const A = D.academic; if (!A) return;
  const N = A.nccu, ys = N.years, last = ys.length - 1, ad = F.signals.acad_detail;
  const NC = DARK ? ["#d95926", "#9085e9", "#c98500"] : ["#eb6834", "#6250d6", "#eda100"];
  const sum = (...ks) => ys.map((_, i) => +ks.reduce((a, k) => a + N.tondu[k][i], 0).toFixed(1));
  const sq = sum("decide_later", "status_quo_forever");
  $("#acad-kpis").innerHTML = [
    [`${fmt(N.party.DPP[last] - N.party.KMT[last], 1)} 點`, `綠減藍政黨認同差（${ys[last]}，2020 以來最大）`],
    [`${fmt(N.identity.taiwanese[last], 1)}%`, "自認「台灣人」"],
    [`${fmt(sq[last], 1)}%`, "主張維持現狀（再決定＋永遠）"],
    [`${fmt(F.signals.acad, 1)}%`, `學術訊號：綠營二黨得票（權重 ${Math.round(F.signals.weights.acad * 100)}%）`],
  ].map(([v, l]) => `<div class="kpi"><div class="v">${v}</div><div class="l">${l}</div></div>`).join("");
  CH.lines($("#acad-pid"), { xs: ys, series: [["DPP", "民進黨", PC.DPP], ["KMT", "國民黨", PC.KMT], ["TPP", "民眾黨", PC.TPP], ["neutral", "中立無反應", PC.IND]].map(([k, n, c]) => ({ name: n, color: c, values: N.party[k] })), max: 60,
    note: `資料：<a href="${esc(N.url)}" target="_blank" rel="noopener">政大選研中心</a>（每年合併數萬份電訪，2026.06 為上半年）。民眾黨認同從 2023 的 14.3% 降到 8.8%；民進黨 33.8% 對國民黨 21.0%，差距回到 2020 蔡英文連任那年的水準。但超過三分之一選民沒有政黨傾向，他們才決定 2028。` });
  CH.lines($("#acad-id"), { xs: ys, series: [["taiwanese", "台灣人", NC[0]], ["both", "都是", NC[1]], ["chinese", "中國人", NC[2]]].map(([k, n, c]) => ({ name: n, color: c, values: N.identity[k] })), max: 70,
    note: "台灣人認同自 2020 起穩定在六成以上，中國人認同 2.5%。認同結構幾乎不動，代表 2028 的勝負不在認同，而在執政評價、候選人與藍白是否整合。" });
  CH.lines($("#acad-tondu"), { xs: ys, series: [["維持現狀", sq, NC[1]], ["偏向獨立", sum("lean_indep", "indep_asap"), NC[0]], ["偏向統一", sum("unify_asap", "lean_unify"), NC[2]]].map(([n, v, c]) => ({ name: n, color: c, values: v })), max: 70,
    note: "維持現狀佔六成，其中「永遠維持現狀」從 2018 的 24% 升到 34.4%，已超過「再決定」。統獨議題對兩大黨都難以動員新選民。" });
  const rows = ad.backtest.map(r => `<tr><td>${r.election}</td><td>${r.pid_year}</td><td>${fmt(r.pid_2p, 1)}%</td><td>${fmt(r.actual_2p, 1)}%</td><td>${r.resid > 0 ? "+" : ""}${fmt(r.resid, 1)}</td></tr>`).join("");
  $("#acad-bt").innerHTML = `<div class="table-scroll"><table><tr><th>總統大選</th><th>用哪年認同</th><th>認同換算綠營二黨</th><th>實際綠營二黨</th><th>實際 − 換算</th></tr>${rows}</table></div>
    <p class="hint">換算方式：民眾黨認同者 22% 投綠、62% 投藍白合（與模型相同）。過去五次平均「實際比認同換算高 ${fmt(ad.range.equal_weight - ad.raw, 1)} 點」，但 2024 有民眾黨後反而低 4.8 點，誤差標準差 ${fmt(ad.sd, 1)} 點，雜訊很大。</p>
    <p class="hint">模型做法：近期選舉權重較高（半衰期 8 年），校正值 ${ad.offset > 0 ? "+" : ""}${fmt(ad.offset, 2)} 點，${ys[last]} 認同換算 ${fmt(ad.raw, 1)}% → 學術訊號 <b>${fmt(F.signals.acad, 1)}%</b>。敏感度：五屆等權 ${fmt(ad.range.equal_weight, 1)}%、只看 2024 ${fmt(ad.range.only_2024, 1)}%。不同做法會讓賴清德整體勝率相差約 8 個百分點，所以這個訊號只給低權重。</p>`;
  const sh = A.shih_hsin, r = (D.pollster_track.ratings || []).find(x => x.pollster === "世新大學");
  $("#acad-shu").innerHTML = (r ? `<div class="kpis kpis4">${[[r.grade + " 級", "本站評分"], [`${fmt(r.mae, 1)} 點`, `平均誤差（${r.n} 筆）`], [`${r.bias_dpp > 0 ? "+" : ""}${fmt(r.bias_dpp, 1)} 點`, "綠營偏差（負＝低估民進黨）"], [r.winner_hit, "勝負命中"]].map(([v, l]) => `<div class="kpi"><div class="v">${v}</div><div class="l">${l}</div></div>`).join("")}</div>` : "")
    + `<p>${esc(sh.summary)}</p><p class="hint">${esc(sh.caveat)} 完整評分見「民調追蹤」中的機構排名。</p>`;
}

// ---------- 縣市下拉選單（小縣市如台北市在地圖上不好點） ----------
const ctySelect = (cur, id) => `<select class="cty-sel" id="${id}" aria-label="選擇縣市">${C.map(c => `<option value="${c.id}" ${c.id === cur ? "selected" : ""}>${esc(c.name)}</option>`).join("")}</select>`;
function pickCounty(id) { selCounty = id; legSel = null; cSel = null; cPick = null; dSel = null; legPick = null; renderMap(); renderDetail(); renderDistrict(); renderDistrictTable(); renderLegisMap(); renderCouncilMap(); renderIndigenous(); }
// ---------- 共用：得票長條（含人名） ----------
const voteBars = (rows, opt = {}) => {
  if (!rows || !rows.length) return '<p class="hint">—</p>';
  const mx = Math.max(...rows.map(r => r[2]));
  return `<div class="vbars">${rows.map(([name, p, pct, el]) => { const c = PC[p] || PC.IND, pn = PN[p] || (p === "IND" ? "無黨籍" : p);
    return `<div class="vb ${el ? "won" : ""}"><div class="vb-l"><span class="pill" style="background:${c}">${esc((PN[p] || p).slice(0, 1))}</span><b>${esc(name)}</b><span class="muted">${esc(pn)}</span>${el ? '<span class="won-tag">當選</span>' : ""}</div>
      <div class="vb-r"><div class="vb-t"><i style="width:${(pct / (opt.scale || mx) * 100).toFixed(1)}%;background:${c}"></i></div><span>${fmt(pct, 1)}%</span></div></div>`; }).join("")}</div>`;
};
const ABOR = new Set(["烏來區", "復興區", "和平區", "那瑪夏區", "桃源區", "茂林區"]);  // 直轄市山地原住民區：區長、區民代表由選舉產生
const councilFor = (cid, town) => (D.council_districts?.county?.[cid] || []).filter(x => x.kind === "geo" && x.towns.includes(town));

// ---------- 鄉鎮市區：點選後的詳細卡 ----------
function districtCard(cid, n, d) {
  if (!d) return `<p class="hint">${esc(n)} 沒有資料。</p>`;
  const leg = (d.legis || []).map(no => { const k = `${cid}-${no}`, x = F.legislative.districts.find(z => z.key === k); return x ? `<div class="kv"><b>第 ${no} 選區</b>：2024 ${pillP(x.party2024)}${esc(x.winner2024)}・2028 綠營勝率 ${fmt(x.dpp_win_prob, 0)}%</div>` : ""; }).join("");
  const cds = councilFor(cid, n);
  const pres = d.pres2024 ? [["賴清德", "DPP", d.pres2024.DPP], ["侯友宜", "KMT", d.pres2024.KMT], ["柯文哲", "TPP", d.pres2024.TPP]].sort((a, b) => b[2] - a[2]) : null;
  return `<div class="dcard">
    <div class="dcard-h"><h4>${esc(n)}${ABOR.has(n) ? '<span class="abor-tag">直轄市山地原住民區</span>' : ""}</h4><button class="theme-btn" id="dcard-back">← 全縣</button></div>
    <div class="dstats"><div><b>${d.pop.toLocaleString()}</b><span>人口</span></div><div><b>${fmt(d.age65, 1)}%</b><span>65 歲以上</span></div><div><b>${fmt(d.young, 1)}%</b><span>青年 20–39</span></div><div><b>${fmt(d.ind, 1)}%</b><span>原住民</span></div></div>
    <h5>2026 ${esc(byId[cid].name.slice(-1) === "市" ? "市長" : "縣長")}（本區得票）</h5>${voteBars(d.mayor2026, { scale: 100 })}
    ${d.township2026 ? `<h5>2026 ${ABOR.has(n) ? "原住民區長" : esc(n.slice(-1)) + "長"}</h5>${voteBars(d.township2026, { scale: 100 })}` : ""}
    ${cds.map(x => `<h5>2026 議員：第 ${x.no} 選區（應選 ${x.seats} 席${x.towns.length > 1 ? `，含${x.towns.map(esc).join("、")}` : ""}）</h5>${voteBars(x.cands.filter(r => r[4]).map(r => [r[0], r[1], r[2], 1]))}
      <p class="hint" style="margin-top:2px">落選：${x.cands.filter(r => !r[4]).map(r => `${esc(r[0])}（${(PN[r[1]] || r[1]).slice(0, 1)} ${fmt(r[2], 1)}%）`).join("、") || "無"}</p>`).join("")}
    ${(d.rep2026 || []).map(x => `<h5>2026 ${ABOR.has(n) ? "原住民區民" : x.ind ? "原住民" : ""}代表：第 ${x.no} 選區（應選 ${x.seats} 席）</h5>${voteBars(x.c.filter(r => r[3]).map(r => [r[0], r[1], r[2], 1]))}
      ${x.c.some(r => !r[3]) ? `<p class="hint" style="margin-top:2px">落選：${x.c.filter(r => !r[3]).map(r => `${esc(r[0])}（${(PN[r[1]] || r[1]).slice(0, 1)} ${fmt(r[2], 1)}%）`).join("、")}</p>` : ""}`).join("")}
    <h5>2024 總統（本區得票）</h5>${voteBars(pres, { scale: 100 })}
    ${leg ? `<h5>立委選區</h5>${leg}` : ""}
    <div id="vblock"></div>
  </div>`;
}
const pillP = p => `<span class="pill" style="background:${PC[p] || PC.IND}" title="${esc(PN[p] || (p === "IND" ? "無黨籍" : p))}">${esc(PILL1[p] || String(p).slice(0, 1))}</span>`;

// ---------- 村里長（點鄉鎮市區後，在詳細卡內顯示） ----------
let vPick = null, vMode = "chief";
const RDC = DARK ? ["#3987e5", "#d95926", "#199e70", "#c98500", "#d55181", "#9085e9", "#e66767", "#0ca30c"] : ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#6250d6", "#e34948", "#008300"];
function villageBlock(cid, town) {
  const host = document.getElementById("vblock"); if (!host) return;
  if (!window.TW_VILL || !window.TW_VILL[cid]) {
    host.innerHTML = '<p class="hint">載入村里長資料中…</p>';
    return loadScript(`geo/villages/${cid}.js`, () => villageBlock(cid, town));
  }
  const T = window.TW_VILL[cid][town];
  if (!T) { host.innerHTML = '<p class="hint">沒有這個區的村里資料。</p>'; return; }
  const R = T.r || {}, names = Object.keys(T.v);
  const dd = (DS[cid] || {})[town] || {}, reps = (dd.rep2026 || []).filter(x => !x.ind), hasRp = !!T.rp && reps.length > 0;
  const unit0 = town.endsWith("鄉") ? "村" : "里";
  const modes = [["chief", unit0 + "長"]];
  if (T.vv) modes.push(["mayor", (byId[cid].name.slice(-1) === "市" ? "市長" : "縣長") + "得票"], ["council", "議員得票"]);
  if (T.vv && Object.values(T.vv).some(r => r.town)) modes.splice(2, 0, ["town", town.slice(-1) + "長得票"]);
  if (T.vv && Object.values(T.vv).some(r => r.rep)) modes.splice(modes.findIndex(m => m[0] === "council") + 1, 0, ["vrep", "代表得票"]);
  if (T.v24) modes.push(["leg", "2024 立委"], ["pres", "2024 總統"]);
  if (T.pl) modes.push(["pl", "2024 政黨票"]);
  if (hasRp) modes.push(["rep", "代表選區"]);
  if (!modes.some(m => m[0] === vMode)) vMode = "chief";
  const tabs = modes.length > 1 ? `<div class="d-tabs">${modes.map(([k, l]) => `<button data-mode="${k}" class="${k === vMode ? "on" : ""}">${l}</button>`).join("")}</div>` : "";
  const bind = () => {
    host.querySelectorAll("[data-mode]").forEach(b => b.onclick = () => { vMode = b.dataset.mode; villageBlock(cid, town); });
    host.querySelectorAll("[data-v]").forEach(el => el.addEventListener("click", () => { vPick = el.dataset.v; villageBlock(cid, town); }));
  };
  if (vMode === "rep") { repBlock(cid, town, T, reps, host, names, tabs); return bind(); }
  if (["mayor", "town", "council", "leg", "pres", "vrep", "pl"].includes(vMode)) { voteMapBlock(cid, town, T, host, vMode === "vrep" ? "rep" : vMode, tabs); return bind(); }
  const unit = town.endsWith("鄉") ? "村" : "里";
  const win = n => (R[n] || []).find(x => x[3]) || null;
  const col = n => { const w = win(n); if (!w) return DARK ? "#2a2a2e" : "#ecebe6"; const c = PC[w[1]] || PC.IND; return w[1] === "IND" ? mix(DARK ? "#1a1a19" : "#ffffff", c, .55) : c; };
  const cnt = {}; names.forEach(n => { const w = win(n); const k = w ? (PC[w[1]] && w[1] !== "IND" ? w[1] : "IND") : "none"; cnt[k] = (cnt[k] || 0) + 1; });
  const [x0, y0, x1, y1] = T.bbox, pad = Math.max(x1 - x0, y1 - y0) * .03 + 1;
  const order = names.concat(T.extra || []).sort((a, b) => a.localeCompare(b, "zh-Hant"));
  host.innerHTML = `${tabs}<h5>2026 ${unit}長（${names.length} 個${unit}）　${["KMT", "DPP", "TPP", "IND"].filter(k => cnt[k]).map(k => `${pillP(k)}${cnt[k]}`).join(" ")}${cnt.none ? `　<span class="muted">無人登記／待補 ${cnt.none}</span>` : ""}</h5>
    <div class="vgrid">
      <svg viewBox="${x0 - pad} ${y0 - pad} ${x1 - x0 + 2 * pad} ${y1 - y0 + 2 * pad}" class="twmap vmap" role="img" aria-label="${esc(town)}各${unit}${unit}長政黨">
        ${names.map(n => `<path class="cty vv ${n === vPick ? "picked" : ""}" data-v="${esc(n)}" d="${T.v[n]}" fill="${col(n)}"><title>${esc(n)}</title></path>`).join("")}
      </svg>
      <div class="vlist">${order.map(n => { const rs = R[n] || [], w = win(n);
        return `<div class="vrow ${n === vPick ? "on" : ""}" data-v="${esc(n)}"><b>${esc(n)}${T.v[n] ? "" : '<sup class="vnew" title="2024 年後新設或調整的村里，地圖仍是舊邊界，可在名單點選看得票">新</sup>'}</b>${w ? `<span>${pillP(w[1])}${esc(w[0])}<i>${rs.length > 1 ? fmt(w[2], 1) + "%" : "同額"}</i></span>` : '<span class="muted">—</span>'}</div>`; }).join("")}</div>
    </div>
    ${vPick && R[vPick] ? `<div class="vdetail"><h5>${esc(vPick)}：全部候選人</h5>${voteBars(R[vPick].map(r => [r[0], r[1], r[2], r[3]]), { scale: 100 })}</div>` : `<p class="hint">點地圖或名單上的${unit}，看全部候選人得票。灰白色：無黨籍當選（大多數村里長未掛政黨）；「—」為已整併或改名的舊村里，村里界線為內政部國土測繪中心 2026 年 11 月版。</p>`}`;
  bind();
}
const chiefLine = (T, v) => { const rs = (T && T.r && T.r[v]) || []; const w = rs.find(r => r[3]); if (!w) return ""; const u = v.endsWith("村") ? "村" : "里";
  return `<h5>2026 ${u}長</h5>${voteBars(rs.map(r => [r[0], r[1], r[2], r[3]]), { scale: 100 })}`; };
// ---------- 村里得票地圖（六都：市長、議員，由各投開票所加總） ----------
function voteMapBlock(cid, town, T, host, mode, tabs) {
  const unit = town.endsWith("鄉") ? "村" : "里";
  const VV = T.vv || {}, V4 = T.v24 || {}, names = Object.keys(T.v);
  const PRES = { DPP: "賴清德", KMT: "侯友宜", TPP: "柯文哲" };
  const rowsFor = n => mode === "mayor" ? VV[n]?.mayor : mode === "town" ? VV[n]?.town : mode === "rep" ? VV[n]?.rep : mode === "council" ? VV[n]?.council : mode === "leg" ? V4[n]?.L
    : mode === "pl" ? (T.pl?.[n] ? Object.entries(T.pl[n]).map(([k, v]) => [D.partylist_2024?.names?.[k] || k, PC[k] ? k : "IND", v, 0]) : null)
    : (V4[n]?.P && Object.keys(V4[n].P).length ? Object.entries(V4[n].P).map(([k, v]) => [PRES[k], k, v, 0]).sort((a, b) => b[2] - a[2]) : null);
  const partyShare = rows => { const s = {}; (rows || []).forEach(r => { const p = PC[r[1]] ? r[1] : "IND"; s[p] = (s[p] || 0) + r[2]; }); return s; };
  const lead = n => { const rows = rowsFor(n); if (!rows || !rows.length) return null;
    if (mode !== "council") { const [a, b] = rows; return { p: a[1], m: a[2] - (b ? b[2] : 0), label: `${a[0]} ${fmt(a[2], 1)}%`, name: a[0] }; }
    const s = Object.entries(partyShare(rows)).sort((x, y) => y[1] - x[1]); return { p: s[0][0], m: s[0][1] - (s[1] ? s[1][1] : 0), label: `${PN[s[0][0]] || "無黨籍"} ${fmt(s[0][1], 1)}%`, name: PN[s[0][0]] || "無黨籍" }; };
  const col = n => { const l = lead(n); if (!l) return DARK ? "#2a2a2e" : "#ecebe6"; return mix(DARK ? "#1a1a19" : "#ffffff", PC[l.p] || PC.IND, Math.min(1, .3 + l.m / 30)); };
  const [x0, y0, x1, y1] = T.bbox, pad = Math.max(x1 - x0, y1 - y0) * .03 + 1;
  const order = names.concat(T.extra || []).sort((a, b) => a.localeCompare(b, "zh-Hant"));
  const wins = {}; names.forEach(n => { const l = lead(n); if (!l) return; wins[l.name] = wins[l.name] || { n: 0, p: l.p }; wins[l.name].n++; });
  const legNos = [...new Set(Object.values(V4).map(r => r.leg).filter(Boolean))];
  const title = { mayor: `2026 ${byId[cid].name.slice(-1) === "市" ? "市長" : "縣長"}：各${unit}得票`, council: `2026 議員：各${unit}政黨得票（第 ${[...new Set(Object.values(VV).map(r => r.council_no).filter(Boolean))].join("、") || "—"} 選區）`,
    town: `2026 ${esc(town.slice(-1))}長：各${unit}得票`,
    rep: `2026 代表：各${unit}得票第一名（第 ${[...new Set(Object.values(VV).map(r => r.rep_no).filter(Boolean))].join("、") || "—"} 選區）`,
    pl: `2024 政黨票：各${unit}第一大黨`,
    leg: `2024 區域立委：各${unit}得票（第 ${legNos.join("、")} 選區）`, pres: `2024 總統：各${unit}得票` }[mode];
  host.innerHTML = `${tabs}<h5>${title}　${Object.entries(wins).sort((a, b) => b[1].n - a[1].n).map(([k, w]) => `${pillP(w.p)}${esc(k)} ${w.n}`).join("　")}</h5>
    <div class="vgrid">
      <svg viewBox="${x0 - pad} ${y0 - pad} ${x1 - x0 + 2 * pad} ${y1 - y0 + 2 * pad}" class="twmap vmap" role="img" aria-label="${esc(town)}各${unit}得票">
        ${names.map(n => `<path class="cty vv ${n === vPick ? "picked" : ""}" data-v="${esc(n)}" d="${T.v[n]}" fill="${col(n)}"><title>${esc(n)}${lead(n) ? "：" + lead(n).label : ""}</title></path>`).join("")}
      </svg>
      <div class="vlist">${order.map(n => { const l = lead(n);
        return `<div class="vrow ${n === vPick ? "on" : ""}" data-v="${esc(n)}"><b>${esc(n)}${T.v[n] ? "" : '<sup class="vnew" title="2024 年後新設或調整的村里，地圖仍是舊邊界，可在名單點選看得票">新</sup>'}</b>${l ? `<span>${pillP(l.p)}${esc(l.label)}</span>` : '<span class="muted">—</span>'}</div>`; }).join("")}</div>
    </div>
    ${vPick && rowsFor(vPick) ? `<div class="vdetail"><h5>${esc(vPick)}：${{ mayor: "縣市長", town: "鄉鎮市長", council: "議員", rep: "代表", leg: "立委", pres: "總統", pl: "各政黨" }[mode]}候選人在本${unit}的得票</h5>${voteBars(rowsFor(vPick).slice(0, mode === "council" || mode === "rep" ? 12 : 5).map(r => [r[0], r[1], r[2], 0]), { scale: mode === "council" || mode === "rep" ? undefined : 100 })}${chiefLine(T, vPick)}</div>`
      : `<p class="hint">點地圖或名單上的${unit}，看各候選人在該${unit}的得票。顏色越深＝領先越多。${mode === "leg" || mode === "pres" ? "資料：中選會選舉資料庫 2024 各投開票所結果依村里加總。" : "資料：中選會 2026 各投開票所結果依所屬" + unit + "加總（同一投開票所跨" + unit + "時平均分配）。"}</p>`}`;
}

function repBlock(cid, town, T, reps, host, names, tabs) {
  const unit = town.endsWith("鄉") ? "村" : "里";
  const nos = [...new Set(Object.values(T.rd))].sort((a, b) => a - b);
  const col = n => { const d = T.rd[n]; return d ? mix(DARK ? "#1a1a19" : "#ffffff", RDC[(d - 1) % RDC.length], .45) : (DARK ? "#2a2a2e" : "#ecebe6"); };
  const [x0, y0, x1, y1] = T.bbox, pad = Math.max(x1 - x0, y1 - y0) * .03 + 1;
  const fs = Math.max(x1 - x0, y1 - y0) / 14;
  host.innerHTML = `${tabs}
    <h5>2026 ${esc(town)}民代表：${reps.length} 個選區、${reps.reduce((a, x) => a + (x.seats || 0), 0)} 席</h5>
    <div class="vgrid">
      <svg viewBox="${x0 - pad} ${y0 - pad} ${x1 - x0 + 2 * pad} ${y1 - y0 + 2 * pad}" class="twmap vmap rmap" role="img" aria-label="${esc(town)}代表選區">
        ${names.map(n => `<path class="vv" d="${T.v[n]}" fill="${col(n)}" style="stroke:${col(n)}"><title>${esc(n)}：第 ${T.rd[n] || "?"} 選區</title></path>`).join("")}
        ${nos.map(d => `<path class="rpo" data-d="${d}" d="${T.rp[d] || ""}"/>`).join("")}
        <g class="rpl"></g>
      </svg>
      <div class="vlist">${reps.map(x => { const vs = names.filter(n => T.rd[n] === x.no);
        return `<div class="rrow"><b><i class="dot" style="background:${RDC[(x.no - 1) % RDC.length]}"></i>第 ${x.no} 選區・${x.seats} 席</b>
          <div class="muted small">${vs.map(esc).join("、")}</div>
          <div>${x.c.filter(r => r[3]).map(r => `<span class="nm">${pillP(r[1])}${esc(r[0])}</span>`).join(" ")}</div></div>`; }).join("")}</div>
    </div>
    <p class="hint">代表選區範圍依中選會選舉資料庫 2022 年各村里開票整理（2026 選區數相同者沿用）；顏色只用來區分選區，不代表政黨。各代表得票見上方「代表」欄。</p>`;
  const svg = host.querySelector(".rmap"), g = svg.querySelector(".rpl");
  svg.querySelectorAll(".rpo").forEach(el => { const b = el.getBBox(); if (!b.width) return;
    const t = document.createElementNS("http://www.w3.org/2000/svg", "text"); t.setAttribute("x", b.x + b.width / 2); t.setAttribute("y", b.y + b.height / 2 + fs * .35);
    t.setAttribute("class", "lgl"); t.style.fontSize = fs + "px"; t.textContent = el.dataset.d; g.appendChild(t); });
}

// ---------- 議員選區地圖 ----------
let cSel = null, cPick = null, cV = null;
function renderCouncilMap() {
  const host = $("#council-map"); if (!host) return;
  if (!window.TW_COUNCIL) return loadScript("geo/council.js", renderCouncilMap);
  const G = window.TW_COUNCIL, CD = D.council_districts?.county || {};
  const groups = {};  // 地圖區塊 → 該區塊內所有選區
  Object.entries(CD).forEach(([cid, lst]) => lst.forEach(x => { if (x.map) (groups[x.map] = groups[x.map] || []).push(x); }));
  const seatsOf = k => { const s = {}; (groups[k] || []).forEach(x => x.cands.forEach(r => { if (r[4]) { const p = PC[r[1]] ? r[1] : "IND"; s[p] = (s[p] || 0) + 1; } })); return s; };
  const color = k => { const s = seatsOf(k), tot = Object.values(s).reduce((a, b) => a + b, 0); if (!tot) return "#ccc";
    const dk = (s.DPP || 0) / Math.max(1, (s.DPP || 0) + (s.KMT || 0)); if (!s.DPP && !s.KMT) return mix(DARK ? "#1a1a19" : "#ffffff", PC.IND, .7);
    return diverge(dk); };
  const cty = cSel || selCounty || "TPE";
  const keys = Object.keys(G.paths), own = keys.filter(k => k.startsWith(cty + "-"));
  const bb = own.reduce((a, k) => { const b = G.bbox[k]; return [Math.min(a[0], b[0]), Math.min(a[1], b[1]), Math.max(a[2], b[2]), Math.max(a[3], b[3])]; }, [1e9, 1e9, -1e9, -1e9]);
  const pad = Math.max(bb[2] - bb[0], bb[3] - bb[1]) * .06 + .5;
  const vb = [bb[0] - pad, bb[1] - pad, bb[2] - bb[0] + 2 * pad, bb[3] - bb[1] + 2 * pad];
  const fs = Math.max(vb[2], vb[3]) / 24;
  const lum = h => { const [r, g, b] = hex(h); return (0.299 * r + 0.587 * g + 0.114 * b) / 255; };
  const lst = (CD[cty] || []);
  const ind = lst.filter(x => x.kind !== "geo");
  const tot = {}; lst.forEach(x => x.cands.forEach(r => { if (r[4]) { const p = PC[r[1]] ? r[1] : "IND"; tot[p] = (tot[p] || 0) + 1; } }));
  const pick = cPick && groups[cPick] ? cPick : null;
  const side = pick ? groups[pick].map(x => `<h5>第 ${x.no} 選區・應選 ${x.seats} 席</h5><p class="hint" style="margin:0 0 6px">${x.towns.map(esc).join("、")}</p>${voteBars(x.cands.map(r => [r[0], r[1], r[2], r[4]]))}`).join("") + `<button class="theme-btn" id="cm-back" style="margin-top:8px">← 全縣選區列表</button><div id="cm-vill"></div>`
    : `<div class="table-scroll"><table class="lg-table"><tr><th>選區</th><th>範圍</th><th>當選人</th></tr>
      ${lst.filter(x => x.kind === "geo").map(x => `<tr data-g="${x.map}"><td>${x.no}<br><span class="muted small">${x.seats} 席</span></td><td class="small muted">${x.towns.map(esc).join("、")}</td><td>${x.cands.filter(r => r[4]).map(r => `<span class="nm">${pillP(PC[r[1]] ? r[1] : "IND")}${esc(r[0])}</span>`).join(" ")}</td></tr>`).join("")}
      ${ind.map(x => `<tr><td>${x.no}<br><span class="muted small">${x.seats} 席</span></td><td class="small muted">${x.kind === "plain" ? "平地原住民" : "山地原住民"}（全縣）</td><td>${x.cands.filter(r => r[4]).map(r => `<span class="nm">${pillP(PC[r[1]] ? r[1] : "IND")}${esc(r[0])}</span>`).join(" ")}</td></tr>`).join("")}
      </table></div>`;
  host.innerHTML = `<h3>議員選區地圖：全台 ${Object.values(CD).reduce((a, l) => a + l.length, 0)} 個選區、919 席</h3>
    <div class="lg-grid">
      <div><svg viewBox="${G.viewBox.join(" ")}" class="twmap lgmap" role="img" aria-label="全國議員選區">
        ${keys.map(k => `<path class="cty lg ${k.startsWith(cty + "-") ? "sel-c" : ""}" data-g="${k}" d="${G.paths[k]}" fill="${color(k)}"/>`).join("")}
        <rect x="${vb[0]}" y="${vb[1]}" width="${vb[2]}" height="${vb[3]}" class="zoombox"/></svg>
        <div class="legend" style="margin-top:6px"><span>藍席多</span><i style="background:linear-gradient(90deg,${diverge(0)},${diverge(.5)},${diverge(1)})"></i><span>綠席多</span></div>
        <p class="hint">顏色＝該選區當選人中「民進黨席次 ÷（民進黨＋國民黨）」；灰色為全由無黨籍或其他政黨當選。點任一選區放大該縣市。</p></div>
      <div><h4 class="lg-title">${ctySelect(cty, "cm-sel")}：${lst.length} 個選區、${lst.reduce((a, x) => a + (x.seats || 0), 0)} 席　${Object.entries(tot).sort((a, b) => b[1] - a[1]).map(([p, n]) => `${pillP(p)}${n}`).join(" ")}</h4>
        <svg viewBox="${vb.join(" ")}" class="twmap lgzoom" role="img" aria-label="${esc(byId[cty].name)}議員選區">
          ${own.map(k => `<path class="cty lg ${k === pick ? "picked" : ""}" data-g="${k}" d="${G.paths[k]}" fill="${color(k)}" style="stroke-width:${fs / 9}"/>`).join("")}
          ${own.map(k => `<text x="${G.label[k][0]}" y="${G.label[k][1] + fs * .35}" class="lgl" style="font-size:${fs * (k.includes("+") ? .8 : 1)}px" fill="${lum(color(k)) < .55 ? "#fff" : "#111"}">${k.split("-")[1]}</text>`).join("")}
        </svg>
        <div class="cm-side">${side}</div>
      </div>
    </div>
    <p class="hint">選區與得票：中選會 2026 地方選舉開票網站；地圖以鄉鎮市區合併繪製（竹北市、新竹市東區與北區由兩個選區依村里分享，地圖上合併顯示為「1+2」「3+4」）。原住民選區不分地理範圍，列在表格最後。</p>`;
  const box = host.querySelector(".lg-grid"); box.style.position = "relative";
  const t = document.createElement("div"); t.className = "ctip"; t.hidden = true; box.appendChild(t);
  const tip = k => (groups[k] || []).map(x => `<b>第 ${x.no} 選區</b>（${x.seats} 席）${x.towns.map(esc).join("、")}<br>${x.cands.filter(r => r[4]).map(r => `${esc(r[0])}（${(PN[r[1]] || r[1]).slice(0, 1)}）`).join("、")}`).join("<br>");
  host.querySelectorAll("path[data-g]").forEach(el => {
    el.addEventListener("mousemove", e => { const r = box.getBoundingClientRect(); t.innerHTML = tip(el.dataset.g); t.hidden = false; t.style.left = Math.max(0, Math.min(e.clientX - r.left + 12, r.width - 240)) + "px"; t.style.top = (e.clientY - r.top + 12) + "px"; });
    el.addEventListener("mouseleave", () => { t.hidden = true; });
    el.addEventListener("click", () => { const c = el.dataset.g.split("-")[0]; t.hidden = true; if (c !== cty) { cSel = c; cPick = null; } else { cPick = el.dataset.g; cV = null; } renderCouncilMap(); });
  });
  host.querySelectorAll("tr[data-g]").forEach(el => el.addEventListener("click", () => { cPick = el.dataset.g; cV = null; renderCouncilMap(); }));
  const back = host.querySelector("#cm-back"); if (back) back.onclick = () => { cPick = null; renderCouncilMap(); };
  host.querySelector("#cm-sel").onchange = e => { cSel = e.target.value; cPick = null; renderCouncilMap(); };
  if (pick) councilVillages(cty, groups[pick]);
}
function councilVillages(cid, dists) {
  const host = document.getElementById("cm-vill"); if (!host) return;
  if (!window.TW_VILL || !window.TW_VILL[cid]) { host.innerHTML = '<p class="hint">載入各里得票中…</p>'; return loadScript(`geo/villages/${cid}.js`, () => councilVillages(cid, dists)); }
  const C = window.TW_VILL[cid], nos = new Set(dists.map(x => x.no)), towns = new Set(dists.flatMap(x => x.towns)), items = [];
  Object.entries(C).forEach(([town, T]) => { if (!towns.has(town)) return; Object.keys(T.v).forEach(v => { const r = (T.vv || {})[v]; if (r && r.council && (!r.council_no || nos.has(r.council_no))) items.push({ town, v, rows: r.council, d: T.v[v] }); else if (!r) items.push({ town, v, rows: null, d: T.v[v] }); }); });
  const withData = items.filter(x => x.rows);
  if (!withData.length) { host.innerHTML = '<p class="hint">這個選區的各里得票尚未整理完成。</p>'; return; }
  const col = x => { if (!x.rows) return DARK ? "#2a2a2e" : "#ecebe6"; const [a, b] = x.rows; return mix(DARK ? "#1a1a19" : "#ffffff", PC[a[1]] || PC.IND, Math.min(1, .35 + (a[2] - (b ? b[2] : 0)) / 20)); };
  const wins = {}; withData.forEach(x => { const a = x.rows[0]; wins[a[0]] = wins[a[0]] || { n: 0, p: a[1] }; wins[a[0]].n++; });
  const pick = cV && items.find(x => x.town + x.v === cV && x.rows);
  host.innerHTML = `<div class="legv"><h4 class="lg-title">各里得票第一名（${withData.length} 個村里）　${Object.entries(wins).sort((a, b) => b[1].n - a[1].n).map(([k, w]) => `${pillP(w.p)}${esc(k)} ${w.n}`).join("　")}</h4>
    <div class="vgrid"><svg class="twmap vmap legvmap" role="img" aria-label="議員選區各里得票">${items.map((x, i) => `<path class="cty vv ${pick === x ? "picked" : ""}" data-i="${i}" d="${x.d}" fill="${col(x)}"><title>${esc(x.town + x.v)}${x.rows ? "：" + esc(x.rows[0][0]) + " " + fmt(x.rows[0][2], 1) + "%" : ""}</title></path>`).join("")}</svg>
    <div>${pick ? `<h5>${esc(pick.town + pick.v)}：各議員候選人得票</h5>${voteBars(pick.rows.map(r => [r[0], r[1], r[2], 0]))}${chiefLine(C[pick.town], pick.v)}`
      : `<p class="hint">顏色＝該村里得票第一名的議員候選人政黨，越深代表領先越多。點任一村里看所有候選人在該村里的得票。資料：中選會 2026 各投開票所結果依村里加總。</p>`}</div></div></div>`;
  const svg = host.querySelector(".legvmap"); const b = svg.getBBox(); const pd = Math.max(b.width, b.height) * .03;
  svg.setAttribute("viewBox", `${b.x - pd} ${b.y - pd} ${b.width + 2 * pd} ${b.height + 2 * pd}`);
  svg.querySelectorAll("[data-i]").forEach(el => el.addEventListener("click", () => { const x = items[+el.dataset.i]; if (!x.rows) return; cV = x.town + x.v; councilVillages(cid, dists); }));
}

// ---------- 鄉鎮市區選民結構 ----------
let DS = D.districts?.county || {};
let dLayer = "age65", dSel = null;
const DLAYERS = {
  age65: { name: "高齡（65+）", val: d => d.age65, lo: 10, hi: 32, unit: "%", legend: ["10%", "32%+"] },
  young: { name: "青年（20–39 歲）", val: d => d.young, lo: 20, hi: 40, unit: "%", legend: ["20%", "40%+"], help: "20–39 歲佔 20 歲以上人口的比例，約等於年輕選民的比重。" },
  ind: { name: "原住民", val: d => d.ind, lo: 0, hi: 90, sqrt: true, unit: "%", legend: ["0%", "90%"] },
  pop: { name: "人口", val: d => d.pop, sqrt: true, legend: ["人少", "人多"] },
  mayor: { name: "2026 縣市長", val: d => d.mayor2026, cand: true },
  town: { name: "2026 鄉鎮市長／原住民區長", val: d => d.township2026, cand: true },
  rep: { name: "2026 鄉鎮市民代表／原住民區民代表", val: d => d.rep2026, repl: true },
  pres: { name: "2024 總統領先", val: d => d.pres2024, party: true },
};
const repSeats = v => { const s = {}; v.forEach(x => x.c.forEach(r => { if (r[3]) { const p = PC[r[1]] ? r[1] : "IND"; s[p] = (s[p] || 0) + 1; } })); return s; };
const dColor = (L, v, mx) => {
  if (L.repl) { const s = repSeats(v), tot = Object.values(s).reduce((a, b) => a + b, 0) || 1; const top = Object.entries(s).sort((a, b) => b[1] - a[1])[0]; return mix(DARK ? "#1a1a19" : "#ffffff", PC[top[0]] || PC.IND, top[0] === "IND" ? .25 + .5 * top[1] / tot : .3 + .7 * top[1] / tot); }
  if (L.cand) { const [a, b] = v; const pc = PC[a[1]] || PC.IND; return mix(DARK ? "#1a1a19" : "#ffffff", pc, Math.min(1, .35 + (a[2] - (b ? b[2] : 0)) / 35)); }
  if (L.party) { const k = Object.entries(v).sort((a, b) => b[1] - a[1]); return mix(DARK ? "#1a1a19" : "#ffffff", PC[k[0][0]], Math.min(1, .35 + (k[0][1] - k[1][1]) / 35)); }
  const lo = L.lo ?? 0, hi = L.hi ?? mx;
  let t = Math.max(0, Math.min(1, (v - lo) / (hi - lo)));
  return seq(L.sqrt ? Math.sqrt(t) : t);
};
const dLab = (L, v) => {
  if (L.repl) { const s = repSeats(v); return Object.entries(s).sort((a, b) => b[1] - a[1]).map(([k, n]) => `${(PN[k] || "無").slice(0, 1)}${n}`).join(" "); }
  if (L.cand) return `${v[0][0]} ${fmt(v[0][2], 0)}%`;
  if (L.party) { const k = Object.entries(v).sort((a, b) => b[1] - a[1])[0]; return `${PN[k[0]].slice(0, 1)} ${fmt(k[1], 0)}%`; }
  if (!L.unit) return v >= 1e4 ? `${fmt(v / 1e4, 1)} 萬` : v.toLocaleString();
  return `${fmt(v, 1)}%`;
};
function loadTowns(cb) {
  if (window.TW_TOWNS) return cb();
  const v = (document.querySelector('script[src*="data.js"]')?.src.match(/v=(\d+)/) || [])[1] || "";
  const s = document.createElement("script");
  s.src = `geo/towns.js?v=${v}`; s.onload = cb;
  s.onerror = () => { $("#district").innerHTML = `<p class="hint">鄉鎮市區地圖載入失敗，請重新整理。</p>`; };
  document.head.appendChild(s);
}
function renderDistrict() {
  const host = $("#district"); if (!host || !selCounty) return;
  loadTowns(() => {
    const c = byId[selCounty], G = window.TW_TOWNS[selCounty], data = DS[selCounty] || {};
    const L = DLAYERS[dLayer], names = Object.keys(G.paths);
    const mx = Math.max(...names.map(n => data[n]?.pop || 0));
    const cells = names.map(n => { const d = data[n]; const v = d ? L.val(d) : null;
      if (v == null && d && (L.cand || L.repl) && dLayer !== "mayor") {  // 直轄市一般區沒有區長／區民代表 → 改用議員選區當選人
        const cds = councilFor(selCounty, n), s = {}; cds.forEach(x => x.cands.forEach(r => { if (r[4]) { const p = PC[r[1]] ? r[1] : "IND"; s[p] = (s[p] || 0) + 1; } }));
        const tot = Object.values(s).reduce((a2, b2) => a2 + b2, 0);
        if (tot) { const top = Object.entries(s).sort((x, y) => y[1] - x[1])[0];
          return { n, d, v: null, fb: { s, no: cds.map(x => x.no) }, bg: mix(DARK ? "#1a1a19" : "#ffffff", PC[top[0]] || PC.IND, .18 + .45 * top[1] / tot) }; } }
      return { n, d, v, bg: v == null ? "#cccccc" : dColor(L, v, mx) }; });
    const lum = h => { const [r, g, b] = hex(h); return (0.299 * r + 0.587 * g + 0.114 * b) / 255; };
    const showLab = true;
    const [, , vw, vh] = G.viewBox;
    const tot = cells.reduce((a, x) => a + (x.d?.pop || 0), 0);
    let side;
    if (L.repl) {
      const tot = {}; let seats = 0;
      cells.forEach(x => { if (!x.v) return; const s = repSeats(x.v); Object.entries(s).forEach(([k, n]) => tot[k] = (tot[k] || 0) + n); seats += x.v.reduce((a, d) => a + (d.seats || 0), 0); });
      const none = cells.filter(x => !x.v).length;
      side = `<p>全縣代表當選人（${seats} 席）：</p><p>${Object.entries(tot).sort((a, b) => b[1] - a[1]).map(([k, n]) => `${pillP(k)}${PN[k] || "無黨籍"} ${n}`).join("<br>")}</p><p class="hint">顏色＝各鄉鎮市代表會的最大黨，越深代表過半越多。無黨籍多為地方派系，未必中立。${cells.some(x => x.fb) ? "淡色區塊為直轄市一般區（沒有區民代表），改以議員選區當選人的政黨比例上色。" : ""}點任一區看每位代表的姓名。</p>`;
    } else if (L.cand) {
      const w = {}, pty = {};
      cells.forEach(x => { if (!x.v) return; const a = x.v[0]; w[a[0]] = (w[a[0]] || 0) + 1; pty[a[0]] = a[1]; });
      const none = cells.filter(x => !x.v).length;
      side = `<p>各區得票領先：</p><p>${Object.entries(w).sort((a, b) => b[1] - a[1]).map(([n, k]) => `<span class="pill" style="background:${PC[pty[n]] || PC.IND}">${PN[pty[n]]?.slice(0, 1) || "無"}</span>${esc(n)} ${k} 區`).join("<br>")}</p>${cells.some(x => x.fb) ? `<p class="hint">淡色區塊為直轄市一般區：區長官派、沒有區民代表，改以該區<b>議員選區當選人</b>的政黨比例上色（點區可看議員名單）。</p>` : (none ? `<p class="hint">${none} 區沒有這項選舉，以灰色表示。</p>` : "")}<p class="hint">顏色越深代表領先幅度越大；各區完整得票見下方表格。</p>`;
    } else if (L.party) {
      const w = {};
      cells.forEach(x => { if (!x.v) return; const k = Object.entries(x.v).sort((a, b) => b[1] - a[1])[0][0]; w[k] = (w[k] || 0) + 1; });
      side = `<p>${names.length} 個鄉鎮市區中，2024 總統得票領先：</p><p>${Object.entries(w).sort((a, b) => b[1] - a[1]).map(([k, n]) => `<span class="pill" style="background:${PC[k]}">${PN[k]}</span> ${n} 區`).join("　")}</p><p class="hint">顏色越深代表領先幅度越大。</p>`;
    } else {
      const r = cells.filter(x => x.v != null).sort((a, b) => b.v - a.v);
      const lo = L.lo ?? 0, hi = L.hi ?? mx;
      side = `<div class="legend d-leg"><span>${L.legend[0]}</span><i style="background:linear-gradient(90deg,${dColor(L, lo, mx)},${dColor(L, (lo + hi) / 2, mx)},${dColor(L, hi, mx)})"></i><span>${L.legend[1]}</span></div>
        ${L.help ? `<p class="hint">${L.help}</p>` : ""}
        <div class="d-rank"><div><b>最高</b>${r.slice(0, 5).map(x => `<span>${esc(x.n)}　${dLab(L, x.v)}</span>`).join("")}</div><div><b>最低</b>${r.slice(-5).reverse().map(x => `<span>${esc(x.n)}　${dLab(L, x.v)}</span>`).join("")}</div></div>`;
    }
    if (dSel && data[dSel]) side = districtCard(selCounty, dSel, data[dSel]);
    host.innerHTML = `<h3>${esc(c.name)}：鄉鎮市區選民結構</h3>
      <div class="d-tabs">${Object.entries(DLAYERS).map(([k, x]) => `<button class="${k === dLayer ? "on" : ""}" data-k="${k}">${x.name}</button>`).join("")}</div>
      <div class="d-grid">
        <svg viewBox="0 0 ${vw} ${vh}" class="twmap dmap" role="img" aria-label="${esc(c.name)}各鄉鎮市區${L.name}">
          ${cells.map((x, i) => `<path class="cty dt ${x.n === dSel ? "picked" : ""}" data-i="${i}" d="${G.paths[x.n]}" fill="${x.bg}"><title>${esc(x.n)}</title></path>`).join("")}
          ${showLab ? cells.filter(x => (G.label[x.n][2] || 0) > 260).map(x => { const [lx, ly] = G.label[x.n]; return `<text class="lab dl" x="${lx}" y="${ly + 3}" fill="${lum(x.bg) < .55 ? "#fff" : "#111"}">${esc(x.n.length > 2 ? x.n.slice(0, -1) : x.n)}</text>`; }).join("") : ""}
        </svg>
        <div>${side}
          <p class="hint">${dSel ? "" : "點地圖上任一區，可看該區各級選舉的政黨比例與候選人姓名。"}${names.length} 個鄉鎮市區、戶籍人口 ${tot.toLocaleString()} 人。資料：內政部戶政司 2025 年 12 月底村里資料加總；2024 總統得票：中選會。滑過或點選地圖可看各區完整數字；點選上方台灣地圖可切換縣市。</p>
        </div>
      </div>`;
    host.querySelectorAll(".d-tabs button").forEach(b => b.onclick = () => { dLayer = b.dataset.k; renderDistrict(); });
    const bk = host.querySelector("#dcard-back"); if (bk) bk.onclick = () => { dSel = null; renderDistrict(); };
    if (dSel && data[dSel]) villageBlock(selCounty, dSel);
    const tipHtml = i => {
      const x = cells[+i], d = x.d; if (!d) return `<b>${esc(x.n)}</b><br>無資料`;
      const p = d.pres2024 ? Object.entries(d.pres2024).sort((a, b) => b[1] - a[1]).map(([k, v]) => `${PILL1[k]} ${fmt(v, 1)}%`).join("、") : "—";
      const cs = a => a ? a.slice(0, 2).map(([n, pt, v]) => `${esc(n)}（${PN[pt]?.slice(0, 1) || "無"}）${fmt(v, 1)}%`).join("、") : "—";
      return `<b>${esc(x.n)}</b>${d.legis?.length ? `　立委第 ${d.legis.join("、")} 選區` : ""}<br>人口 ${d.pop.toLocaleString()}・65+ ${fmt(d.age65, 1)}%・青年 ${fmt(d.young, 1)}%・原住民 ${fmt(d.ind, 1)}%<br>2026 縣市長：${cs(d.mayor2026)}${d.township2026 ? `<br>2026 鄉鎮市長：${cs(d.township2026)}` : ""}${councilFor(selCounty, x.n).map(c => `<br>議員第 ${c.no} 選區：${c.cands.filter(r => r[4]).map(r => `${esc(r[0])}（${(PN[r[1]] || r[1]).slice(0, 1)}）`).join("、")}`).join("")}<br>2024 總統：${p}`;
    };
    const box = host.querySelector(".d-grid"); box.style.position = "relative";
    const t = document.createElement("div"); t.className = "ctip"; t.hidden = true; box.appendChild(t);
    const show = (el, e) => { const r = box.getBoundingClientRect(); t.innerHTML = tipHtml(el.dataset.i); t.hidden = false; t.style.left = Math.max(0, Math.min(e.clientX - r.left + 12, r.width - 210)) + "px"; t.style.top = (e.clientY - r.top + 12) + "px"; };
    host.querySelectorAll(".dt").forEach(el => {
      el.addEventListener("mousemove", e => show(el, e));
      el.addEventListener("click", () => { t.hidden = true; dSel = cells[+el.dataset.i].n; vPick = null; renderDistrict(); if (innerWidth < 900) host.querySelector(".dcard")?.scrollIntoView({ behavior: "smooth", block: "start" }); });
      el.addEventListener("mouseleave", () => { t.hidden = true; });
    });
  });
}

// ---------- 版面：章節導覽、最後更新、更新紀錄 ----------
(() => {
  const secs = [...document.querySelectorAll("section.chapter")];
  const items = secs.map((s, i) => ({ id: s.id, name: s.dataset.ch, no: String(i).padStart(2, "0") }));
  $("#chapnav-side").innerHTML = items.map(x => `<a href="#${x.id}" data-id="${x.id}"><span>${x.no}</span>${esc(x.name)}</a>`).join("");
  $("#chapnav-top").innerHTML = items.map(x => `<a href="#${x.id}" data-id="${x.id}">${esc(x.name)}</a>`).join("");
  const links = [...document.querySelectorAll("#chapnav-side a, #chapnav-top a")];
  const setOn = id => links.forEach(a => a.classList.toggle("on", a.dataset.id === id));
  const io = new IntersectionObserver(es => {
    const vis = es.filter(e => e.isIntersecting).sort((a, b) => a.boundingClientRect.top - b.boundingClientRect.top)[0];
    if (vis) { setOn(vis.target.id); const a = document.querySelector(`#chapnav-top a[data-id="${vis.target.id}"]`); a && a.scrollIntoView({ block: "nearest", inline: "center" }); }
  }, { rootMargin: "-80px 0px -60% 0px" });
  secs.forEach(s => io.observe(s));
  setOn(items[0].id);
  // 最後更新（台灣時間）
  const b = new Date(D.built + "+08:00"), now = new Date();
  const h = Math.max(0, (now - b) / 36e5);
  const rel = h < 1 ? "1 小時內" : h < 24 ? `${Math.floor(h)} 小時前` : `${Math.floor(h / 24)} 天前`;
  const fresh = h < 36;
  const stamp = D.built.replace("T", " ").slice(0, 16);
  $("#updated-top").innerHTML = `${fresh ? '<i class="fresh"></i>' : ""}<span class="lbl">最後更新 </span><b><span class="yr">${stamp.slice(0, 5)}</span>${stamp.slice(5)}</b>`;
  $("#updated-side").innerHTML = `${fresh ? '<i class="fresh" style="display:inline-block;width:7px;height:7px;border-radius:50%;background:#2e8b2e;margin-right:5px"></i>' : ""}最後更新（台灣時間）<b>${stamp}</b>${rel}・資料截至 ${esc(F.as_of)}<br>每日 07:30 自動檢查更新`;
  const WL = D.ai_views?.claude?.watchlist || [];
  $("#changelog").innerHTML = WL.length ? `<ol class="chlog">${WL.map(i => `<li>${esc(i)}</li>`).join("")}</ol><p class="hint" style="margin-top:8px">這些事件發生時，模型與網站會在每日更新中反映。</p>` : '<p class="hint">—</p>';
})();

// ---------- 立委選區地圖 ----------
let legSel = null, legLayer = "prob", legPick = null, legV = null;
function loadScript(src, cb) {
  const v = (document.querySelector('script[src*="data.js"]')?.src.match(/v=(\d+)/) || [])[1] || "";
  const s = document.createElement("script"); s.src = `${src}?v=${v}`; s.onload = cb; document.head.appendChild(s);
}
function renderLegisMap() {
  const host = $("#legis-map"); if (!host) return;
  if (!window.TW_LEGIS) return loadScript("geo/legis.js", renderLegisMap);
  const G = window.TW_LEGIS, LD = F.legislative.districts, RAW = Object.fromEntries((D.legislative?.districts || []).map(x => [`${x.county}-${x.no}`, x]));
  const byKey = Object.fromEntries(LD.map(d => [d.key, d]));
  const COMP = D.legis_composition?.districts || {};
  const cty = legSel || selCounty || "TPE";
  const keys = Object.keys(G.paths);
  const color = k => { const d = byKey[k]; if (!d) return "#ccc"; return legLayer === "prob" ? diverge(d.dpp_win_prob / 100) : mix(DARK ? "#1a1a19" : "#ffffff", PC[d.party2024] || PC.IND, .8); };
  const nm = k => { const [c, n] = k.split("-"); const cn = byId[c].name; return keys.filter(x => x.startsWith(c + "-")).length > 1 ? `${cn}第 ${n} 選區` : `${cn}選區`; };
  const own = keys.filter(k => k.startsWith(cty + "-"));
  const bb = own.reduce((a, k) => { const b = G.bbox[k]; return [Math.min(a[0], b[0]), Math.min(a[1], b[1]), Math.max(a[2], b[2]), Math.max(a[3], b[3])]; }, [1e9, 1e9, -1e9, -1e9]);
  const pad = Math.max(bb[2] - bb[0], bb[3] - bb[1]) * .06 + .5;
  const vb = [bb[0] - pad, bb[1] - pad, bb[2] - bb[0] + 2 * pad, bb[3] - bb[1] + 2 * pad];
  const fs = Math.max(vb[2], vb[3]) / 22;
  const lum = h => { const [r, g, b] = hex(h); return (0.299 * r + 0.587 * g + 0.114 * b) / 255; };
  const list = own.map(k => byKey[k]).filter(Boolean).sort((a, b) => a.no - b.no);
  host.innerHTML = `<h3>立委選區地圖：73 個區域選區</h3>
    <div class="d-tabs"><button data-l="prob" class="${legLayer === "prob" ? "on" : ""}">2028 綠營勝率</button><button data-l="win" class="${legLayer === "win" ? "on" : ""}">2024 當選政黨</button></div>
    <div class="lg-grid">
      <div><svg viewBox="${G.viewBox.join(" ")}" class="twmap lgmap" role="img" aria-label="全國立委選區">
        ${keys.map(k => `<path class="cty lg ${k.startsWith(cty + "-") ? "sel-c" : ""}" data-k="${k}" d="${G.paths[k]}" fill="${color(k)}"/>`).join("")}
        <rect x="${vb[0]}" y="${vb[1]}" width="${vb[2]}" height="${vb[3]}" class="zoombox"/>
      </svg><p class="hint">點選任一選區，即可放大該縣市的選區。</p></div>
      <div><h4 class="lg-title">${ctySelect(cty, "lg-sel")}：${own.length} 個選區</h4>
        <svg viewBox="${vb.join(" ")}" class="twmap lgzoom" role="img" aria-label="${esc(byId[cty].name)}立委選區">
          ${own.map(k => `<path class="cty lg" data-k="${k}" d="${G.paths[k]}" fill="${color(k)}" style="stroke-width:${fs / 9}"/>`).join("")}
          ${own.length > 1 ? own.map(k => `<text x="${G.label[k][0]}" y="${G.label[k][1] + fs * .35}" class="lgl" style="font-size:${fs}px" fill="${lum(color(k)) < .55 ? "#fff" : "#111"}">${k.split("-")[1]}</text>`).join("") : ""}
        </svg>
        <div class="table-scroll"><table class="lg-table"><tr><th>選區</th><th>2024 當選</th><th>綠勝率</th><th>範圍</th></tr>
        ${list.map(d => { const comp = (COMP[d.key] || []).map(t => t.town + (t.whole ? "" : "（部分）")).join("、");
          return `<tr data-k="${d.key}"><td>${d.no}</td><td><span class="pill" style="background:${PC[d.party2024] || PC.IND}">${PN[d.party2024]?.slice(0, 1) || "無"}</span>${esc(d.winner2024)}</td><td>${fmt(d.dpp_win_prob, 0)}%</td><td class="muted small">${esc(comp)}</td></tr>`; }).join("")}</table></div>
      </div>
    </div>
    <div class="legend" style="margin-top:8px">${legLayer === "prob" ? `<span>藍營勝</span><i style="background:linear-gradient(90deg,${diverge(0)},${diverge(.5)},${diverge(1)})"></i><span>綠營勝</span>` : Object.keys(PN).filter(k => k !== "IND").map(k => `<span><i class="dot" style="background:${PC[k]}"></i>${PN[k]}</span>`).join("")}</div>
    <div id="leg-vill"></div>
    <p class="hint">選區範圍：中選會「第 11 屆立法委員選舉選舉區範圍」，以 7,701 個村里合併繪製；2028 若重劃會更新。勝率來自與總統同一套模擬。</p>`;
  host.querySelectorAll(".d-tabs button").forEach(b => b.onclick = () => { legLayer = b.dataset.l; renderLegisMap(); });
  host.querySelector("#lg-sel").onchange = e => { legSel = e.target.value; legPick = null; renderLegisMap(); };
  const tipHtml = k => { const d = byKey[k], r = RAW[k]; if (!d) return nm(k);
    const comp = (COMP[k] || []).map(t => t.town + (t.whole ? "" : "（部分）")).join("、");
    return `<b>${esc(nm(k))}</b><br>2024：${esc(d.winner2024)}（${PN[d.party2024] || "無黨籍"}）${r ? `<br>綠 ${fmt(r.DPP, 1)}%・藍 ${fmt(r.KMT, 1)}%${r.TPP ? `・白 ${fmt(r.TPP, 1)}%` : ""}` : ""}<br>2028 綠營勝率 ${fmt(d.dpp_win_prob, 0)}%<br><span class="muted">${esc(comp)}</span>`; };
  const box = host.querySelector(".lg-grid"); box.style.position = "relative";
  const t = document.createElement("div"); t.className = "ctip"; t.hidden = true; box.appendChild(t);
  const show = (k, e) => { const r = box.getBoundingClientRect(); t.innerHTML = tipHtml(k); t.hidden = false; t.style.left = Math.max(0, Math.min(e.clientX - r.left + 12, r.width - 230)) + "px"; t.style.top = (e.clientY - r.top + 12) + "px"; };
  host.querySelectorAll("[data-k]").forEach(el => {
    el.addEventListener("mousemove", e => show(el.dataset.k, e));
    el.addEventListener("mouseleave", () => { t.hidden = true; });
    el.addEventListener("click", e => { const c = el.dataset.k.split("-")[0]; t.hidden = true; if (c !== cty) { legSel = c; legPick = null; renderLegisMap(); } else { legPick = el.dataset.k; legV = null; legVillages(); } });
  });
  if (legPick && legPick.startsWith(cty + "-")) legVillages();
}

function legVillages() {
  const host = document.getElementById("leg-vill"); if (!host || !legPick) return;
  const [cid, no] = legPick.split("-");
  if (!window.TW_VILL || !window.TW_VILL[cid]) { host.innerHTML = '<p class="hint">載入各里得票中…</p>'; return loadScript(`geo/villages/${cid}.js`, legVillages); }
  const C = window.TW_VILL[cid], items = [];
  Object.entries(C).forEach(([town, T]) => Object.entries(T.v24 || {}).forEach(([v, r]) => { if (String(r.leg) === no && T.v[v]) items.push({ town, v, r, d: T.v[v] }); }));
  if (!items.length) { host.innerHTML = '<p class="hint">這個選區沒有各里資料。</p>'; return; }
  const col = r => { const [a, b] = r.L; return mix(DARK ? "#1a1a19" : "#ffffff", PC[a[1]] || PC.IND, Math.min(1, .3 + (a[2] - (b ? b[2] : 0)) / 30)); };
  const wins = {}; items.forEach(x => { const a = x.r.L[0]; wins[a[0]] = wins[a[0]] || { n: 0, p: a[1] }; wins[a[0]].n++; });
  const pick = legV && items.find(x => x.town + x.v === legV);
  const name = byId[cid].name + (Object.keys(window.TW_LEGIS.paths).filter(k => k.startsWith(cid + "-")).length > 1 ? `第 ${no} 選區` : "選區");
  host.innerHTML = `<div class="legv"><h4 class="lg-title">${esc(name)}：2024 各${items.some(x => x.v.endsWith("村")) ? "村里" : "里"}得票（${items.length} 個村里）　${Object.entries(wins).sort((a, b) => b[1].n - a[1].n).map(([k, w]) => `${pillP(w.p)}${esc(k)} ${w.n}`).join("　")}</h4>
    <div class="vgrid"><svg class="twmap vmap legvmap" role="img" aria-label="${esc(name)}各里得票">${items.map((x, i) => `<path class="cty vv ${pick === x ? "picked" : ""}" data-i="${i}" d="${x.d}" fill="${col(x.r)}"><title>${esc(x.town + x.v)}：${esc(x.r.L[0][0])} ${fmt(x.r.L[0][2], 1)}%</title></path>`).join("")}</svg>
    <div>${pick ? `<h5>${esc(pick.town + pick.v)}</h5>${voteBars(pick.r.L.map(r => [r[0], r[1], r[2], r[3]]), { scale: 100 })}${chiefLine(C[pick.town], pick.v)}${pick.r.P && Object.keys(pick.r.P).length ? `<h5>2024 總統</h5>${voteBars(Object.entries(pick.r.P).map(([k, v]) => [{ DPP: "賴清德", KMT: "侯友宜", TPP: "柯文哲" }[k], k, v, 0]).sort((a, b) => b[2] - a[2]), { scale: 100 })}` : ""}`
      : `<p class="hint">點任一村里看各候選人在該村里的得票（以及 2024 總統）。顏色＝該村里領先的立委候選人政黨，越深代表領先越多。資料：中選會選舉資料庫 2024 投開票所結果依村里加總。</p>`}</div></div></div>`;
  const svg = host.querySelector(".legvmap"); const b = svg.getBBox(); const pd = Math.max(b.width, b.height) * .03;
  svg.setAttribute("viewBox", `${b.x - pd} ${b.y - pd} ${b.width + 2 * pd} ${b.height + 2 * pd}`);
  svg.querySelectorAll("[data-i]").forEach(el => el.addEventListener("click", () => { const x = items[+el.dataset.i]; legV = x.town + x.v; legVillages(); }));
}

// ---------- 各鄉鎮市區：各級選舉得票（含人名） ----------
function renderDistrictTable() {
  const host = $("#district-table"); if (!host || !selCounty) return;
  setTimeout(() => host.querySelectorAll(".dlink").forEach(a => a.onclick = () => { dSel = a.dataset.n; vPick = null; renderDistrict(); }), 0);
  const c = byId[selCounty], data = DS[selCounty] || {};
  const rows = Object.entries(data).sort((a, b) => b[1].pop - a[1].pop);
  const hasTown = rows.some(([, d]) => d.township2026);
  const multiLeg = new Set(rows.flatMap(([, d]) => d.legis || [])).size > 1;
  const pp = p => PC[p] ? `<span class="pill" style="background:${PC[p]}">${PILL1[p]}</span>` : `<span class="pill" style="background:${PC.IND}">${esc(String(p).slice(0, 1))}</span>`;
  const cand = (arr, n) => (arr || []).slice(0, n).map(([name, p, pct, el]) => `<div class="cn ${el ? "won" : ""}">${pp(p)}${esc(name)} <b>${fmt(pct, 1)}%</b></div>`).join("") || '<span class="muted">—</span>';
  const pres = v => v ? ["DPP", "KMT", "TPP"].map(k => `<div class="cn">${pp(k)}${{ DPP: "賴清德", KMT: "侯友宜", TPP: "柯文哲" }[k]} <b>${fmt(v[k], 1)}%</b></div>`).join("") : "—";
  // 縣市長各區領先統計
  const lead = {}; rows.forEach(([, d]) => { const w = d.mayor2026?.[0]; if (w) lead[w[0]] = (lead[w[0]] || 0) + 1; });
  host.innerHTML = `<h3>${esc(c.name)}：各區政治版圖（含候選人）</h3>
    <p class="hint">2026 縣市長在各區領先：${Object.entries(lead).sort((a, b) => b[1] - a[1]).map(([n, k]) => `${esc(n)} ${k} 區`).join("、")}。${hasTown ? "鄉鎮市長欄為各鄉鎮市（含直轄市原住民區）自己選出的首長。" : ""}依人口排序，可左右捲動。</p>
    <div class="table-scroll"><table class="dist-table"><thead><tr><th>鄉鎮市區</th><th>人口</th>${multiLeg ? "<th>立委選區</th>" : ""}<th>2026 縣市長</th>${hasTown ? "<th>2026 鄉鎮市長</th>" : ""}<th>2024 總統</th></tr></thead><tbody>
    ${rows.map(([n, d]) => `<tr><td><b><a href="#district" class="dlink" data-n="${esc(n)}">${esc(n)}</a></b></td><td>${d.pop.toLocaleString()}</td>${multiLeg ? `<td>${(d.legis || []).map(x => `第 ${x}`).join("、")}</td>` : ""}<td>${cand(d.mayor2026, 2)}</td>${hasTown ? `<td>${d.township2026 ? cand(d.township2026, 2) : '<span class="muted">（區長官派）</span>'}</td>` : ""}<td>${pres(d.pres2024)}</td></tr>`).join("")}
    </tbody></table></div>
    <p class="hint">點區名可在上方地圖看該區詳細卡。資料：中選會 2026 地方選舉開票（各區得票）、中選會 2024 總統開票、內政部戶政司人口。◎ 粗體為該選舉當選人。</p>`;
}

// ---------- 原住民選區：2024 平地／山地原住民立委（各縣市→各鄉鎮得票）＋ 2026 議員原住民選區 ----------
let indKind = "plain", indCty = null;
function renderIndigenous() {
  const host = $("#indig"); const ID = D.indigenous_2024; if (!host || !ID) return;
  const K = ID[indKind], byNo = Object.fromEntries(K.cands.map(c => [String(c.no), c]));
  const leadOf = votes => { const e = Object.entries(votes || {}).sort((a, b) => b[1] - a[1]); if (!e.length) return null; const tot = e.reduce((a, x) => a + x[1], 0);
    return { c: byNo[e[0][0]], v: e[0][1], tot, m: (e[0][1] - (e[1] ? e[1][1] : 0)) / (tot || 1) * 100 }; };
  const col = votes => { const l = leadOf(votes); if (!l || !l.tot) return DARK ? "#2a2a2e" : "#ecebe6"; return mix(DARK ? "#1a1a19" : "#ffffff", PC[l.c.party] || PC.IND, Math.min(1, .3 + l.m / 40)); };
  const G = window.TW_GEO, cty = indCty;
  const maxTot = Math.max(...Object.values(K.county).map(v => Object.values(v).reduce((a, b) => a + b, 0)));
  const label = indKind === "plain" ? "平地原住民" : "山地原住民";
  const cds = cty ? (D.council_districts?.county?.[cty] || []).filter(x => x.kind === indKind) : [];
  let right = `<h4 class="lg-title">2024 ${label}立委（全國 3 席，共 ${K.total_votes.toLocaleString()} 票）</h4>${voteBars(K.cands.slice(0, 8).map(c => [c.name, c.party, c.pct, c.elected ? 1 : 0]))}`;
  if (cty) {
    const T = K.town[cty] || {}, TW = window.TW_TOWNS?.[cty];
    const towns = Object.entries(T).map(([t, v]) => ({ t, v, l: leadOf(v) })).filter(x => x.l && x.l.tot).sort((a, b) => b.l.tot - a.l.tot);
    right = `<h4 class="lg-title">${esc(byId[cty].name)}：2024 ${label}立委各鄉鎮市區得票　<button class="theme-btn" id="ind-back">← 全國</button></h4>
      ${TW ? `<svg viewBox="${TW.viewBox.join(" ")}" class="twmap indtown" role="img" aria-label="${esc(byId[cty].name)}各鄉鎮${label}立委得票">${Object.keys(TW.paths).map(t => `<path class="cty" d="${TW.paths[t]}" fill="${col(T[t])}"><title>${esc(t)}${leadOf(T[t])?.tot ? `：${esc(leadOf(T[t]).c.name)} 領先（${label}選票 ${leadOf(T[t]).tot.toLocaleString()} 張）` : ""}</title></path>`).join("")}</svg>` : '<p class="hint">載入鄉鎮地圖中…</p>'}
      <div class="table-scroll"><table class="lg-table"><tr><th>鄉鎮市區</th><th>${label}選票</th><th>第一名</th><th>第二名</th></tr>
      ${towns.slice(0, 40).map(x => { const e = Object.entries(x.v).sort((a, b) => b[1] - a[1]); const c2 = e[1] ? byNo[e[1][0]] : null;
        return `<tr><td>${esc(x.t)}</td><td>${x.l.tot.toLocaleString()}</td><td>${pillP(x.l.c.party)}${esc(x.l.c.name)} ${fmt(x.l.v / x.l.tot * 100, 0)}%</td><td>${c2 ? `${pillP(c2.party)}${esc(c2.name)} ${fmt(e[1][1] / x.l.tot * 100, 0)}%` : "—"}</td></tr>`; }).join("")}</table></div>
      ${cds.length > 1 && TW ? `<h5>2026 議員${label}選區劃分（${cds.length} 區）</h5><svg viewBox="${TW.viewBox.join(" ")}" class="twmap indtown" role="img" aria-label="${label}議員選區">${Object.keys(TW.paths).map(t => { const x = cds.find(z => z.towns.includes(t)); return `<path class="cty" d="${TW.paths[t]}" fill="${x ? mix(DARK ? "#1a1a19" : "#ffffff", RDC[(cds.indexOf(x)) % RDC.length], .5) : (DARK ? "#2a2a2e" : "#ecebe6")}" style="stroke:${x ? mix(DARK ? "#1a1a19" : "#ffffff", RDC[(cds.indexOf(x)) % RDC.length], .5) : "var(--card)"}"><title>${esc(t)}${x ? `：第 ${x.no} 選區` : ""}</title></path>`; }).join("")}
        ${cds.map((x, i) => { const pts = x.towns.map(t => TW.label[t]).filter(Boolean); if (!pts.length) return ""; const cx = pts.reduce((a2, q) => a2 + q[0], 0) / pts.length, cy = pts.reduce((a2, q) => a2 + q[1], 0) / pts.length; return `<text x="${cx}" y="${cy}" class="lgl" style="font-size:16px;fill:var(--ink);paint-order:stroke;stroke:var(--card);stroke-width:3px">${x.no}</text>`; }).join("")}</svg>` : ""}
      ${cds.length ? cds.map((x, i) => `<h5>${cds.length > 1 ? `<i class="dot" style="background:${RDC[i % RDC.length]}"></i>` : ""}2026 議員：第 ${x.no} 選區・${label}（應選 ${x.seats} 席，${x.towns.length >= Object.keys(TW ? TW.paths : {}).length ? "全" + esc(byId[cty].name.slice(-1)) : x.towns.map(esc).join("、")}）</h5>${voteBars(x.cands.map(r => [r[0], r[1], r[2], r[4]]))}`).join("") : `<p class="hint">${esc(byId[cty].name)} 2026 沒有${label}議員選區。</p>`}`;
  }
  host.innerHTML = `<h3>原住民選區：平地原住民、山地原住民</h3>
    <div class="d-tabs"><button data-k="plain" class="${indKind === "plain" ? "on" : ""}">平地原住民</button><button data-k="mountain" class="${indKind === "mountain" ? "on" : ""}">山地原住民</button></div>
    <div class="lg-grid">
      <div><svg viewBox="${G.viewBox.join(" ")}" class="twmap lgmap" role="img" aria-label="${label}立委各縣市得票">
        ${C.map(c => `<path class="cty ind-c ${c.id === cty ? "sel" : ""}" data-c="${c.id}" d="${G.paths[c.id]}" fill="${col(K.county[c.id])}"/>`).join("")}
      </svg><p class="hint">顏色＝各縣市 ${label}立委得票第一名的政黨，越深代表領先越多。原住民選區不分地理範圍，由全國原住民選民投票；地圖呈現的是選票來自哪裡、誰在哪裡領先。點縣市看各鄉鎮市區與 2026 議員${label}選區。</p></div>
      <div>${right}</div>
    </div>
    <p class="hint">資料：中選會選舉資料庫 2024 第 11 屆立委（投開票所加總到鄉鎮市區）；2026 議員：中選會 2026 開票網站。2026 議員與代表的原住民選區，中選會只公布選區總票數，沒有各鄉鎮細分。</p>`;
  host.querySelectorAll(".d-tabs button").forEach(b => b.onclick = () => { indKind = b.dataset.k; renderIndigenous(); });
  host.querySelectorAll(".ind-c").forEach(el => {
    const l = leadOf(K.county[el.dataset.c]);
    el.innerHTML = `<title>${esc(byId[el.dataset.c].name)}${l ? `：${esc(l.c.name)} 領先，${label}選票 ${l.tot.toLocaleString()} 張` : ""}</title>`;
    el.addEventListener("click", () => { indCty = el.dataset.c; if (!window.TW_TOWNS) loadTowns(renderIndigenous); renderIndigenous(); });
  });
  const bk = host.querySelector("#ind-back"); if (bk) bk.onclick = () => { indCty = null; renderIndigenous(); };
}

// ---------- 2024 政黨票（不分區）地圖 ----------
let plParty = "lead", plCty = null;
const PLC = () => ({ ...PC, NPP: DARK ? "#c98500" : "#d9a300", TSP: DARK ? "#d95926" : "#c0532a", OBS: "#b46aa8", GPT: "#4f9a6b", OTH: PC.IND });
function renderPartyList() {
  const host = $("#partylist"), P = D.partylist_2024; if (!host || !P) return;
  const col = PLC(), nm = k => P.names[k] || k;
  const fill = sh => { if (!sh) return DARK ? "#2a2a2e" : "#ecebe6";
    if (plParty === "lead") { const e = Object.entries(sh).sort((a, b) => b[1] - a[1]); return mix(DARK ? "#1a1a19" : "#ffffff", col[e[0][0]] || PC.IND, Math.min(1, .3 + (e[0][1] - (e[1] ? e[1][1] : 0)) / 25)); }
    const v = sh[plParty] || 0, hi = { DPP: 60, KMT: 55, TPP: 32, NPP: 6 }[plParty] || 10; return mix(DARK ? "#1a1a19" : "#ffffff", col[plParty], Math.min(1, v / hi)); };
  const tip = sh => sh ? Object.entries(sh).slice(0, 4).map(([k, v]) => `${nm(k)} ${fmt(v, 1)}%`).join("、") : "—";
  const G = window.TW_GEO, cty = plCty;
  const parties = ["DPP", "KMT", "TPP", "NPP"];
  const bars = sh => voteBars(Object.entries(sh).slice(0, 6).map(([k, v]) => [nm(k), PC[k] ? k : "IND", v, 0]), { scale: 50 });
  let right = `<h4 class="lg-title">全國政黨票（${P.total_votes.toLocaleString()} 票）</h4>${bars(P.national)}<p class="hint">5% 門檻：民進黨、國民黨、民眾黨達門檻分配不分區 34 席；時代力量 2.57% 未達。</p>`;
  if (cty) {
    const T = P.town[cty] || {}, TW = window.TW_TOWNS?.[cty];
    const rows = Object.entries(T).sort((a, b) => (b[1].DPP || 0) - (a[1].DPP || 0));
    right = `<h4 class="lg-title">${esc(byId[cty].name)}：各鄉鎮市區政黨票　<button class="theme-btn" id="pl-back">← 全國</button></h4>${bars(P.county[cty])}
      ${TW ? `<svg viewBox="${TW.viewBox.join(" ")}" class="twmap indtown" role="img" aria-label="${esc(byId[cty].name)}各鄉鎮政黨票">${Object.keys(TW.paths).map(t => `<path class="cty" d="${TW.paths[t]}" fill="${fill(T[t])}"><title>${esc(t)}：${esc(tip(T[t]))}</title></path>`).join("")}</svg>` : '<p class="hint">載入鄉鎮地圖中…</p>'}
      <div class="table-scroll"><table class="lg-table"><tr><th>鄉鎮市區</th>${parties.map(k => `<th>${nm(k)}</th>`).join("")}</tr>
      ${rows.map(([t, sh]) => `<tr><td>${esc(t)}</td>${parties.map(k => `<td>${fmt(sh[k] || 0, 1)}%</td>`).join("")}</tr>`).join("")}</table></div>`;
  }
  host.innerHTML = `<h3>政黨票地圖：2024 立委不分區</h3>
    <div class="d-tabs">${[["lead", "第一大黨"], ...parties.map(k => [k, nm(k)])].map(([k, l]) => `<button data-p="${k}" class="${k === plParty ? "on" : ""}">${l}</button>`).join("")}</div>
    <div class="lg-grid">
      <div><svg viewBox="${G.viewBox.join(" ")}" class="twmap lgmap" role="img" aria-label="各縣市政黨票">
        ${C.map(c => `<path class="cty pl-c ${c.id === cty ? "sel" : ""}" data-c="${c.id}" d="${G.paths[c.id]}" fill="${fill(P.county[c.id])}"><title>${esc(c.name)}：${esc(tip(P.county[c.id]))}</title></path>`).join("")}
      </svg><p class="hint">${plParty === "lead" ? "顏色＝各縣市政黨票第一名，越深代表領先越多。" : `顏色越深＝${nm(plParty)}得票率越高。`}點縣市看各鄉鎮；點鄉鎮市區地圖（04 地方版圖）的詳細卡可看各里政黨票。</p></div>
      <div>${right}</div>
    </div>
    <p class="hint">資料：中選會選舉資料庫 2024 第 11 屆立委不分區政黨票（投開票所加總）。</p>`;
  host.querySelectorAll("[data-p]").forEach(b => b.onclick = () => { plParty = b.dataset.p; renderPartyList(); });
  host.querySelectorAll(".pl-c").forEach(el => el.addEventListener("click", () => { plCty = el.dataset.c; if (!window.TW_TOWNS) loadTowns(renderPartyList); renderPartyList(); }));
  const bk = host.querySelector("#pl-back"); if (bk) bk.onclick = () => { plCty = null; renderPartyList(); };
}

// ---------- 總覽：勝負三關鍵 ----------
function renderKeys3() {
  const host = $("#keys3"); if (!host) return;
  const wavg = arr => { const w = arr.reduce((a, m) => a + m.likelihood, 0) || 1; return arr.reduce((a, m) => a + m.dpp_win_prob * m.likelihood, 0) / w; };
  const U = F.matchups.filter(m => m.type === "藍白合"), T3 = F.matchups.filter(m => m.type === "三腳督");
  const co = D.candidates?.coalition || {}, up = Math.round((co.unified_prob ?? 0.65) * 100);
  const sd = D.scenarios.national_sd, core = F.signals.core_dpp_two_party, wA = F.signals.weights.appr, slope = D.scenarios.approval_slope;
  const dlt = d => (Phi((core + slope * d * wA - 50) / sd) - Phi((core - 50) / sd)) * 100;
  const apv = F.signals.approval_avg ?? P.approval[0].value, apd = F.signals.approval_detail || [];
  const opp = U.slice().sort((a, b) => a.dpp_win_prob - b.dpp_win_prob);
  const bar = (v, c) => `<div class="k3bar"><i style="width:${v}%;background:${c}"></i></div>`;
  host.innerHTML = `<div class="k3">
    <div class="k3c"><div class="k3t">① 藍白合不合</div><div class="k3v">${up}%<span>整合機率估計</span></div>
      <div class="k3r"><span>合：賴勝率</span><b>${fmt(wavg(U), 0)}%</b></div>${bar(wavg(U), PC.DPP)}
      <div class="k3r"><span>破局三腳督：賴勝率</span><b>${fmt(wavg(T3), 0)}%</b></div>${bar(wavg(T3), PC.DPP)}
      <p class="hint">最大變數：整合與否讓勝率相差約 ${fmt(wavg(T3) - wavg(U), 0)} 個百分點。目前狀態：${esc(co.status || "—")}。</p></div>
    <div class="k3c"><div class="k3t">② 在野推誰（藍白合下）</div>
      ${opp.map(m => `<div class="k3r"><span>${esc(m.label.replace(/賴清德 vs /, "").replace("（藍白合）", ""))}</span><b>賴 ${fmt(m.dpp_win_prob, 0)}%</b></div>${bar(m.dpp_win_prob, PC.DPP)}`).join("")}
      <p class="hint">在野人選越強，賴的勝率越低；目前模型中 ${esc(opp[0]?.opp || "—")} 是賴最難對付的對手。</p></div>
    <div class="k3c"><div class="k3t">③ 執政評價</div><div class="k3v">${fmt(apv, 1)}%<span>近 90 天 ${apd.length} 家民調加權平均滿意度</span></div>
      <div class="k3r"><span>滿意度 +5 點</span><b class="up">勝率 +${fmt(dlt(5), 0)}</b></div>
      <div class="k3r"><span>滿意度 −5 點</span><b class="dn">勝率 ${fmt(dlt(-5), 0)}</b></div>
      <p class="hint">滿意度是模型五個訊號中變動最快的一個；模型取各家最新一筆、依新舊與機構評分加權（${apd.map(a => `${esc(a.pollster.replace(/ 國政民調|（.*?）/g, ""))} ${fmt(a.value, 1)}%`).join("、")}），不同機構題型差距可達 10 點。</p></div>
  </div>`;
}

// ---------- 我的選區：選村里 → 一頁看完各層級得票與 2028 預測 ----------
let MY = (() => { try { return JSON.parse(localStorage.getItem("myarea") || "null"); } catch (e) { return null; } })();
{ const m = decodeURIComponent(location.hash).match(/^#my=([A-Z]{3})(?:\/([^/]*)\/([^/]*))?$/); if (m) { MY = { c: m[1], t: m[2] || "", v: m[3] || "" }; setTimeout(() => document.getElementById("myarea")?.scrollIntoView(), 400); } }
const bar2 = rows => `<div class="my-rows">${rows.filter(r => r[2] > 0.5).slice(0, 4).map(r => `<div class="my-row"><span class="my-nm">${pillP(PC[r[1]] ? r[1] : "IND")}${esc(r[0])}</span><span class="sbar"><i style="width:${Math.min(100, r[2])}%;background:${PC[r[1]] || PC.IND}"></i></span><b>${fmt(r[2], 1)}%</b></div>`).join("")}</div>`;
function renderMyArea() {
  const host = $("#myarea"); if (!host) return;
  const cid = MY?.c && byId[MY.c] ? MY.c : "";
  const V = cid && window.TW_VILL?.[cid];
  if (cid && !V) { host.innerHTML = '<h3>我的選區</h3><p class="hint">載入村里資料中…</p>'; return loadScript(`geo/villages/${cid}.js`, renderMyArea); }
  const towns = V ? Object.keys(V).sort((a, b) => a.localeCompare(b, "zh-Hant")) : [];
  const town = V && V[MY.t] ? MY.t : "";
  const vills = town ? Object.keys(V[town].v).filter(v => V[town].r?.[v]?.length || V[town].vv?.[v]).concat(V[town].extra || []).sort((a, b) => a.localeCompare(b, "zh-Hant")) : [];
  const vil = town && vills.includes(MY.v) ? MY.v : "";
  const opt = (arr, cur, ph, lab = x => x) => `<option value="">${ph}</option>` + arr.map(x => `<option value="${esc(x)}"${x === cur ? " selected" : ""}>${esc(lab(x))}</option>`).join("");
  let body = '<p class="hint">選擇你戶籍所在的縣市、鄉鎮市區與村里，就能看到你那一里歷次選舉怎麼投、你屬於哪個立委選區，以及 2028 模型怎麼看你的選區。選擇會記在這台裝置上，不會上傳。</p>';
  if (vil) {
    const T = V[town], vv = T.vv?.[vil] || {}, v24 = T.v24?.[vil] || {}, pl = T.pl?.[vil], chief = (T.r?.[vil] || []).find(x => x[3]);
    const c = byId[cid], m = c.mayor2026, tl = (DS[cid] || {})[town]?.legis || [], legNo = v24.leg || (tl.length === 1 ? tl[0] : null), key = legNo ? `${cid}-${legNo}` : null;
    const LD = key && (F.legislative?.districts || []).find(d => d.key === key), LM = key && D.legis_2026mayor?.districts?.[key];
    const by = key && (D.policies?.byelection2027?.seats || []).find(s => s.county.replace("臺", "台") === c.name && s.no === legNo);
    const unit = vil.endsWith("村") ? "村" : "里", lgName = key ? `${c.name}${LGN[cid] > 1 ? `第 ${legNo} 選區` : "（全縣單一選區）"}` : "—";
    const cards = [];
    if (vv.mayor) cards.push(`<div class="my-card"><h4>2026 ${c.name.slice(-1) === "市" ? "市長" : "縣長"}（本${unit}）</h4>${bar2(vv.mayor)}<p class="rng">全${c.name.slice(-1)}：${esc(m.winner)} ${fmt(m.share, 1)}% 對 ${esc(m.opp)} ${fmt(m.opp_share, 1)}%</p></div>`);
    if (vv.council) cards.push(`<div class="my-card"><h4>2026 議員（第 ${vv.council_no ?? "—"} 選區，本${unit}前四名）</h4>${bar2(vv.council)}</div>`);
    if (vv.town) cards.push(`<div class="my-card"><h4>2026 ${town.slice(-1)}長（本${unit}）</h4>${bar2(vv.town)}</div>`);
    if (vv.rep) cards.push(`<div class="my-card"><h4>2026 ${town.slice(-1)}民代表（第 ${vv.rep_no ?? "—"} 選區，本${unit}）</h4>${bar2(vv.rep)}</div>`);
    if (v24.P) cards.push(`<div class="my-card"><h4>2024 總統（本${unit}）</h4>${bar2([["賴清德", "DPP", v24.P.DPP], ["侯友宜", "KMT", v24.P.KMT], ["柯文哲", "TPP", v24.P.TPP]].sort((a, b) => b[2] - a[2]))}</div>`);
    if (v24.L) cards.push(`<div class="my-card"><h4>2024 立委（本${unit}）</h4>${bar2(v24.L)}</div>`);
    if (pl) cards.push(`<div class="my-card"><h4>2024 政黨票（本${unit}）</h4>${bar2(Object.entries(pl).map(([k, x]) => [PN[k] || k, k, x]).sort((a, b) => b[2] - a[2]))}</div>`);
    const lg = LD ? `<div class="my-card my-leg"><h4>你的立委選區：${esc(lgName)}</h4>
      <table class="bytab"><tr><td>2024 當選</td><td>${pillP(PC[LD.party2024] ? LD.party2024 : "IND")}${esc(LD.winner2024)}</td></tr>
      <tr><td>2024 綠營二黨得票</td><td>${fmt(LD.d2p, 1)}%</td></tr>
      ${LM ? `<tr><td>2026 縣市長 綠／藍（本選區加總）</td><td>${fmt(LM.DPP, 1)}／${fmt(LM.KMT, 1)}${LM.coverage < 99.9 ? `<span class="rng">（涵蓋 ${fmt(LM.coverage, 0)}% 村里）</span>` : ""}</td></tr>` : ""}
      <tr><td>2028 模型：綠營勝率</td><td><b style="color:${LD.dpp_win_prob >= 50 ? "var(--dpp)" : "var(--kmt)"}">${LD.dpp_win_prob >= 99.5 ? "&gt;99" : LD.dpp_win_prob <= 0.5 ? "&lt;1" : fmt(LD.dpp_win_prob, 0)}%</b>（預估綠營二黨 ${fmt(LD.proj2028, 1)}%）</td></tr></table>
      ${by ? `<p class="my-alert">⚑ 這一席 2027 要補選（原任 ${esc(by.outgoing)}，${esc(by.reason || "")}）。詳見「立委」章節的補選專區。</p>` : ""}</div>` : "";
    const share = `${location.origin}${location.pathname}#my=${cid}/${encodeURIComponent(town)}/${encodeURIComponent(vil)}`;
    body = `<div class="my-head"><div><b class="my-title">${esc(c.name)} ${esc(town)} ${esc(vil)}</b>${chief ? `<span class="rng">　${unit}長：${pillP(PC[chief[1]] ? chief[1] : "IND")}${esc(chief[0])}</span>` : ""}</div>
      <button class="theme-btn" id="my-share" type="button" data-url="${esc(share)}">🔗 複製這一${unit}的連結</button></div>
      ${lg}<div class="my-grid">${cards.join("")}</div>
      <p class="hint">資料：中選會各投開票所結果加總至村里（2026 已逐區核對官方總數）。2024 為第 11 屆選區；若 2028 前選區重劃，立委選區可能改變。</p>`;
  }
  host.innerHTML = `<h3>我的選區：查你住的村里</h3>
    <div class="my-sel"><select id="my-c" aria-label="縣市">${opt(C.map(c => c.id), cid, "選縣市", x => byId[x].name)}</select>
    <select id="my-t" aria-label="鄉鎮市區"${V ? "" : " disabled"}>${opt(towns, town, "選鄉鎮市區")}</select>
    <select id="my-v" aria-label="村里"${town ? "" : " disabled"}>${opt(vills, vil, "選村里")}</select></div>${body}`;
  const save = () => { localStorage.setItem("myarea", JSON.stringify(MY)); renderMyArea(); };
  $("#my-c").onchange = e => { MY = { c: e.target.value, t: "", v: "" }; save(); };
  $("#my-t").onchange = e => { MY = { ...MY, t: e.target.value, v: "" }; save(); };
  $("#my-v").onchange = e => { MY = { ...MY, v: e.target.value }; save(); };
  const sb = $("#my-share"); if (sb) sb.onclick = () => { const u = sb.dataset.url; (navigator.clipboard ? navigator.clipboard.writeText(u) : Promise.reject()).then(() => { sb.textContent = "✓ 已複製"; }, () => prompt("複製這個連結：", u)); };
}

// ---------- 情境模擬器：立委席次（瀏覽器端簡化模擬） ----------
function seatSim(core, three) {
  const LG = F.legislative; if (!LG) return null;
  const A = LG.assumptions, base = A.base_nat_2p_2024, ds = LG.districts, cs = [...new Set(ds.map(d => d.county))];
  let seed = 2028; const rnd = () => (seed = (seed * 1103515245 + 12345) % 2147483648) / 2147483648;
  const gauss = () => { let u = 0, v = 0; while (!u) u = rnd(); v = rnd(); return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * v); };
  const N = 3000, MAJ = LG.majority, rec = []; let maj = 0, omaj = 0;
  for (let i = 0; i < N; i++) {
    const sw = core + gauss() * F.assumptions.national_sd - base, cn = {}; cs.forEach(c => cn[c] = gauss() * A.county_sd);
    let dS = 0; ds.forEach(d => { if (d.d2p + A.district_beta * sw + cn[d.county] + gauss() * A.district_sd + (three ? A.threeway_district_bonus : 0) > 50) dS++; });
    const tpp = Math.max(0, A.tpp_list_mean + (three ? 3 : 0) + gauss() * A.tpp_list_sd), oth = Math.max(2, 6.5 + gauss()), dl = 36.16 + 0.9 * sw + gauss() * 1.5, kl = 100 - tpp - oth - dl;
    const el = Object.entries({ DPP: dl, KMT: kl, TPP: tpp }).filter(([, v]) => v >= 5), tot = el.reduce((a, [, v]) => a + v, 0);
    const q = el.map(([k, v]) => [k, v / tot * 34]), al = Object.fromEntries(q.map(([k, v]) => [k, Math.floor(v)]));
    q.sort((a, b) => (b[1] % 1) - (a[1] % 1)).slice(0, 34 - Object.values(al).reduce((a, b) => a + b, 0)).forEach(([k]) => al[k]++);
    const ind = 2 + (sw > 3 && rnd() < .3 ? 1 : 0) - (sw < -3 && rnd() < .3 ? 1 : 0);
    const dpp = dS + (al.DPP || 0) + ind, opp = 113 - dpp; rec.push(dpp); if (dpp >= MAJ) maj++; if (opp >= MAJ) omaj++;
  }
  rec.sort((a, b) => a - b);
  return { med: rec[N >> 1], p10: rec[Math.floor(N * .1)], p90: rec[Math.floor(N * .9)], maj: maj / N * 100, omaj: omaj / N * 100 };
}

// ---------- 模型回測 ----------
function renderBacktest() {
  const host = $("#backtest"), B = D.backtest; if (!host || !B) return;
  host.innerHTML = `<h3>模型回測：用同一套方法預測已知結果，誤差多大？</h3>
    <div class="kpis kpis4">${B.tests.map(t => `<div class="kpi"><div class="v">${esc(t.headline)}</div><div class="l">${esc(t.title)}</div></div>`).join("")}</div>
    ${B.tests.map(t => `<details class="vnote"><summary>${esc(t.title)}：方法與逐項結果</summary><p>${esc(t.method)}</p>
      <div class="table-scroll"><table class="bytab"><tr>${t.cols.map(c => `<th>${esc(c)}</th>`).join("")}</tr>${t.rows.map(r => `<tr${r.miss ? ' class="miss"' : ""}>${r.cells.map(x => `<td>${esc(x)}</td>`).join("")}</tr>`).join("")}</table></div></details>`).join("")}
    <div class="aibox"><b>怎麼解讀</b><p>${esc(B.reading)}</p></div>
    <p class="hint">${esc(B.caveat)}</p>`;
}

// ---------- 開放資料下載 ----------
function renderOpenData() {
  const host = $("#opendata"), O = D.opendata; if (!host || !O) return;
  host.innerHTML = `<h3>開放資料下載（CSV）</h3><p class="hint">網站上的數字都可以下載，Excel 可直接開啟（UTF-8）。引用時請註明「台灣選舉觀測站」與原始資料來源（中選會等）。授權：${esc(O.license)}。</p>
    <ul class="src-list">${O.files.filter(f => !f.county).map(f => `<li><a href="${esc(f.path)}" download>${esc(f.title)}</a> <span class="rng">${esc(f.rows)} 列・${esc(f.desc)}</span></li>`).join("")}</ul>
    <details class="vnote"><summary>2026 各村里得票（依縣市，${O.files.filter(f => f.county).length} 個檔案）</summary><p>${O.files.filter(f => f.county).map(f => `<a href="${esc(f.path)}" download>${esc(f.title)}</a>`).join("　")}</p></details>
    <p class="hint">資料於 ${esc(O.updated)} 隨網站每日更新。</p>`;
}

// ---------- 下一個重要日程（倒數） ----------
function renderNextDate() {
  const host = $("#nextdate"), M = D.candidates?.milestones; if (!host || !M) return;
  const today = new Date(); today.setHours(0, 0, 0, 0);
  const up = M.filter(m => m.status !== "done").map(m => { const p = m.date.split("-").map(Number); const d = new Date(p[0], (p[1] || 1) - 1, p[2] || 1); return { ...m, d, exact: p.length === 3 }; }).filter(m => m.exact ? m.d >= today : new Date(m.d.getFullYear(), m.d.getMonth() + 1, 1) > today).slice(0, 3);
  if (!up.length) return;
  const days = m => Math.round((m.d - today) / 864e5);
  host.innerHTML = `<h3>接下來的重要日程</h3><ol class="next-list">${up.map(m => `<li><span class="next-days">${m.exact ? (days(m) === 0 ? "今天" : `${days(m)} 天後`) : esc(m.date.replace("-", " 年 ") + " 月")}</span><span>${m.exact ? `<b>${esc(m.date)}</b>　` : ""}${esc(m.label)}</span></li>`).join("")}</ol>
    <p class="hint">完整時程見「總統」章節的「2028 選舉時程」。</p>`;
}

// ---------- 讀者贊助 ----------
function renderSupport() {
  const host = $("#support"), S = D.support; if (!host || !S) return;
  const L = (S.links || []).filter(l => /^https:\/\//.test(l.url || ""));
  host.innerHTML = `<h3>支持這個網站</h3>
    <p>台灣選舉觀測站由獨立團隊經營，<b>免費、無廣告、不需要帳號</b>，每天更新並附上所有資料出處。如果這些資料對你有幫助，歡迎小額贊助，讓網站能持續運作。</p>
    ${L.length ? `<div class="sup-btns">${L.map(l => `<a class="sup-btn" href="${esc(l.url)}" target="_blank" rel="noopener">${esc(l.name)}</a>${l.note ? `<span class="rng">${esc(l.note)}</span>` : ""}`).join("")}</div>`
      : '<p class="sup-soon">贊助管道準備中，開放後會在這裡公布。現在最好的支持方式：<b>把網站分享給關心選舉的朋友</b>，或用「我的選區」查好後分享連結。</p>'}
    <div class="sup-cols"><div><h5>贊助用在哪裡</h5><ul class="pol-notes">${(S.costs || []).map(x => `<li>${esc(x)}</li>`).join("")}</ul></div>
    <div><h5>維持中立的原則</h5><ul class="pol-notes">${(S.policy || []).map(x => `<li>${esc(x)}</li>`).join("")}</ul></div></div>`;
}


renderMatchups(); renderTabs(); renderMap(); whatif();
selCounty = "TXG"; renderMap(); renderDetail(); renderRegions(); renderStructure(); renderVoters(); renderCharts(); renderBubble(); renderLevels(); renderCandidates(); renderLegis(); renderAcademic(); renderLegisMap(); renderKeys3(); renderMyArea(); renderBacktest(); renderOpenData(); renderNextDate(); renderSupport(); renderTrend(); renderApprChart(); renderPollDue();
// 大型細節資料（各區得票、議員選區、原住民、政黨票）背景載入後再畫
loadScript("data-detail.js", () => { Object.assign(D, window.DATA_DETAIL || {}); DS = D.districts?.county || {}; renderDistrict(); renderDistrictTable(); renderCouncilMap(); renderIndigenous(); renderPartyList(); renderPolicy(); renderByelection(); renderMyArea(); });
})();
