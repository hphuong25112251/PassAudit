/* PassAudit — giao diện chính sách (F1, F2, F4). JS thuần, không cần build.
 * Bảo mật: mọi dữ liệu người dùng/máy chủ được chèn bằng textContent (h()), không dùng innerHTML.
 * Quyền riêng tư: chỉ gửi *chính sách* (không có mật khẩu người dùng) tới /api/policy/*. */
"use strict";

const API = (window.PASSAUDIT_API_BASE || "") + "/api/policy";
const LOWER = "abcdefghijklmnopqrstuvwxyz";
const UPPER = "ABCDEFGHIJKLMNOPQRSTUVWXYZ";
const DIGITS = "0123456789";
const SYMBOLS = "!\"#$%&'()*+,-./:;<=>?@[\\]^_`{|}~";
const CLASS_PRESETS = [
  ["chữ thường", LOWER], ["chữ hoa", UPPER], ["chữ số", DIGITS], ["ký tự đặc biệt", SYMBOLS],
];
const RATE_CHIPS = [
  ["10²/s · trực tuyến", "1e2"], ["10⁶/s", "1e6"], ["10¹⁰/s · ngoại tuyến", "1e10"], ["10¹³/s", "1e13"],
];

const $ = (id) => document.getElementById(id);
const setKids = (el, ...kids) => el.replaceChildren(...kids.flat().filter((k) => k != null && k !== false));
function h(tag, props, ...kids) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(props || {})) {
    if (k === "class") e.className = v;
    else if (k.startsWith("on")) e.addEventListener(k.slice(2), v);
    else if (v === true) e.setAttribute(k, "");
    else if (v !== false && v != null) e.setAttribute(k, v);
  }
  for (const kid of kids.flat()) if (kid != null && kid !== false) e.append(kid.nodeType ? kid : document.createTextNode(String(kid)));
  return e;
}

/* ---------- trạng thái ---------- */
function defaultPolicy(name) {
  return {
    name, min_length: 8, max_length: 12, max_run: null, forbidden: [], casefold: false,
    classes: CLASS_PRESETS.map(([n, c]) => ({ name: n, chars: c, required: true })),
  };
}
const state = { A: defaultPolicy("Chính sách A"), B: null, presets: {} };
let last = null; // { A, B, cmp, rate }

/* ---------- tiện ích hiển thị ---------- */
function group(digits) { return digits.replace(/\B(?=(\d{3})+(?!\d))/g, "\u202f"); }
function sciOf(s) {
  const neg = s.startsWith("-"); const d = neg ? s.slice(1) : s;
  if (d.length <= 12) return (neg ? "−" : "") + group(d);
  return `${neg ? "−" : ""}${d[0]}.${d.slice(1, 4)}×10^${d.length - 1}`;
}
function log10Of(s) { // log10 của số nguyên dương dạng chuỗi
  if (!s || s === "0") return null;
  const k = Math.min(15, s.length);
  return (s.length - k) + Math.log10(Number(s.slice(0, k)));
}
function bigNumber(s) {
  if (s.length <= 30) return h("span", { class: "mono" }, group(s));
  return h("span", {}, sciOf(s), h("details", {}, h("summary", {}, `Hiện đủ ${s.length} chữ số`), h("div", { class: "digits" }, group(s))));
}
const fmt = (x, d = 2) => (x == null ? "—" : x.toFixed(d));

function showAlert(msgs) {
  const box = $("alert");
  box.replaceChildren();
  const list = [].concat(msgs);
  if (list.length === 1) box.append(list[0]);
  else box.append("Vui lòng kiểm tra lại:", h("ul", {}, list.map((m) => h("li", {}, m))));
  box.hidden = false;
  box.scrollIntoView({ behavior: "smooth", block: "nearest" });
}
function clearAlert() { $("alert").hidden = true; }

