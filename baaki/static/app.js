"use strict";
const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const inr = n => "₹" + Number(n).toLocaleString("en-IN", { maximumFractionDigits: 2 });
const live = document.body.dataset.live === "1";
let TEXT = {}, lang = "en";
try { lang = localStorage.lang || (["hi", "mr"].find(l => navigator.language.startsWith(l)) ?? "en"); } catch { }
const t = (k, v = {}) => Object.entries(v).reduce((s, [a, b]) => s.replaceAll(`{${a}}`, b), TEXT[lang]?.[k] ?? k);
const month = p => p ? new Date(p + "-01T00:00").toLocaleDateString({ en: "en-IN", hi: "hi-IN-u-nu-latn", mr: "mr-IN-u-nu-latn" }[lang], { month: "long", year: "numeric" }) : "";

// One check, held in this tab only.
const blank = () => ({ image: null, values: {}, doubt: {}, sums: null, typed: false, answers: {}, options: null, result: null });
let S = blank();
const SAMPLES = [["demo", "sample_short"], ["24", "sample_24"], ["26", "sample_26"]];

const problem = e => { const k = "x_" + e?.code, s = t(k); return Error(s === k ? e?.message || t("err_net") : s); };
async function api(path, body) {
  let r;
  try {
    r = await fetch(path, body instanceof FormData ? { method: "POST", body } : body ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) } : {});
  } catch { throw Error(t("err_net")); }
  if ((r.headers.get("content-type") || "").includes("text/html")) return r.text();
  const j = await r.json().catch(() => ({}));
  if (!r.ok) throw problem(j.error);
  return j;
}

/* ---------- screens ---------- */
const NEEDS = { confirm: () => S.typed || Object.keys(S.values).length, questions: () => S.values.period, result: () => S.result, law: () => S.result?.rate, letter: () => S.result?.verdict === "SHORT", wait: () => S.busy, error: () => S.error };
const DRAW = { photo: drawPhoto, confirm: drawConfirm, questions: drawQuestions, result: drawResult, law: drawLaw, letter: drawLetter, break: drawBreak, error: () => { $("#err").textContent = S.error; } };
function show() {
  let name = location.hash.slice(1) || "start";
  if (!$(`[data-screen="${name}"]`)) name = "start";
  if (NEEDS[name] && !NEEDS[name]()) return location.replace("#photo");
  $$("[data-screen]").forEach(s => s.hidden = s.dataset.screen !== name);
  const part = { photo: "photo", confirm: "photo", questions: "photo", result: "photo", law: "photo", letter: "photo", wait: "photo", error: "photo" }[name] || name;
  $$(".top nav a").forEach(a => a.hash === "#" + part ? a.setAttribute("aria-current", "page") : a.removeAttribute("aria-current"));
  DRAW[name]?.();
  if (show.last && show.last !== name) { scrollTo(0, 0); $("#main").focus({ preventScroll: true }); }
  show.last = name;
}
const go = n => location.hash === "#" + n ? show() : location.hash = n;
function translate() {
  document.documentElement.lang = lang;
  $$("[data-t]").forEach(e => e.textContent = t(e.dataset.t));
  $$("[data-ta]").forEach(e => e.setAttribute("aria-label", t(e.dataset.ta)));
  $$("[data-lang]").forEach(b => b.setAttribute("aria-pressed", b.dataset.lang === lang));
  // Before any order has been read, nothing can be checked at all, so say that instead.
  const orders = document.body.dataset.orders === "1";
  $$("[data-offline]").forEach(e => { e.hidden = live && orders; if (!orders) e.textContent = t("x_NO_ORDERS"); });
  show();
}

/* ---------- photo ---------- */
function drawPhoto() {
  $("#samples").innerHTML = SAMPLES.map(([id, k]) => `<button type="button" data-sample="${id}"><img src="/samples/${id}.jpg" alt="" loading="lazy"><span>${esc(t(k))}</span></button>`).join("");
}
function fail(e) { S.error = e.message; S.busy = false; go("error"); }
async function send(file) {
  const image = file.type.startsWith("image/") ? URL.createObjectURL(file) : null;
  S = { ...blank(), image, busy: true };
  const stage = (k, more = "") => { $("#stage").textContent = t(k); $("#stage-more").textContent = more; };
  $("#wait-slip").hidden = !image; $("#wait-slip img").src = image || "";
  stage("reading"); go("wait");
  try {
    const f = new FormData(); f.append("file", file);
    const { job_id } = await api("/api/payslip", f), t0 = Date.now();
    for (; ;) {
      const j = await api("/api/jobs/" + job_id);
      if (j.state === "error") throw problem(j.error);
      if (j.state === "done") { stage("checking"); take(j); break; }
      if (Date.now() - t0 > 25000) stage("reading", t("waking"));
      await new Promise(r => setTimeout(r, Date.now() - t0 < 2000 ? 200 : 900));
    }
    S.busy = false; location.replace("#confirm");
  } catch (e) { fail(e); }
}
async function sample(id) {
  try {
    const r = await fetch(`/samples/${id}.jpg`);
    await send(new File([await r.blob()], id + ".jpg", { type: "image/jpeg" }));
  } catch { fail(Error(t("err_net"))); }
}
const MON = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"];
function toMonth(s) {
  const a = String(s || "").toLowerCase(), m = a.match(/([a-z]{3})[a-z]*\W+(20\d\d)/), n = a.match(/\b(0?[1-9]|1[0-2])[/.-](20\d\d)\b/);
  if (m && MON.includes(m[1])) return `${m[2]}-${String(MON.indexOf(m[1]) + 1).padStart(2, "0")}`;
  return n ? `${n[2]}-${n[1].padStart(2, "0")}` : "";
}
const num = s => s == null ? "" : String(s).replace(/[,₹\s]|rs\.?|\/-$/gi, "").replace(/\.00?$/, "");
function take(j) {
  const v = Object.fromEntries(j.fields.map(f => [f.name, f])), out = {}, doubt = {};
  out.period = toMonth(v.wage_period?.value); if (!out.period) doubt.period = "";
  for (const k of ["paid_days", "basic", "da", "retaining_allowance", "overtime_hours", "overtime_pay", "total_deductions"]) {
    const f = v[k] || {}; out[k] = num(f.value);
    const optional = !["paid_days", "basic"].includes(k) && !f.value;
    if (!f.confident && !(optional && j.sums?.earnings)) { doubt[k] = out[k]; out[k] = ""; }
  }
  const o = (v.other_earnings?.value || []).map(x => Number(num(x.amount)));
  out.other_earnings = o.some(Number.isNaN) ? "" : String(o.reduce((a, b) => a + b, 0) || "");
  if (!j.sums?.earnings) doubt.other_earnings = out.other_earnings;
  Object.assign(S, { values: out, doubt, sums: j.sums, designation: v.designation?.value });
}

/* ---------- confirm ---------- */
const FIELDS = [["period"], ["paid_days", .5, 31], ["basic", 1, 1e6], ["da", 0, 1e6], ["retaining_allowance", 0, 1e6], ["other_earnings", 0, 1e6], ["overtime_hours", 0, 300], ["overtime_pay", 0, 1e6], ["total_deductions", 0, 1e6]];
// A retaining allowance is rare, so it is only listed when the slip has one.
const fields = () => FIELDS.filter(([k]) => k !== "retaining_allowance" || S.values[k] || k in S.doubt);
function drawConfirm() {
  $("#confirm-h").textContent = t(S.typed ? "typed_h" : "confirm_h");
  $("#confirm-p").hidden = S.typed;
  $("#shown").hidden = !S.image; if (S.image) { $("#shown img").src = S.image; $("#shown img").alt = ""; }
  const ok = S.sums?.earnings && S.sums?.net;
  $("#sums").textContent = S.sums ? t(ok ? "sums_ok" : "sums_bad") : ""; $("#sums").className = ok ? "soft" : "flag"; $("#sums").hidden = !S.sums;
  $("#inputs").innerHTML = fields().map(([k, a, b]) => {
    const d = k in S.doubt;
    return `<div class="field${d ? " doubt" : ""}"><label for="f-${k}">${esc(t("f_" + k))}</label><input id="f-${k}" name="${k}" ${k === "period" ? 'type="month" min="2017-01" max="2035-12"' : `inputmode="decimal" autocomplete="off"`} value="${esc(S.values[k])}"${d ? ` aria-describedby="n-${k}"` : ""}>${d ? `<p class="note" id="n-${k}">${esc(S.doubt[k] ? t("doubt_guess", { x: S.doubt[k] }) : t("doubt"))}</p>` : ""}</div>`;
  }).join("");
  $("#field-err").textContent = "";
}
$("#inputs").addEventListener("input", e => { S.values[e.target.name] = e.target.value; e.target.closest(".field").classList.remove("bad"); });
$("#fields").addEventListener("submit", e => {
  e.preventDefault();
  for (const [k, a, b] of fields()) {
    const i = $("#f-" + k), v = S.values[k] = k === "period" ? (toMonth(i.value) || (/^20\d\d-(0[1-9]|1[0-2])$/.test(i.value) ? i.value : "")) : num(i.value);
    // Blank days or basic are allowed when nothing was read there: the answer is then "cannot tell", with the reason.
    const bad = k === "period" ? !v : v !== "" && !(/^\d+(\.\d+)?$/.test(v) && +v >= a && +v <= b);
    // An unread amount must be answered: a blank would count as nothing paid and overstate the gap.
    const unread = v === "" && k in S.doubt && k !== "period" && (S.doubt[k] || !["paid_days", "basic"].includes(k));
    if (bad || unread) { i.closest(".field").classList.add("bad"); $("#field-err").textContent = unread ? t(["paid_days", "basic"].includes(k) ? "doubt" : "fill_doubt") : k === "period" ? t("need_month") : t("bad_number", { a, b: Number(b).toLocaleString("en-IN") }); return i.focus(); }
  }
  S.options = null; go("questions");
});