function formatDetail(detail) {
  if (detail && detail.message) return detail.message;
  if (Array.isArray(detail)) return detail.map((d) => `${(d.loc || []).slice(1).join(" › ")}: ${d.msg}`).join("; ");
  return "Yêu cầu không hợp lệ.";
}
async function api(path, body) {
  let res;
  try {
    res = await fetch(API + path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  } catch (e) {
    throw new Error("Không kết nối được máy chủ. Hãy chạy `python -m passaudit.api` rồi tải lại trang.");
  }
  let data = null;
  try { data = await res.json(); } catch (_) { /* không phải JSON */ }
  if (!res.ok) throw new Error(formatDetail(data && data.detail) || `Lỗi máy chủ (${res.status}).`);
  return data;
}

/* ---------- trình soạn chính sách ---------- */
function renderEditor(key) {
  const p = state[key];
  const root = $("editor-" + key);
  root.replaceChildren();
  root.classList.toggle("editor-b", key === "B");

  const sigma = h("div", { class: "sigma" });
  const refreshSigma = () => {
    const all = p.classes.map((c) => [...c.chars]);
    const n = all.reduce((s, a) => s + a.length, 0);
    const req = p.classes.filter((c) => c.required).length;
    sigma.replaceChildren("|Σ| = ", h("strong", {}, n), ` · ${p.classes.length} lớp, ${req} lớp bắt buộc`);
  };

  const rows = p.classes.map((c, i) => {
    const size = h("span", { class: "size" }, `${[...c.chars].length} ký tự`);
    return h("div", { class: "class-row" },
      h("input", { type: "text", value: c.name, "aria-label": `Tên lớp ${i + 1}`, oninput: (e) => { c.name = e.target.value; } }),
      h("input", { type: "text", value: c.chars, "aria-label": `Ký tự của lớp ${i + 1}`, spellcheck: "false", autocomplete: "off",
        oninput: (e) => { c.chars = e.target.value; size.textContent = `${[...c.chars].length} ký tự`; refreshSigma(); } }),
      h("label", { class: "req" }, h("input", { type: "checkbox", checked: c.required, onchange: (e) => { c.required = e.target.checked; refreshSigma(); } }), "bắt buộc"),
      h("span", {}, size, " ", h("button", { class: "icon ghost", type: "button", "aria-label": `Xoá lớp ${c.name}`, title: "Xoá lớp",
        onclick: () => { p.classes.splice(i, 1); renderEditor(key); } }, "✕")));
  });

  const addChips = CLASS_PRESETS.map(([n, c]) => h("button", { class: "chip ghost", type: "button",
    onclick: () => { p.classes.push({ name: n, chars: c, required: true }); renderEditor(key); } }, "+ " + n));
  addChips.push(h("button", { class: "chip ghost", type: "button",
    onclick: () => { p.classes.push({ name: "lớp mới", chars: "", required: true }); renderEditor(key); } }, "+ lớp tuỳ chọn"));

  const presetSel = h("select", { "aria-label": "Nạp chính sách mẫu", onchange: (e) => {
    const v = state.presets[e.target.value]; if (!v) return;
    state[key] = structuredClone(v); renderEditor(key);
  } }, h("option", { value: "" }, "Nạp chính sách mẫu…"),
    ...Object.entries(state.presets).map(([k, v]) => h("option", { value: k }, v.name || k)));

  root.append(
    h("h2", {}, "Chính sách ", key, h("span", { class: "badge" }, key === "A" ? "chính" : "so sánh")),
    h("div", { class: "field" }, h("label", { for: `name-${key}` }, "Tên"), h("input", { id: `name-${key}`, type: "text", value: p.name, oninput: (e) => { p.name = e.target.value; } })),
    h("div", { class: "field" }, h("span", { class: "lbl" }, "Các lớp ký tự (rời nhau): Σ = C₁ ⊔ … ⊔ Cₘ"), h("div", { class: "classes" }, rows),
      h("div", { class: "chips" }, addChips)),
    sigma,
    h("div", { class: "grid2" },
      h("div", { class: "field" }, h("label", { for: `min-${key}` }, "Độ dài tối thiểu ℓ₁"),
        h("input", { id: `min-${key}`, type: "number", min: 0, max: 256, value: p.min_length, oninput: (e) => { p.min_length = e.target.value === "" ? NaN : Number(e.target.value); } })),
      h("div", { class: "field" }, h("label", { for: `max-${key}` }, "Độ dài tối đa ℓ₂"),
        h("input", { id: `max-${key}`, type: "number", min: 0, max: 256, value: p.max_length, oninput: (e) => { p.max_length = e.target.value === "" ? NaN : Number(e.target.value); } }))),
    h("div", { class: "field" }, h("label", { for: `run-${key}` }, "Không quá r ký tự giống hệt nhau liên tiếp (để trống = không giới hạn)"),
      h("input", { id: `run-${key}`, type: "number", min: 1, max: 256, value: p.max_run ?? "", oninput: (e) => { p.max_run = e.target.value === "" ? null : Number(e.target.value); } })),
    h("div", { class: "field" }, h("label", { for: `forb-${key}` }, "Xâu con bị cấm (cách nhau bằng dấu phẩy hoặc xuống dòng), vd. tên đăng nhập"),
      h("textarea", { id: `forb-${key}`, spellcheck: "false", oninput: (e) => { p.forbidden = e.target.value.split(/[\n,]+/).map((s) => s.trim()).filter(Boolean); } }, p.forbidden.join(", ")),
      h("label", { class: "req" }, h("input", { type: "checkbox", checked: p.casefold, onchange: (e) => { p.casefold = e.target.checked; } }), "không phân biệt hoa/thường khi so khớp xâu cấm")),
    presetSel,
  );
  refreshSigma();
}

/* ---------- đọc & kiểm tra trước khi gửi ---------- */
function readPolicy(key) {
  const p = state[key]; const errs = [];
  const tag = `Chính sách ${key}`;
  if (!Number.isInteger(p.min_length) || !Number.isInteger(p.max_length)) errs.push(`${tag}: độ dài phải là số nguyên.`);
  else if (p.min_length < 0 || p.max_length > 256) errs.push(`${tag}: độ dài phải trong khoảng 0–256.`);
  else if (p.min_length > p.max_length) errs.push(`${tag}: độ dài tối thiểu lớn hơn tối đa.`);
  if (p.classes.length === 0) errs.push(`${tag}: cần ít nhất một lớp ký tự.`);
  p.classes.forEach((c, i) => { if (!c.name.trim()) errs.push(`${tag}: lớp ${i + 1} chưa có tên.`); if (!c.chars) errs.push(`${tag}: lớp "${c.name || i + 1}" chưa có ký tự.`); });
  if (errs.length) throw new Error(errs.join("\n"));
  return { name: p.name, classes: p.classes, min_length: p.min_length, max_length: p.max_length, max_run: p.max_run, forbidden: p.forbidden, casefold: p.casefold };
}
function parseRate() {
  const v = Number($("rate").value.trim().replace(",", "."));
  if (!Number.isFinite(v) || v <= 0) throw new Error("Tốc độ thử phải là một số dương, ví dụ 1e10.");
  return v;
}

/* ---------- hiển thị kết quả ---------- */
function statCard(key, c) {
  const t = c.bruteforce;
  return h("article", { class: "card stat" },
    h("h2", {}, `Chính sách ${key}`, c.policy.name && c.policy.name !== `Chính sách ${key}` ? h("span", { class: "badge" }, c.policy.name) : null),
    h("div", {}, h("div", { class: "lbl" }, "Số mật khẩu hợp lệ"), h("div", { class: "big" }, c.total_sci)),
    bigNumber(c.total),
    h("dl", {},
      h("dt", {}, "Entropy (chọn đều)"), h("dd", {}, c.entropy_bits == null ? "— (không có mật khẩu hợp lệ)" : `${fmt(c.entropy_bits)} bit`),
      h("dt", {}, "Dò hết (xấu nhất)"), h("dd", {}, t.worst_human),
      h("dt", {}, "Dò trung bình"), h("dd", {}, t.expected_human),
      h("dt", {}, "Phương pháp"), h("dd", {}, c.method === "ie" ? "bù trừ (công thức đóng)" : `ô-tô-mát tích (${c.n_states} trạng thái)`),
      h("dt", {}, "Thời gian tính"), h("dd", {}, `${fmt(c.elapsed_ms, 1)} ms`)));
}
function compareCard(cmp) {
  let text;
  if (cmp.stronger === "equal") text = "Hai chính sách có cùng số mật khẩu hợp lệ.";
  else {
    const hi = cmp.stronger, lo = hi === "A" ? "B" : "A";
    text = `Chính sách ${hi} có nhiều mật khẩu hợp lệ hơn ${lo} khoảng ${cmp.stronger === "A" ? cmp.ratio_sci : invertSci(cmp.ratio_sci)} lần (chênh ${fmt(Math.abs(cmp.delta_bits))} bit entropy).`;
  }
  return h("article", { class: "card stat" }, h("h2", {}, "So sánh A và B"), h("div", { class: "verdict" }, text),
    h("p", { class: "hint" }, "Entropy ở đây là log₂ của số mật khẩu hợp lệ, đúng khi mật khẩu được chọn đều — một cận trên."));
}
function invertSci(s) { // "a×10^k" -> "(1/a)×10^-k" hiển thị gọn
  const m = /^([\d.]+)×10\^(-?\d+)$/.exec(s); if (!m) return s;
  const a = Number(m[1]), k = Number(m[2]); let v = 1 / a, e = -k;
  if (v < 1) { v *= 10; e -= 1; }
  return `${v.toFixed(4)}×10^${e}`;
}

function renderChart(A, B) {
  const series = [["A", A, "var(--series-a)"]]; if (B) series.push(["B", B, "var(--series-b)"]);
  const pts = series.map(([n, c, col]) => [n, col, c.by_length.map((r) => [r.length, log10Of(r.count)]).filter((p) => p[1] != null)]);
  const all = pts.flatMap((p) => p[2]);
  if (!all.length) { $("chart").replaceChildren(h("p", { class: "hint" }, "Không có mật khẩu hợp lệ nào để vẽ.")); return; }
  const W = 520, H = 240, L = 52, R = 12, T = 12, Bt = 34;
  const xs = all.map((p) => p[0]), ys = all.map((p) => p[1]);
  const x0 = Math.min(...xs), x1 = Math.max(...xs); let y0 = Math.max(0, Math.floor(Math.min(...ys)) - 1), y1 = Math.ceil(Math.max(...ys) + 0.2);
  const sx = (x) => L + (x1 === x0 ? (W - L - R) / 2 : ((x - x0) / (x1 - x0)) * (W - L - R));
  const sy = (y) => H - Bt - ((y - y0) / (y1 - y0 || 1)) * (H - Bt - T);
  const ns = "http://www.w3.org/2000/svg";
  const s = (tag, attrs, txt) => { const e = document.createElementNS(ns, tag); for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v); if (txt != null) e.textContent = txt; return e; };
  const svg = s("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": "Biểu đồ log10 số mật khẩu theo độ dài" });
  const step = Math.max(1, Math.ceil((y1 - y0) / 6));
  for (let y = y0; y <= y1; y += step) {
    svg.append(s("line", { x1: L, x2: W - R, y1: sy(y), y2: sy(y), stroke: "var(--line)" }), s("text", { x: L - 6, y: sy(y) + 4, "text-anchor": "end", "font-size": 12, fill: "var(--muted)" }, `10^${y}`));
  }
  const xstep = Math.max(1, Math.ceil((x1 - x0 + 1) / 10));
  for (let x = x0; x <= x1; x += xstep) svg.append(s("text", { x: sx(x), y: H - 12, "text-anchor": "middle", "font-size": 12, fill: "var(--muted)" }, x));
  svg.append(s("text", { x: W / 2, y: H - 1, "text-anchor": "middle", "font-size": 12, fill: "var(--muted)" }, "độ dài ℓ"));
  for (const [, col, p] of pts) {
    svg.append(s("polyline", { points: p.map(([x, y]) => `${sx(x)},${sy(y)}`).join(" "), fill: "none", stroke: col, "stroke-width": 2.5, "stroke-linejoin": "round" }));
    if (p.length <= 40) for (const [x, y] of p) svg.append(s("circle", { cx: sx(x), cy: sy(y), r: 3, fill: col }));
  }
  const legend = h("div", { class: "legend" }, series.map(([n, , col]) => h("span", {}, h("i", { style: `background:${col}` }), `Chính sách ${n}`)));
  $("chart").replaceChildren(svg, legend);
}

function renderByLength(A, B) {
  const head = h("tr", {}, h("th", {}, "ℓ"), h("th", {}, "A: số mật khẩu"), h("th", {}, "A: entropy"), B ? h("th", {}, "B: số mật khẩu") : null, B ? h("th", {}, "B: entropy") : null);
  const mapB = B ? Object.fromEntries(B.by_length.map((r) => [r.length, r])) : {};
  const lens = [...new Set([...A.by_length.map((r) => r.length), ...(B ? B.by_length.map((r) => r.length) : [])])].sort((a, b) => a - b);
  const mapA = Object.fromEntries(A.by_length.map((r) => [r.length, r]));
  const body = lens.map((l) => h("tr", {}, h("td", {}, l),
    h("td", { class: "mono" }, mapA[l] ? group(mapA[l].count) : "—"), h("td", {}, mapA[l] ? fmt(mapA[l].entropy_bits, 1) : "—"),
    B ? h("td", { class: "mono" }, mapB[l] ? group(mapB[l].count) : "—") : null, B ? h("td", {}, mapB[l] ? fmt(mapB[l].entropy_bits, 1) : "—") : null));
  const totalRow = h("tr", { class: "total" }, h("td", {}, "Tổng"), h("td", { class: "mono" }, group(A.total)), h("td", {}, fmt(A.entropy_bits, 1)),
    B ? h("td", { class: "mono" }, group(B.total)) : null, B ? h("td", {}, fmt(B.entropy_bits, 1)) : null);
  $("by-length").replaceChildren(h("table", {}, h("thead", {}, head), h("tbody", {}, body, totalRow)));
}