/* ---------- questions ---------- */
const pick = (name, items) => items.map(([v, label, more]) => `<label class="pick"><input type="radio" name="${name}" value="${esc(v)}"${S.answers[name] === v ? " checked" : ""}><span>${esc(label)}${more ? `<small>${esc(more)}</small>` : ""}</span></label>`).join("");
const SKILLS = ["unskilled", "semi_skilled", "skilled", "highly_skilled"];
async function drawQuestions() {
  if (!S.options) try { S.options = await api(`/api/options?period=${S.values.period}`); } catch (e) { return fail(e); }
  const A = S.answers, w = S.options.works.find(x => x.work === A.work);
  let h = `<fieldset><legend>${esc(t("q_sphere"))}</legend>${pick("sphere", [["central", t("s_central"), t("s_central_p")], ["state", t("s_state"), t("s_state_p")], ["unknown", t("s_unknown")]])}</fieldset>`;
  if (A.sphere === "central" && S.options.order) {
    h += `<fieldset><legend>${esc(t("q_work"))}</legend>${S.designation ? `<p class="soft" style="padding-bottom:.5rem">${esc(S.designation)}</p>` : ""}${pick("work", [...S.options.works.map(x => [x.work, t("w_" + x.work)]), ["none", t("w_none")]])}</fieldset>`;
    if (w && w.categories.some(c => SKILLS.includes(c))) h += `<fieldset><legend>${esc(t("q_skill"))}</legend>${pick("category", [...SKILLS.filter(c => w.categories.includes(c)).map(c => [c, t("c_" + c)]), ["none", t("c_none")]])}</fieldset>`;
    if (w?.work === "mines") h += `<fieldset><legend>${esc(t("q_ground"))}</legend>${pick("ground", [["above", t("above")], ["below", t("below")]])}</fieldset>`;
    else if (w && w.unit !== "piece") h += `<fieldset><legend><label for="city">${esc(t("q_city"))}</label></legend><select id="city" name="city"><option value=""></option><option value="C|"${A.city === "C|" ? " selected" : ""}>${esc(t("q_city_other"))}</option>${S.options.cities.map(c => `<option value="${c.area}|${esc(c.city)}"${A.city === c.area + "|" + c.city ? " selected" : ""}>${esc(c.city)}</option>`).join("")}</select></fieldset>`;
  }
  const f = document.activeElement?.name, v = document.activeElement?.value;
  $("#qs").innerHTML = h; $("#q-err").textContent = "";
  if (f) $$(`#qs [name="${f}"]`).find(x => x.type !== "radio" || x.value === v)?.focus({ preventScroll: true });
}
$("#qs").addEventListener("change", e => { S.answers[e.target.name] = e.target.value; drawQuestions(); });
$("#questions").addEventListener("submit", async e => {
  e.preventDefault();
  const A = S.answers, names = new Set($$("#qs [name]").map(x => x.name));
  if ([...names].some(n => !A[n])) return $("#q-err").textContent = t("choose_one");
  const f = {}; for (const [k] of FIELDS) if (k !== "period" && S.values[k] !== "") f[k] = S.values[k];
  S.request = { fields: f, period: S.values.period, sphere: A.sphere, work: names.has("work") && A.work !== "none" ? A.work : null, category: names.has("category") && A.category !== "none" ? A.category : null, area: names.has("ground") ? A.ground : names.has("city") ? A.city.split("|")[0] : null };
  try { S.result = await api("/api/check", S.request); S.landed = false; go("result"); } catch (x) { $("#q-err").textContent = x.message; }
});