function renderExplain(e, counted) {
  const rows = e.terms.map((t) => h("tr", {},
    h("td", {}, e.grouped ? `tổng kích thước bị loại = ${t.removed}` : (t.subset.length ? t.subset.join(" + ") : "∅ (không loại lớp nào)")),
    h("td", { class: t.sign < 0 ? "neg" : "" }, (t.sign > 0 ? "+" : "−") + (Math.abs(t.sign) > 1 ? Math.abs(t.sign) + "×" : "")),
    h("td", {}, `${t.base}^${e.length}`),
    h("td", { class: "mono" }, bigNumber(t.value))));
  const ok = counted === e.result;
  setKids($("explain"), 
    h("p", { class: "hint" }, `N(ℓ) = Σ_J (−1)^|J| · (|Σ| − Σ_{j∈J}|Cⱼ|)^ℓ với |Σ| = ${e.alphabet_size}, ℓ = ${e.length}. Mỗi số hạng đếm các xâu *né* mọi lớp trong J.`),
    e.applies_exactly ? null : h("p", { class: "hint" }, "Chính sách này còn có ràng buộc max_run/xâu cấm: bảng dưới chỉ là phần ràng buộc lớp ký tự; số đếm cuối cùng được tính bằng ô-tô-mát tích."),
    h("div", { class: "scroll" }, h("table", {}, h("thead", {}, h("tr", {}, h("th", {}, "Tập lớp bị loại J"), h("th", {}, "dấu"), h("th", {}, "cơ số^ℓ"), h("th", {}, "giá trị"))),
      h("tbody", {}, rows, h("tr", { class: "total" }, h("td", {}, "Tổng đại số"), h("td", {}), h("td", {}), h("td", { class: "mono" }, bigNumber(e.result)))))),
    e.applies_exactly ? h("p", {}, ok ? h("span", { class: "ok" }, "✓ Khớp ") : h("span", { class: "neg" }, "✗ KHÔNG khớp "), "với số đếm ở bảng theo độ dài.") : null,
    h("p", { class: "hint" }, `Không ràng buộc lớp: |Σ|^ℓ = `, bigNumber(e.unconstrained)));
}

function renderReduction(r) {
  const body = r.rows.map((x) => h("tr", {}, h("td", {}, x.length), h("td", { class: "mono" }, sciOf(x.baseline)), h("td", { class: "mono" }, sciOf(x.count)),
    h("td", {}, `${fmt(x.lost_fraction * 100, 2)}%`), h("td", {}, x.bits_lost == null ? "—" : fmt(x.bits_lost, 3)),
    h("td", {}, `${fmt(x.lower_bound * 100, 2)}% – ${fmt(x.upper_bound * 100, 2)}%`)));
  setKids($("reduction"), h("table", {}, h("thead", {}, h("tr", {}, ["ℓ", "chỉ độ dài (|Σ|^ℓ)", "đủ lớp N(ℓ)", "mất đi", "bit mất", "cận [dưới – trên]"].map((t) => h("th", {}, t)))), h("tbody", {}, body)),
    r.required_classes.length === 0 ? h("p", { class: "hint" }, "Chưa có lớp nào bắt buộc nên không có mức giảm.") : null);
}

/* ---------- luồng chính ---------- */
async function compute() {
  clearAlert();
  const btn = $("btn-compute"); btn.disabled = true;
  try {
    const rate = parseRate();
    const pa = readPolicy("A"); const pb = state.B ? readPolicy("B") : null;
    const jobs = [api("/count", { policy: pa, guesses_per_second: rate })];
    if (pb) jobs.push(api("/count", { policy: pb, guesses_per_second: rate }), api("/compare", { a: pa, b: pb, guesses_per_second: rate }));
    const [A, B, cmp] = await Promise.all(jobs);
    last = { A, B: pb ? B : null, cmp: pb ? cmp : null, rate };
    const cards = [statCard("A", A)];
    if (pb) { cards.push(statCard("B", B), compareCard(cmp)); }
    $("summary").replaceChildren(...cards);
    renderChart(A, last.B); renderByLength(A, last.B);
    const sel = $("explain-policy"); sel.replaceChildren(h("option", { value: "A" }, "A"), ...(pb ? [h("option", { value: "B" }, "B")] : []));
    $("results").hidden = false;
    await refreshExplain(true);
    $("results").scrollIntoView({ behavior: "smooth", block: "start" });
  } catch (e) {
    showAlert(String(e.message).split("\n"));
  } finally { btn.disabled = false; }
}