/* ---------- result ---------- */
const stamp = (text, ok, land) => `<span class="stamp${ok ? " ok" : ""}${land ? " land" : ""}" lang="hi" aria-hidden="true">${text}</span>`;
function drawResult() {
  const r = S.result, m = month(r.period), k = r.rate, v = S.values, land = !S.landed; S.landed = true;
  const head = r.verdict === "SHORT" ? t("v_short", { x: inr(r.short_by), m }) : r.verdict === "OK" ? t("v_ok", { m }) : t("v_unknown");
  let h = `<h1 style="font-size:clamp(1.8rem,1.3rem + 2vw,2.7rem)">${esc(head)}</h1>`;
  if (r.verdict === "CANNOT_TELL") h += r.reasons.map(x => `<p class="flag">${esc(t("r_" + x))}</p>`).join("");
  else h += `<table class="ledger${r.verdict === "SHORT" ? " short" : ""}"><tr><th scope="row">${esc(t("due"))}<small>${esc(t("days_x", { d: v.paid_days, r: inr(k.total) }))}</small></th><td>${inr(r.due)}</td></tr><tr><th scope="row">${esc(t("paid"))}<small>${esc(t("basic_da"))}</small></th><td>${inr(r.paid)}</td></tr>${r.verdict === "SHORT" ? `<tr class="bal"><th scope="row">${esc(t("balance"))}</th><td>${inr(r.short_by)}</td></tr>` : ""}</table>`;
  h += r.flags.map(x => `<p class="flag">${esc(t("fl_" + x))}</p>`).join("");
  h += `<div class="row">${k?.crop ? `<a class="btn main" href="#law">${esc(t("show_law"))}</a>` : ""}${r.verdict === "SHORT" ? `<a class="btn" href="#letter">${esc(t("write_letter"))}</a>` : ""}<a class="btn${k?.crop ? " plain" : ""}" href="#questions">${esc(t("change"))}</a></div>`;
  if (r.steps.length) h += `<details><summary>${esc(t("working"))}</summary><ol>${r.steps.map(s => `<li>${esc(s)}</li>`).join("")}</ol></details>`;
  h += `<p><a href="#photo">${esc(t("again"))}</a></p>`;
  $("#verdict").innerHTML = h;
  const mark = r.verdict === "SHORT" ? stamp("बाकी " + inr(r.short_by), false, land) : r.verdict === "OK" ? stamp(t("stamp_ok"), true, land) : "";
  $("#result-slip").hidden = !S.image && !mark;
  $("#result-slip").innerHTML = S.image ? `<img src="${S.image}" alt="">${mark}` : `<div style="min-height:260px"></div>${mark}`;
}

/* ---------- the law ---------- */
function lawImage(k) {
  const c = k.crop, s = `${k.basic} + ${k.allowance} = ${k.total}`;
  return `<div class="law${c.width < 60 ? " wide" : ""}" tabindex="0" role="group" aria-label="${esc(t("law_h"))}"><div><img src="/api/rates/${k.id}/table" alt="${esc(t("law_alt", { s }))}" style="aspect-ratio:${c.ratio}"><i style="left:${c.left}%;top:${c.top}%;width:${c.width}%;height:${c.height}%"></i></div></div>`;
}
function drawLaw() {
  const k = S.result.rate, fixed = k.status === "REPAIRED", was = k.reads[0] || [];
  const sum = k.total ? `<div class="sum" role="img" aria-label="${k.basic} + ${k.allowance} = ${k.total}"><span>${k.basic}<small>${esc(t("p_basic"))}</small></span>+<span>${k.allowance}<small>${esc(t("p_allowance"))}</small></span>=<span>${k.total}<small>${esc(t("p_total"))}</small></span></div>` : `<p class="flag">${esc(t("r_RATE_UNREADABLE"))}</p>`;
  $("#law").innerHTML = `<h2>${esc(t("law_h"))}</h2>${sum}${lawImage(k)}<p>${esc(t("law_page", { p: k.page, o: k.order.title, d: new Date(k.order.effective_from).toLocaleDateString("en-IN", { day: "numeric", month: "long", year: "numeric" }) }))}. <a href="${esc(k.order.source_url)}#page=${k.page}" target="_blank" rel="noopener">${esc(t("law_open"))}</a></p>
  ${k.evidence.length ? `<h3 style="margin-top:2rem">${esc(t("why_h"))}</h3>${fixed ? `<p class="flag" style="border-color:var(--carbon)">${esc(t("repaired", { a: `${was[0]} + ${was[1]} = ${was[2]}` }))}</p>` : ""}<ul class="proof">${k.evidence.map(e => `<li>${esc(t("e_" + e))}</li>`).join("")}</ul>` : ""}
  <div class="row" style="margin-top:1.5rem">${S.result.verdict === "SHORT" ? `<a class="btn main" href="#letter">${esc(t("write_letter"))}</a>` : ""}<a class="btn plain" href="#result">${esc(t("back"))}</a></div>`;
}
async function drawLetter() { try { $("#letter").innerHTML = await api("/api/letter", { check: S.request, lang }); } catch (e) { fail(e); } }

/* ---------- break a digit ---------- */
let B = null;
async function drawBreak() {
  if (!B) {
    try { const list = await api("/api/break"); if (!list.length) throw Error(t("r_NO_MATCHING_RATE")); B = { list, i: Math.max(0, list.findIndex(x => x.total === 1024 && x.work === "watch_unarmed")) }; } catch (e) { $("#digits").hidden = true; $("#b-out").innerHTML = `<p class="flag">${esc(e.message)}</p>`; return; }
    resetDigits();
  }
  $("#b-rate").innerHTML = B.list.map((x, i) => `<option value="${i}"${i === B.i ? " selected" : ""}>${esc([x.title.replace("Central order, ", ""), t("w_" + x.work), x.category !== "any" ? t("c_" + x.category) : "", /^[ABC]$/.test(x.area) ? "Area " + x.area : x.area === "any" ? "" : t(x.area)].filter(Boolean).join(", "))}</option>`).join("");
  drawDigits();
}
function resetDigits() { const x = B.list[B.i]; B.true = [x.basic, x.allowance, x.total].map(String); B.now = [...B.true]; }
async function drawDigits(focus) {
  const n = j => `<span class="num">${[...B.now[j]].map((d, i) => `<button type="button" data-n="${j}" data-i="${i}" class="${d !== B.true[j][i] ? "hit" : ""}" aria-label="${[t("p_basic"), t("p_allowance"), t("p_total")][j]} ${i + 1}: ${d}">${d}</button>`).join("")}</span>`;
  $("#digits").innerHTML = `${n(0)}<b>+</b>${n(1)}<b>=</b>${n(2)}`;
  if (focus) $(`#digits [data-n="${focus[0]}"][data-i="${focus[1]}"]`).focus();
  const x = B.list[B.i], turn = B.turn = (B.turn || 0) + 1;
  let r; try { r = await api("/api/break", { rate_id: x.id, basic: B.now[0], allowance: B.now[1], total: B.now[2], use_elsewhere: $("#b-use").checked }); } catch (e) { r = null; if (turn === B.turn) $("#b-out").innerHTML = `<p class="flag">${esc(e.message)}</p>`; }
  if (!r || turn !== B.turn) return;
  const same = B.now.join() === B.true.join(), f = v => `${v[0]} + ${v[1]} = ${v[2]}`;
  if (r.status === "PROVEN") return $("#b-out").innerHTML = `<p class="verdict ${same ? "good" : "no"}">${esc(t(same ? "b_fine" : "b_lucky"))}</p>`;
  const win = r.value && f(r.value), first = r.options.slice(0, 12), shown = win && !first.some(o => f(o) === win) ? [r.value, ...first.slice(0, 11)] : first;
  $("#b-out").innerHTML = `<p class="verdict ${win ? "good" : "no"}"><strong>${esc(win ? t("b_repaired", { v: win }) : t("b_refused"))}</strong></p>
  <div><p>${esc(t("b_options", { n: r.option_count }))}</p><ul class="fixes">${shown.map(o => `<li class="${f(o) === win ? "win" : ""}">${f(o)}</li>`).join("")}${r.option_count > shown.length ? `<li style="border:0;background:none">${esc(t("b_more", { n: r.option_count - shown.length }))}</li>` : ""}</ul></div>${r.copies.length ? `<p class="soft">${esc(t("b_where"))}: ${r.copies.map(c => esc(t("w_" + c.work) + (c.category !== "any" ? ", " + t("c_" + c.category) : ""))).join("; ")}</p>` : ""}`;
}
$("#digits").addEventListener("click", e => {
  const b = e.target.closest("button"); if (!b) return;
  const j = +b.dataset.n, i = +b.dataset.i, s = [...B.now[j]], lo = i === 0 ? 1 : 0;
  s[i] = String((+s[i] - lo + 1) % (10 - lo) + lo); B.now[j] = s.join(""); drawDigits([j, i]);
});
$("#b-rate").addEventListener("change", e => { B.i = +e.target.value; resetDigits(); drawDigits(); });
$("#b-use").addEventListener("change", () => drawDigits());
$("#b-reset").addEventListener("click", () => { resetDigits(); drawDigits(); });