async function refreshExplain(resetLength) {
  if (!last) return;
  const key = $("explain-policy").value || "A";
  const res = last[key]; const pol = res.policy;
  const lsel = $("explain-length");
  if (resetLength) {
    lsel.replaceChildren(...Array.from({ length: pol.max_length - pol.min_length + 1 }, (_, i) => h("option", { value: pol.min_length + i }, pol.min_length + i)));
    lsel.value = String(pol.max_length);
  }
  const L = Number(lsel.value);
  try {
    const [exp, red] = await Promise.all([api("/count", { policy: pol, explain_length: L }), api("/reduction", { policy: pol })]);
    const counted = (res.by_length.find((r) => r.length === L) || {}).count;
    renderExplain(exp.explanation, counted); renderReduction(red);
  } catch (e) { showAlert(e.message); }
}

async function runTool(btn, fn) {
  clearAlert(); btn.disabled = true;
  try { if (!last) throw new Error("Hãy bấm “Tính số mật khẩu” trước."); await fn(); } catch (e) { showAlert(e.message); } finally { btn.disabled = false; }
}

function toggleB() {
  const box = $("editor-B");
  if (state.B) { state.B = null; box.hidden = true; $("btn-toggle-b").textContent = "+ So sánh với chính sách B"; return; }
  state.B = structuredClone(state.presets.classes4_len8 || defaultPolicy("Chính sách B")); state.B.name = "Chính sách B";
  box.hidden = false; renderEditor("B"); $("btn-toggle-b").textContent = "− Bỏ chính sách B";
}

async function init() {
  $("rate-chips").replaceChildren(...RATE_CHIPS.map(([t, v]) => h("button", { class: "chip ghost", type: "button", onclick: () => { $("rate").value = v; } }, t)));
  try { state.presets = await (await fetch(API + "/presets")).json(); } catch (_) { state.presets = {}; }
  renderEditor("A");
  $("btn-compute").addEventListener("click", compute);
  $("btn-toggle-b").addEventListener("click", toggleB);
  $("explain-policy").addEventListener("change", () => refreshExplain(true));
  $("explain-length").addEventListener("change", () => refreshExplain(false));
  $("btn-sample").addEventListener("click", (ev) => runTool(ev.currentTarget, async () => {
    const r = await api("/sample", { policy: last.A.policy, count: 5 });
    $("samples").replaceChildren(...r.samples.map((s) => h("li", {}, s)),
      h("li", { class: "hint", style: "font-family:inherit;border:0;background:none" }, `Không gian ${sciOf(r.space_size)} mật khẩu; lấy mẫu loại bỏ cần trung bình ≈ ${r.expected_rejection_trials} lần thử mỗi mật khẩu.`));
  }));
  $("btn-verify").addEventListener("click", (ev) => runTool(ev.currentTarget, async () => {
    const r = await api("/verify", { policy: last.A.policy });
    $("verify").replaceChildren(h("p", {}, r.all_match ? h("span", { class: "ok" }, "✓ Khớp vét cạn ở mọi độ dài") : h("span", { class: "neg" }, "✗ Có sai khác!"), ` (${r.method})`),
      h("div", { class: "scroll" }, h("table", {}, h("thead", {}, h("tr", {}, ["ℓ", "công thức", "vét cạn"].map((t) => h("th", {}, t)))),
        h("tbody", {}, r.rows.map((x) => h("tr", {}, h("td", {}, x.length), h("td", { class: "mono" }, group(x.formula)), h("td", { class: "mono" }, group(x.bruteforce))))))));
  }));
}
init();