/* ---------- order page ---------- */
$("#order-file").addEventListener("change", async e => {
  const file = e.target.files[0]; e.target.value = ""; if (!file) return;
  const out = $("#order-out"); out.innerHTML = `<p role="status">${esc(t("checking"))}</p>`;
  try {
    const f = new FormData(); f.append("file", file); const { job_id } = await api("/api/order-page", f); let j;
    while ((j = await api("/api/jobs/" + job_id)).state === "reading") await new Promise(r => setTimeout(r, 900));
    if (j.state === "error") throw problem(j.error);
    out.innerHTML = j.rows.length ? `<div class="scroll"><table class="data"><thead><tr><th>${esc(t("o_row"))}</th><th>${esc(t("o_read"))}</th><th>${esc(t("p_total"))}</th><th>${esc(t("o_status"))}</th></tr></thead><tbody>${j.rows.map(r => `<tr><td>${esc(r.label)} ${esc(r.column)}</td><td>${esc(r.read[0])} + ${esc(r.read[1])} = ${esc(r.read[2])}</td><td>${r.value ? inr(r.value[2]) : ""}</td><td class="st-${esc(r.status)}">${esc(t("st_" + r.status))}</td></tr>`).join("")}</tbody></table></div>` : `<p class="flag">${esc(t("o_none"))}</p>`;
  } catch (x) { out.innerHTML = `<p class="flag" role="alert">${esc(x.message)}</p>`; }
});

/* ---------- wiring ---------- */
const typed = () => { S = { ...blank(), typed: true }; go("confirm"); };
$("#typed").addEventListener("click", typed); $("#typed2").addEventListener("click", typed);
$("#print").addEventListener("click", () => print());
document.addEventListener("click", e => { const s = e.target.closest("[data-sample]"), l = e.target.closest("[data-lang]"); if (s) sample(s.dataset.sample); if (l) { lang = l.dataset.lang; try { localStorage.lang = lang; } catch { } translate(); } });
$("#file").addEventListener("change", e => { const f = e.target.files[0]; e.target.value = ""; if (f) send(f); });
$$(".drop").forEach(d => {
  d.addEventListener("dragover", e => { e.preventDefault(); d.classList.add("over"); });
  d.addEventListener("dragleave", () => d.classList.remove("over"));
  d.addEventListener("drop", e => { e.preventDefault(); d.classList.remove("over"); const i = $("input", d); if (e.dataTransfer.files[0]) { i.files = e.dataTransfer.files; i.dispatchEvent(new Event("change")); } });
});
addEventListener("hashchange", show);
fetch("/static/text.json").then(r => r.json()).then(async j => {
  TEXT = j; translate();
  // The stamp on the first screen is a real check of the sample's printed values, not a picture.
  try {
    const r = await api("/api/check", { fields: { paid_days: 26, basic: 14760, da: 5000 }, period: "2026-10", sphere: "central", work: "watch_unarmed", area: "A" });
    if (r.verdict === "SHORT") { const e = $("#home-stamp"); e.textContent = "बाकी " + inr(r.short_by); e.lang = "hi"; e.hidden = false; }
  } catch { }
});
